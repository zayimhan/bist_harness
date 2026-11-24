"""PDF §36 araştırma raporlarını tek komutla üretir (docs/research.md).

    python research/build_reports.py       # -> research/reports/2026-09-10
    python research/build_reports.py --only 01_reversal --allow-dirty

Her rapor: başlık (as_of, commit, araç sürümleri, veri parmak izi), gövde (sayılar yalnız
zarflardan; kanıt denetimi), kaynak tablosu. Klasörde envelopes/*.json ve manifest.json.
Aynı commit ve veriyle çıktı bayt bayt aynıdır (üretim saati yazılmaz).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from common import Doc, ReportError, Run, check_evidence, sources_fingerprint, sources_section  # noqa: E402

from bist.tools import to_json  # noqa: E402
from bist.tools.core.universe import study_universe  # noqa: E402

ROOT = HERE.parent
REPORTS = [
    "report_01_reversal",
    "report_02_sector",
    "report_03_weekday",
    "report_04_fundamentals",
    "report_05_macro",
    "report_06_strategies",
]
OUTPUT_IGNORED = "research/reports/"


def git_state() -> tuple[str, bool]:
    """(HEAD commit, çalışma ağacı kirli mi); research/reports/ çıktısı sayılmaz."""
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    dirty = any(not line[3:].startswith(OUTPUT_IGNORED) for line in status if line.strip())
    return commit, dirty


def header(title: str, meta: dict, envelopes: list[dict]) -> str:
    """Başlık bloğu (kanıt denetimi dışında: meta veridir)."""
    digest, _ = sources_fingerprint(envelopes)
    versions = sorted({f"{e['tool']} {e.get('version')}" for e in envelopes})
    dirty = " (KİRLİ çalışma ağacı: --allow-dirty)" if meta["dirty"] else ""
    return "\n".join(
        [
            f"# {title}",
            "",
            f"- Analiz tarihi (as_of): {meta['as_of']}",
            f"- Commit: `{meta['commit']}`{dirty}",
            f"- Veri parmak izi (kaynak manifestleri SHA-256): `{digest}`",
            f"- Strateji kuralları: {meta['rules']}",
            f"- Araçlar: {', '.join(versions)}",
            f"- Üretim: `{meta['command']}`",
            "- Eğitim amaçlıdır; yatırım tavsiyesi değildir. Etiketler PDF §17 eylem setindendir.",
            "",
        ]
    )


def write_report(out: Path, module, u: dict, meta: dict) -> dict:
    run, doc, summary = module.build(u)
    sources_section(doc, run)
    body = doc.render()
    evidence = check_evidence(run, body, doc.static)
    text = header(f"{module.SLUG[:2]} — {module.TITLE}", meta, run.envelopes) + "\n" + body
    path = out / f"{module.SLUG}.md"
    path.write_text(text, encoding="utf-8", newline="\n")
    env_dir = out / "envelopes"
    env_dir.mkdir(exist_ok=True)
    for call in run.calls:
        name = f"{module.SLUG}_{call.eid}.json"
        (env_dir / name).write_text(to_json(call.envelope) + "\n", encoding="utf-8", newline="\n")
    return {
        "slug": module.SLUG,
        "title": module.TITLE,
        "file": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "n_envelopes": len(run.calls),
        "evidence": {k: evidence[k] for k in ("numbers", "supported", "unsupported")},
        "summary": summary,
        "run": run,
    }


def write_index(out: Path, results: list[dict], meta: dict) -> None:
    run = Run("00_index")
    doc = Doc()
    rows = []
    for r in results:
        s = r["summary"]
        run.calls += r["run"].calls  # dizindeki sayılar raporların zarflarındandır
        rows.append(
            [
                f"[{r['title']}]({r['file']})",
                s["case"],
                f"**{s['label']['primary']}** ({', '.join(s['label']['labels'])})",
                s.get("family", "—"),
                "—" if s.get("n_significant") is None else str(s["n_significant"]),
            ]
        )
    doc.h(2, "Özet")
    doc.text(
        "Vaka etiketi deterministik kuraldan gelir (docs/labels.md). Son sütun: evren tablosunda "
        "hisseler arası Holm'a göre anlamlı hisse sayısı (06'da: test döneminde Holm'a göre "
        "anlamlı varyant sayısı)."
    )
    doc.table(["Rapor", "Vaka", "Vaka etiketi", "Evren testi", "Anlamlı (Holm)"], rows)
    body = doc.render()
    check_evidence(run, body, doc.static)
    all_envelopes = [c.envelope for r in results for c in r["run"].calls]
    text = header("00 — Araştırma raporları dizini", meta, all_envelopes) + "\n" + body
    (out / "00_index.md").write_text(text, encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    u = study_universe()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--as-of", default=u["analysis_date"])
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--only", nargs="*", default=None, help="ör. 01_reversal 03_weekday")
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args(argv)
    if args.as_of != u["analysis_date"]:
        parser.error("raporlar analiz tarihinde üretilir (araç çağrıları sabit tarihlidir)")
    commit, dirty = git_state()
    if dirty and not args.allow_dirty:
        print("Çalışma ağacı kirli: önce commit et ya da --allow-dirty ver.", file=sys.stderr)
        return 2
    out = args.out or HERE / "reports" / args.as_of
    out.mkdir(parents=True, exist_ok=True)
    meta = {
        "as_of": args.as_of,
        "commit": commit,
        "dirty": dirty,
        "rules": "strategies_v1",
        "command": "python research/build_reports.py",
    }
    modules = [importlib.import_module(m) for m in REPORTS]
    if args.only:
        modules = [m for m in modules if m.SLUG in args.only]
    results = []
    for module in modules:
        print(f"{module.SLUG} ...", flush=True)
        try:
            results.append(write_report(out, module, u, meta))
        except ReportError as error:
            print(f"HATA: {error}", file=sys.stderr)
            return 1
    if not args.only:
        write_index(out, results, meta)
    envelopes = [c.envelope for r in results for c in r["run"].calls]
    digest, sources = sources_fingerprint(envelopes)
    manifest = {
        **meta,
        "data_fingerprint": digest,
        "data_sources": sources,
        "reports": [{k: v for k, v in r.items() if k != "run"} for r in results],
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Yazıldı: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
