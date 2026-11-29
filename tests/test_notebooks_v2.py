"""bist-ft2 notebook'ları (finetune/notebooks_v2.py): ayarlar bist-ft ile aynı, repo'daki
notebook'lar üreticiyle aynı kod (biçimden bağımsız, AST), Colab ve Kaggle yalnız platform
hücrelerinde ayrışır, devam mantığı yarım checkpoint'i kullanmaz."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "finetune"))

import notebooks_v2 as nb2  # noqa: E402

V1 = ROOT / "finetune" / "colab_train.ipynb"


def _code_cells(nb: dict) -> list[str]:
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def _ast(src: str) -> str:
    """Hücre kodunun AST'si (Jupyter sihirli satırları `%`/`!` hariç; biçim farkı önemsiz)."""
    lines = [ln for ln in src.splitlines() if not ln.lstrip().startswith(("%", "!"))]
    return ast.dump(ast.parse("\n".join(lines)))


def _cfg_v1() -> dict:
    for src in _code_cells(json.loads(V1.read_text("utf-8"))):
        for node in ast.walk(ast.parse("\n".join(ln for ln in src.splitlines()
                                                 if not ln.startswith(("%", "!"))))):  # fmt: skip
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "CFG":
                call = node.value
                return {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
    raise AssertionError("v1 CFG bulunamadı")


def test_hyperparameters_equal_bist_ft():
    v1 = _cfg_v1()
    assert set(v1) == set(nb2.CFG)
    diff = {k for k in v1 if v1[k] != nb2.CFG[k]}
    assert diff == set(nb2.SAVE_FIELDS)
    assert nb2.CFG["max_seq_length"] == 8192
    assert nb2.CFG["eval_steps"] == nb2.CFG["save_steps"]  # load_best_model_at_end koşulu


def test_committed_notebooks_match_generator():
    for platform, path in nb2.PATHS.items():
        committed = json.loads(path.read_text("utf-8"))
        generated = nb2.notebook(platform)
        assert [c["cell_type"] for c in committed["cells"]] == [
            c["cell_type"] for c in generated["cells"]
        ]
        for a, b in zip(_code_cells(committed), _code_cells(generated), strict=True):
            assert _ast(a) == _ast(b), (platform, b[:80])
        for a, b in zip(committed["cells"], generated["cells"], strict=True):
            if a["cell_type"] == "markdown":
                assert a["source"] == b["source"]


def test_colab_and_kaggle_differ_only_in_platform_cells():
    colab, kaggle = (_code_cells(nb2.notebook(p)) for p in ("colab", "kaggle"))
    differ = [i for i, (a, b) in enumerate(zip(colab, kaggle, strict=True)) if a != b]
    assert len(differ) == 2  # yollar (3. bölüm) ve gizli anahtar + model (6. bölüm)
    assert "google.colab" in colab[differ[0]] and "/kaggle/" in kaggle[differ[0]]
    assert "kaggle_secrets" in kaggle[differ[1]]


def test_intro_warns_about_free_session_and_resume():
    intro = "".join(nb2.notebook("colab")["cells"][0]["source"])
    assert "kapanabilir" in intro and "3,5–4 saat" in intro and "kaldığı yerden devam" in intro


def test_resume_point_skips_incomplete_checkpoint(tmp_path):
    """Durum hücresinin `resume_point`'i: yarım checkpoint kenara alınır, son tam olan seçilir."""
    ns = {"CKPT_DIR": tmp_path, "json": json, "CFG": nb2.CFG, "train_ds": [0] * 32}
    for step, complete in ((20, True), (40, True), (60, False)):
        d = tmp_path / f"checkpoint-{step}"
        d.mkdir()
        files = nb2.STATUS.split("REQUIRED = ")[1].split(")")[0]
        for name in ast.literal_eval(files + ")"):
            if complete or name != "optimizer.pt":
                text = json.dumps({"log_history": [{"eval_loss": 0.1}]})
                (d / name).write_text(text if name.endswith(".json") else "x")
    exec(nb2.STATUS, ns)  # noqa: S102
    assert ns["resume_point"]() == str(tmp_path / "checkpoint-40")
    assert (tmp_path / "_incomplete" / "checkpoint-60").exists()
