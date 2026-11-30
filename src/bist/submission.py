"""Teslim paketi: submission.json ve ekleri (docs/submission.md).

    bist-build-submission --model bist-ft --lora <lora_adapter klasörü>
    bist-build-submission --model bist-ft --allow-dirty           # deneme (commit'siz değişiklik)

Girdi `submission/spec.json` (hangi dosyalar, model klasörleri, bilgi tabanı açıklaması); çıktı
`submission/out/` (Git dışı): `submission.json`, `attachments/` (kaynak kod arşivi, ince ayar
dosyaları, LoRA adaptörü, knowledge_base.json, iz kayıtları). Manifestteki her ekin SHA-256'sı
ve boyutu yazılır. GGUF (~2,5 GB) eklenmez; SHA-256'sı ve dönüşüm zinciri yazılır.
Bu modül paketleme aracıdır; analiz çalışma zamanı (harness) onu import etmez.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from bist import config

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "submission" / "spec.json"
OUT = ROOT / "submission" / "out"
SCHEMA_VERSION = "bist_submission_v1"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          check=True).stdout.strip()  # fmt: skip


def _zip(path: Path, files: list[tuple[Path, str]]) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for src, arc in files:
            z.write(src, arc)


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                    newline="\n")  # fmt: skip


def knowledge_base(spec: dict) -> dict:
    """Araçların dayandığı bilgi tabanının envanteri (vektör RAG değil)."""
    kb = spec["knowledge_base"]
    datasets = {}
    for name, how in kb["datasets"].items():
        manifest_path = ROOT / "data" / "raw" / name / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        files = manifest["files"]
        sources = sorted({v["source"] for v in files.values()})
        datasets[name] = {
            **how,
            "manifest": manifest_path.relative_to(ROOT).as_posix(),
            "manifest_sha256": sha256(manifest_path),
            "files": len(files),
            "sources": sources,
            # Ham dosyanın aralığı; analiz tarihinden sonraki satırlar okuma anında elenir.
            "first_date": min(
                (v["first_date"] for v in files.values() if v["first_date"]), default=None
            ),
            "last_date": max(
                (v["last_date"] for v in files.values() if v["last_date"]), default=None
            ),
            "downloaded_at_utc": [
                min(v["downloaded_at_utc"] for v in files.values()),
                max(v["downloaded_at_utc"] for v in files.values()),
            ],  # fmt: skip
            "file_sha256": {k: v["sha256"] for k, v in sorted(files.items())},
        }

    def listed(paths: list[str]) -> list[dict]:
        return [{"path": p, "sha256": sha256(ROOT / p)} for p in paths]

    return {
        "schema": "bist_knowledge_base_v1",
        "type": "araç tabanlı (vektör RAG yok)",
        "note": kb["note"],
        "analysis_date": spec["analysis_date"],
        "data_window": {"data_start": config.DATA_START, "analysis_date": config.ANALYSIS_DATE},
        "as_of_rule": "Ham dosyalar indirildiği gibi saklanır (bazıları analiz tarihinden sonraki "
        "satırlar içerir); datastore okuma anında as_of'tan sonraki satırları ve yayımlanmamış "
        "raporları eler, as_of > 2026-09-10 LookAheadError verir (docs/architecture.md).",
        "universe": dict(config.UNIVERSE),
        "peer_only": dict(config.PEER_ONLY),
        "peer_groups": {k: list(v) for k, v in config.PEER_GROUPS.items()},
        "group_benchmarks": dict(config.GROUP_BENCHMARKS),
        "macro_series": {
            k: {"source": s.source, "code": s.code, "description": s.description}
            for k, s in config.MACRO_SERIES.items()
        },  # fmt: skip
        "datasets": datasets,
        "reference_tables": listed(kb["reference_tables"]),
        "dictionaries": listed(kb["dictionaries"]),
        "docs": listed(
            sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "docs").glob("*.md"))
        ),
    }


def build(model: str, lora: Path | None, out: Path = OUT, allow_dirty: bool = False,
          ollama_info=None) -> dict:  # fmt: skip
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    commit = git("rev-parse", "HEAD")
    dirty = bool(git("status", "--porcelain"))
    if dirty and not allow_dirty:
        raise SystemExit("Commit'lenmemiş değişiklik var; önce commit et (ya da --allow-dirty)")
    if model not in spec["fine_tuning"]:
        raise SystemExit(f"{model} için ince ayar kaydı yok (spec: {sorted(spec['fine_tuning'])})")
    if out.exists():
        shutil.rmtree(out)
    att = out / "attachments"
    att.mkdir(parents=True)
    attachments: list[dict] = []

    def add(path: Path, role: str, description: str) -> dict:
        item = {"path": path.relative_to(out).as_posix(), "role": role,
                "bytes": path.stat().st_size, "sha256": sha256(path),
                "description": description}  # fmt: skip
        attachments.append(item)
        return item

    # 1. Kaynak kod: git arşivi (commit'teki ağaç; commit'lenmemiş değişiklik dahil değil)
    source = att / f"source_{commit[:12]}.zip"
    git("archive", "--format=zip", "-o", str(source), "HEAD")
    add(source, "source_code", f"git archive HEAD ({commit})")

    # 2. İnce ayar dosyaları ve eğitim çıktıları
    ft = spec["fine_tuning"][model]
    model_dir = Path(spec["model_dirs"][model])
    ft_files = [(ROOT / p, p) for p in ft["data"] + ft["code"]]
    ft_files += [(model_dir / f, f"model_dir/{f}") for f in ft["model_files"]]
    ft_zip = att / f"fine_tuning_{model}.zip"
    _zip(ft_zip, ft_files)
    add(
        ft_zip,
        "fine_tuning",
        "eğitim/doğrulama/test jsonl, veri manifesti ve raporu, notebook, "
        "veri üreticisi, şablon testi, run_info.json, loss_history.json, Modelfile",
    )
    ft_detail = [{"path": arc, "sha256": sha256(src)} for src, arc in ft_files]
    run_info = json.loads((model_dir / "run_info.json").read_text(encoding="utf-8"))

    # 3. LoRA adaptörü
    lora_info: dict = {"provided": False, "note": "--lora verilmedi (Drive export/lora_adapter)"}
    if lora is not None:
        weights = lora / "adapter_model.safetensors"
        if not weights.exists():
            raise SystemExit(f"{weights} yok")
        files = sorted(p for p in lora.iterdir() if p.is_file())
        lora_zip = att / f"lora_adapter_{model}.zip"
        _zip(lora_zip, [(p, f"lora_adapter/{p.name}") for p in files])
        add(
            lora_zip,
            "lora_adapter",
            "PEFT LoRA adaptörü (adapter_model.safetensors, config, tokenizer)",
        )
        lora_info = {"provided": True, "adapter_model_sha256": sha256(weights),
                     "files": [{"name": p.name, "sha256": sha256(p)} for p in files]}  # fmt: skip
        adapter_config = lora / "adapter_config.json"
        if adapter_config.exists():
            lora_info["adapter_config"] = json.loads(adapter_config.read_text(encoding="utf-8"))

    # 4. Model kökeni (GGUF çıkarım dosyası eklenmez; SHA ve dönüşüm zinciri)
    provenance = json.loads((ROOT / "data/reference/model_provenance.json").read_text("utf-8"))
    entry = provenance["models"][model]
    live = {}
    if ollama_info is not None:
        try:
            live = ollama_info(model)
        except Exception as error:  # noqa: BLE001
            live = {"error": f"{type(error).__name__}: {error}"}

    # 5. İnce ayar yapılandırması ve hiperparametreler (ayrı JSON; zip'teki run_info.json'dan)
    ft_config = {
        "schema": "bist_fine_tuning_config_v1",
        "model": model,
        "method": "QLoRA (Unsloth, 4-bit), yalnız son assistant mesajı kayıpta",
        "base_model": provenance["base"],
        "hyperparameters": run_info.get("config"),
        "versions": run_info.get("versions"),
        "best_checkpoint": run_info.get("best_checkpoint"),
        "final_eval": run_info.get("final_eval"),
        "data_manifest": run_info.get("data_manifest"),
        "lora_adapter_config": lora_info.get("adapter_config"),
        "training_notebook": ft["notebook"],
        "conversion_chain": ft["conversion"],
    }
    ft_config_path = att / f"fine_tuning_config_{model}.json"
    _write_json(ft_config_path, ft_config)
    add(ft_config_path, "fine_tuning_config", "ince ayar yapılandırması ve hiperparametreler")

    # 6. Bilgi tabanı: envanter (JSON) ve belgeler (referans tablolar, sözlükler, docs)
    kb = knowledge_base(spec)
    # Bir belge birden çok listede olabilir (docs/macro.md sözlük ve docs): arşive bir kez girer.
    documents = list({d["path"]: d for d in (*kb["reference_tables"], *kb["dictionaries"],
                                              *kb["docs"])}.values())  # fmt: skip
    kb_zip = att / "knowledge_base_documents.zip"
    _zip(kb_zip, [(ROOT / d["path"], d["path"]) for d in documents])
    kb["documents_archive"] = kb_zip.relative_to(out).as_posix()
    kb_path = att / "knowledge_base.json"
    _write_json(kb_path, kb)
    add(kb_path, "knowledge_base", "araç tabanlı bilgi tabanı envanteri (vektör RAG değil)")
    add(
        kb_zip,
        "knowledge_base_documents",
        "bilgi tabanı belgeleri: referans tablolar, sözlükler, docs (SHA-256'lar envanterde)",
    )

    # 7. İz kayıtları
    # index.json iz kaydı değil, dizindir (aşağıda trace_index olarak eklenir)
    traces = sorted(p for p in (ROOT / spec["traces_dir"]).glob("*.json") if p.name != "index.json")
    for t in traces:
        dst = att / "traces" / t.name
        dst.parent.mkdir(exist_ok=True)
        shutil.copy2(t, dst)
        add(dst, "trace", "bist-export-trace (bist_trace_v1)")
    for name in ("README.md", "index.json"):  # özet ve dizin (senaryo, dil, tekrar)
        readme = ROOT / spec["traces_dir"] / name
        if not readme.exists():
            continue
        dst = att / "traces" / name
        dst.parent.mkdir(exist_ok=True)
        shutil.copy2(readme, dst)
        add(
            dst,
            "trace_index",
            "iz kayıtları özeti (README) ya da dizini (index.json: senaryo, dil, tekrar)",
        )

    # 8. Final teknik rapor (docs/report/build_report.py çıktıları ve Markdown kaynağı)
    for src, name in (("report/final_report.pdf", "final_report.pdf"),
                      ("report/final_report.html", "final_report.html"),
                      ("docs/report/final_report.md", "final_report.md")):  # fmt: skip
        if (ROOT / src).exists():
            dst = att / "report" / name
            dst.parent.mkdir(exist_ok=True)
            shutil.copy2(ROOT / src, dst)
            add(dst, "report", f"final teknik rapor ({src})")

    submission = {
        "schema": SCHEMA_VERSION,
        "project": spec["project"],
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "analysis_date": spec["analysis_date"],
        # Model seçim kuralı ve sonucu (docs/evaluation.md); başka modelin paketi işaretli.
        "model_selection": {
            **spec["model_selection"],
            "package_model_is_selected": model == spec["model_selection"]["selected_model"],
        },
        "source_code": {
            "git_commit": commit,
            "dirty_worktree": dirty,
            "archive": source.relative_to(out).as_posix(),
        },  # fmt: skip
        "model": {
            "name": model,
            "harness_format": entry["harness_format"],
            "inference": "Ollama, GGUF q4_K_M (yerel)",
            "gguf_sha256": entry.get("gguf_sha256"),
            "gguf_sha256_ollama": live.get("gguf_sha256"),
            "ollama_digest": live.get("ollama_digest"),
            "ollama_error": live.get("error"),
            "conversion_chain": ft["conversion"],
            "conversion_notebook": ft["notebook"],
            "base_model": provenance["base"],
            "lora_adapter": lora_info,
        },
        "fine_tuning": {
            "config_file": ft_config_path.relative_to(out).as_posix(),
            "hyperparameters": run_info.get("config"),
            "versions": run_info.get("versions"),
            "best_checkpoint": run_info.get("best_checkpoint"),
            "final_eval": run_info.get("final_eval"),
            "data_manifest": run_info.get("data_manifest", {}).get("examples"),
            "files": ft_detail,
        },
        "rag": {
            "used": False,
            "type": "araç tabanlı (tool-calling), vektör RAG yok",
            "knowledge_base": "attachments/knowledge_base.json",
            "reason": spec["knowledge_base"]["note"],
        },  # fmt: skip
        "traces": [a["path"] for a in attachments if a["role"] == "trace"],
        "attachments": attachments,
    }
    text = json.dumps(submission, ensure_ascii=False, indent=1) + "\n"
    (out / "submission.json").write_text(text, encoding="utf-8", newline="\n")
    return submission


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bist-build-submission", description="Teslim paketi")
    parser.add_argument("--model", default=None, help="varsayılan: spec model_selection")
    parser.add_argument(
        "--lora", type=Path, help="lora_adapter klasörü (adapter_model.safetensors)"
    )
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args(argv)
    if args.model is None:
        args.model = json.loads(SPEC.read_text(encoding="utf-8"))["model_selection"][
            "selected_model"
        ]
    from bist.harness.trace import ollama_info  # noqa: PLC0415

    sub = build(args.model, args.lora, args.out, args.allow_dirty, ollama_info)
    print(f"submission.json: {args.out / 'submission.json'} ({len(sub['attachments'])} ek)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
