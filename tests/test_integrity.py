"""Kod dürüstlüğü (docs/integrity.md): çalışma zamanı kodu (src/) hocanın örnek sorularına özel
değildir ve değerlendirme/öğretmen verisini okumaz.

1. Statik: src/ içindeki kod dizgelerinde (yorum ve docstring hariç) hocanın soru metinlerinden
   5 sözcüklük dizi, soru kimliği (S1–S5) ya da altın dosyası yolu yok.
2. Çalışma anı: bir analiz (router → araçlar → RISK_GATE → doğrulayıcı → cevap) koşulurken açılan
   hiçbir dosya eval/, finetune/, tests/ altında değil (Python `sys.addaudithook` "open" olayları).
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "bist"
QUESTION_FILES = ["eval/questions/sample_v2.jsonl", "eval/questions/sample_v2_en.jsonl",
                  "eval/questions/sample_v0.jsonl"]  # fmt: skip


def _grams(text: str, n: int = 5) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", text.lower())
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


def code_strings(path: Path) -> list[str]:
    """Modüldeki dizge sabitleri; docstring'ler hariç (yorumlar AST'de yok)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                docstrings.add(id(body[0].value))
    return [
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings
    ]


def test_src_code_has_no_professor_question_text_ids_or_golden_paths():
    lines = [line for f in QUESTION_FILES for line in (ROOT / f).read_text("utf-8").splitlines()]
    questions = [json.loads(line)["question"] for line in lines if line.strip()]
    question_grams = set().union(*(_grams(q) for q in questions))
    hits = []
    for path in SRC.rglob("*.py"):
        for s in code_strings(path):
            if _grams(s) & question_grams:
                hits.append(f"{path.relative_to(ROOT)}: soru metni {s[:60]!r}")
            if re.fullmatch(r"S[1-5](-\w+)?", s):
                hits.append(f"{path.relative_to(ROOT)}: soru kimliği {s!r}")
            # "golden cross" teknik analiz terimidir; aranan altın dosyası adları (golden_v3 …).
            if re.search(r"golden_(?:v|test)|eval/|finetune/|teacher_v\d|sample_v\d", s):
                hits.append(f"{path.relative_to(ROOT)}: değerlendirme yolu {s[:60]!r}")
    assert not hits, "\n".join(hits)


RUNTIME = r"""
import sys
from pathlib import Path
opened = []
sys.addaudithook(lambda event, args: event == "open" and opened.append(str(args[0])))
from bist.harness import engine
from bist.harness.engine import Turn

period = {"start": "2024-01-01", "end": "2026-09-10"}
args = {"ticker": "THYAO", "pattern": {"type": "weekday_effect"}, "in_sample": period}

class Model:
    model = "scripted"
    def __init__(self):
        self.turns = iter([Turn(tool="test_weekday_pattern", arguments=args),
                           Turn(text="Kısa cevap: x\nKanıt:\n- x\nUyarılar: —\nEtiket: WATCH")])
    def act(self, messages, tools, state, ctx):
        return next(self.turns, None)

result = engine.run("THYAO'da salı günleri diğer günlerden farklı mı?", Model(), "D", "t",
                    "2026-09-10")
assert result["calls"] and result["calls"][0]["eid"], result["calls"]
root = Path(sys.argv[1]).resolve()
bad = sorted({p for p in opened if isinstance(p, str) and any(
    Path(p).resolve().is_relative_to(root / d) for d in ("eval", "finetune", "tests"))})
print("ACILAN", len(opened))
print("YASAK", bad)
"""


def test_runtime_analysis_reads_no_eval_or_training_data():
    if not (ROOT / "data" / "raw" / "prices").exists():
        pytest.skip("gerçek veri yok")
    out = subprocess.run([sys.executable, "-c", RUNTIME, str(ROOT)], capture_output=True,
                         text=True, encoding="utf-8", cwd=ROOT, check=False)  # fmt: skip
    assert out.returncode == 0, out.stderr[-2000:]
    assert "YASAK []" in out.stdout, out.stdout[-2000:]
    assert int(re.search(r"ACILAN (\d+)", out.stdout)[1]) > 0  # kanca gerçekten çalıştı
