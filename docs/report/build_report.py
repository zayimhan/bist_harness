"""Final report build: figures + HTML + PDF (one command).

    pip install -e ".[report]"
    python docs/report/build_report.py [--browser <path to msedge/chrome>] [--no-pdf]

Input: docs/report/final_report.md, docs/report/data/*.json (copied, SHA-256 in SOURCES.md).
Output: report/figures/*.png, report/final_report.html, report/final_report.pdf.
PDF: headless Microsoft Edge or Google Chrome (`--print-to-pdf`); no pandoc/LaTeX needed.
This script only builds the report; it is not imported by the analysis code.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "docs" / "report" / "final_report.md"
DATA = ROOT / "docs" / "report" / "data"
OUT = ROOT / "report"
BROWSERS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "msedge",
    "google-chrome",
    "chromium",
]

CSS = """
@page { size: A4; margin: 18mm 17mm 18mm 17mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.2pt; line-height: 1.42;
       color: #1a1a1a; background: #fff; }
h1 { font-size: 17pt; margin: 0.2em 0 0.4em; page-break-before: always; }
h1.first { page-break-before: avoid; }
h2 { font-size: 13pt; margin: 1.1em 0 0.4em; border-bottom: 1px solid #ccc; }
h3 { font-size: 11pt; margin: 0.9em 0 0.3em; }
table { border-collapse: collapse; margin: 0.5em 0 0.2em; font-size: 8.6pt; width: 100%;
        page-break-inside: auto; }
tr { page-break-inside: avoid; }
th, td { border: 1px solid #bbb; padding: 2px 5px; vertical-align: top; text-align: left; }
th { background: #eef1f4; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #f4f4f4; padding: 0 2px; }
pre { background: #f4f4f4; padding: 6px 8px; font-size: 8.4pt; white-space: pre-wrap; }
p.source { font-size: 8pt; color: #555; margin: 0.1em 0 0.8em; }
img { max-width: 100%; display: block; margin: 0.6em auto 0.2em; }
.cover { text-align: center; padding-top: 70mm; page-break-after: always; }
.cover h1 { page-break-before: avoid; font-size: 22pt; }
.cover p { font-size: 11.5pt; margin: 0.3em; }
blockquote { border-left: 3px solid #bbb; margin: 0.5em 0; padding: 0.1em 0.8em; color: #333; }
"""


def figures(out: Path) -> dict[str, Path]:
    import matplotlib  # noqa: PLC0415

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: PLC0415

    out.mkdir(parents=True, exist_ok=True)
    paths = {}

    # F1: training and validation loss (bist-ft, bist-ft2)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.3), sharey=True)
    for ax, model in zip(axes, ("bist-ft", "bist-ft2"), strict=True):
        hist = json.loads((DATA / f"loss_history_{model}.json").read_text(encoding="utf-8"))
        train = [(h["step"], h["loss"]) for h in hist if "loss" in h]
        evals = sorted({(h["step"], h["eval_loss"]) for h in hist if "eval_loss" in h})
        ax.plot(*zip(*train, strict=True), label="training loss", color="#2b6cb0")
        ax.plot(*zip(*evals, strict=True), "o-", label="validation loss", color="#c05621")
        ax.set_yscale("log")
        ax.set_title(model)
        ax.set_xlabel("optimizer step")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("loss (log scale)")
    axes[0].legend()
    fig.tight_layout()
    paths["f1"] = out / "f1_loss_curves.png"
    fig.savefig(paths["f1"], dpi=160)
    plt.close(fig)

    # F2: base vs bist-ft on the announcement's metrics (Phase 7, D setup)
    data = json.loads((DATA / "f2_base_vs_ft.json").read_text(encoding="utf-8"))
    blocks = [k for k in data if k[0].isdigit()]
    fig, axes = plt.subplots(1, len(blocks), figsize=(9, 3.4), sharey=True)
    for ax, block in zip(axes, blocks, strict=True):
        names = list(data[block])
        rate = {m: [v[m][0] / v[m][1] if isinstance(v[m], list) else v[m]
                    for v in data[block].values()] for m in ("base", "ft")}  # fmt: skip
        xs = range(len(names))
        ax.bar([x - 0.2 for x in xs], rate["base"], 0.4, label="base (Qwen3-4B)", color="#a0aec0")
        ax.bar([x + 0.2 for x in xs], rate["ft"], 0.4, label="bist-ft", color="#2b6cb0")
        ax.set_xticks(list(xs), [n.replace("Evidence completeness", "Completeness") for n in names],
                      rotation=30, ha="right", fontsize=8)  # fmt: skip
        ax.set_title(block, fontsize=9)
        ax.set_ylim(0, 1.05)
        ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylabel("rate / mean score")
    axes[0].legend(fontsize=8, loc="lower left")
    fig.tight_layout()
    paths["f2"] = out / "f2_base_vs_ft.png"
    fig.savefig(paths["f2"], dpi=160)
    plt.close(fig)
    return paths


def html(md_text: str, figs: dict[str, Path]) -> str:
    from markdown_it import MarkdownIt  # noqa: PLC0415

    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    for key, path in figs.items():  # figures are embedded so the HTML is self-contained
        data = base64.b64encode(path.read_bytes()).decode()
        md_text = md_text.replace(f"(figure:{key})", f"(data:image/png;base64,{data})")
    body = md.render(md_text)
    body = re.sub(r"<p>Source: (.*?)</p>", r'<p class="source">Source: \1</p>', body)
    body = body.replace("<h1>", '<h1 class="first">', 1)
    return (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>BIST Harness — '
        f"Final Technical Report</title><style>{CSS}</style></head><body>{body}</body></html>"
    )


def find_browser(given: str | None) -> str:
    for cand in [given] if given else BROWSERS:
        if cand and (Path(cand).exists() or shutil.which(cand)):
            return cand
    raise SystemExit("Edge/Chrome bulunamadı: --browser ile yol verin")


def pdf(html_path: Path, pdf_path: Path, browser: str) -> None:
    cmd = [browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           f"--print-to-pdf={pdf_path}", html_path.resolve().as_uri()]  # fmt: skip
    subprocess.run(cmd, check=True, capture_output=True, timeout=180)
    if not pdf_path.exists():
        raise SystemExit("PDF üretilemedi")


def page_count(pdf_path: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page[^s]", pdf_path.read_bytes()))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Final report: figures, HTML, PDF")
    parser.add_argument("--browser", help="msedge.exe or chrome.exe path")
    parser.add_argument("--no-pdf", action="store_true")
    args = parser.parse_args(argv)
    OUT.mkdir(exist_ok=True)
    figs = figures(OUT / "figures")
    html_path = OUT / "final_report.html"
    html_path.write_text(html(SRC.read_text(encoding="utf-8"), figs), encoding="utf-8")
    print(f"HTML: {html_path}")
    if not args.no_pdf:
        pdf_path = OUT / "final_report.pdf"
        pdf_path.unlink(missing_ok=True)
        pdf(html_path, pdf_path, find_browser(args.browser))
        print(f"PDF: {pdf_path} ({page_count(pdf_path)} pages)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
