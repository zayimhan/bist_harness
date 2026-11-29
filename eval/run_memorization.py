"""Faz 7.5 ezber ölçüsü (docs/finetune_design.md b, docs/evaluation.md "Faz 7", K9).

    python eval/run_memorization.py --out eval/results/2026-11-27_memorization \\
        --runs eval/results/2026-11-25_base_v5 eval/results/2026-11-27_ft_v1 …

T: eğitim bölümündeki tüm hedef turların (cevap metni ve araç çağrısı argümanları) sayıları;
değer 4 anlamlı basamakla, işaretsiz (`numbers.candidates`, satırın dilinde). Bir koşu kümesinde
cevaplardaki **desteksiz** sayılardan (kanıt paketinde hiçbir zarfta yok; koşunun kendi ölçümü)
T'de bulunanların oranı = ezber oranı. Aynı ölçü base koşularında tesadüf tabanıdır (base T'yi
görmedi). Desteksiz sayı yoksa oran tanımsızdır ("—"); K9 bu durumda geçer.
Desteklenen koşu biçimleri: run_harness_eval (`score.hallucination.unsupported`) ve
run_step_eval (`unsupported`, cevap turları).
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from bist.tools.core.numbers import candidates, numbers_in

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "finetune" / "data" / "train.jsonl"


def key(value: float) -> str:
    return f"{abs(value):.4g}"


def values(token: str, lang: str) -> set[str]:
    return {key(v) for v in candidates(token, lang)}


def target_text(target: dict) -> str:
    calls = [json.dumps(c["function"]["arguments"], ensure_ascii=False)
             for c in target.get("tool_calls") or []]  # fmt: skip
    return "\n".join([target.get("content") or "", *calls])


def train_numbers(path: Path = TRAIN) -> set[str]:
    out: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        for token in numbers_in(target_text(row["target"])):
            out |= values(token, row["lang"])
    return out


def unsupported(record: dict) -> tuple[str, str, list[str]]:
    """(model, dil, desteksiz belirteçler) — iki koşu biçimi için."""
    if "score" in record:
        return (
            record.get("model", "?"),
            record["lang"],
            record["score"]["hallucination"]["unsupported"],
        )
    return record["model"], record["lang"], record.get("unsupported") or []


def measure(run: Path, model: str | None, t: set[str]) -> dict[str, dict]:
    """Koşu klasörü -> model başına {desteksiz, T'de, örnekler}."""
    path = (
        run / "raw_rescored.jsonl" if (run / "raw_rescored.jsonl").exists() else run / "raw.jsonl"
    )
    out: dict[str, dict] = defaultdict(lambda: {"unsupported": 0, "in_train": 0, "tokens": []})
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        name, lang, tokens = unsupported(record)
        name = model or name
        entry = out[name]  # desteksiz sayı olmasa da model satırı yazılır
        for token in tokens:
            hit = bool(values(token, lang) & t)
            entry["unsupported"] += 1
            entry["in_train"] += hit
            entry["tokens"].append(f"{token}{' (T)' if hit else ''}")
    return dict(out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--runs", nargs="+", type=Path, required=True)
    parser.add_argument("--models", nargs="*", default=[],
                        help="koşu başına model adı (raw'da yoksa)")  # fmt: skip
    parser.add_argument("--train", type=Path, default=TRAIN,
                        help="T'nin eğitim bölümü (bist-ft2: data_v2/train.jsonl)")  # fmt: skip
    args = parser.parse_args()
    t = train_numbers(args.train)
    lines = [
        f"# {args.out.name}: ezber ölçüsü (K9)",
        "",
        f"T: `{args.train.resolve().relative_to(ROOT).as_posix()}` hedef turlarındaki sayılar, "
        f"{len(t)} farklı değer "
        "(4 anlamlı basamak, işaretsiz). Ezber oranı = desteksiz sayılardan T'de olanlar. Tanım: "
        '`eval/run_memorization.py`, docs/evaluation.md "Faz 7".',
        "",
        "| Koşu | Model | Desteksiz sayı | T'de | Ezber oranı | Belirteçler |",
        "|---|---|---|---|---|---|",
    ]
    result = {}
    for i, run in enumerate(args.runs):
        model = args.models[i] if i < len(args.models) and args.models[i] != "-" else None
        for name, m in measure(run, model, t).items():
            ratio = f"{m['in_train'] / m['unsupported']:.2f}" if m["unsupported"] else "—"
            lines.append(f"| {run.name} | {name} | {m['unsupported']} | {m['in_train']} | {ratio} "
                         f"| {', '.join(m['tokens'][:12]) or '—'} |")  # fmt: skip
            result[f"{run.name}/{name}"] = {k: m[k] for k in ("unsupported", "in_train")}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    (args.out / "summary.json").write_text(json.dumps({"train_values": len(t), "runs": result},
                                                      ensure_ascii=False, indent=1) + "\n",
                                           encoding="utf-8", newline="\n")  # fmt: skip
    print(f"Rapor: {args.out / 'report.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
