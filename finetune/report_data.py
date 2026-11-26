"""Faz 5 (e) veri raporu: finetune/data/*.jsonl -> finetune/data/report.md.

python finetune/report_data.py
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "finetune" / "data"
SPLITS = ("train", "val", "test")


def load(name: str) -> list[dict]:
    path = DATA / f"{name}.jsonl"
    return [json.loads(x) for x in path.read_text("utf-8").splitlines()] if path.exists() else []


def quantiles(values: list[int]) -> str:
    if not values:
        return "—"
    v = sorted(values)

    def q(p: float) -> int:
        return v[min(len(v) - 1, int(p * len(v)))]

    return f"min {v[0]}, medyan {q(0.5)}, p90 {q(0.9)}, p99 {q(0.99)}, maks {v[-1]}"


def table(title: str, counts: dict[str, Counter], keys: list[str]) -> list[str]:
    lines = [
        f"### {title}",
        "",
        "| | " + " | ".join(SPLITS) + " |",
        "|" + "---|" * (len(SPLITS) + 1),
    ]
    for key in keys:
        lines.append(f"| {key} | " + " | ".join(str(counts[s].get(key, 0)) for s in SPLITS) + " |")
    return [*lines, ""]


def conversations(rows: list[dict]) -> dict[str, dict]:
    """Örnek id'si '<konuşma>#<n>': konuşma başına ilk satır."""
    out = {}
    for r in rows:
        out.setdefault(r["id"].split("#")[0], r)
    return out


def main() -> None:
    manifest = json.loads((DATA / "manifest.json").read_text("utf-8"))
    rows = {s: load(s) for s in SPLITS}
    convs = {s: conversations(rows[s]) for s in SPLITS}
    rejected = load("rejected")
    lines = [
        "# Faz 5 eğitim verisi raporu",
        "",
        f"Üretim: `python finetune/build_data.py` (seed {manifest['seed']}, commit "
        f"`{manifest['commit']}`, biçim {manifest['format']}, en fazla {manifest['max_tokens']} "
        "token). Bölümler ve kurallar: docs/finetune_design.md (b–e), `finetune/splits.py`.",
        "",
        "## Bölüm başına",
        "",
        "| Bölüm | Örnek (karar noktası) | Konuşma | Elenen konuşma | Analiz tarihleri |",
        "|---|---|---|---|---|",
    ]
    for s in SPLITS:
        rej = sum(r["split"] == s for r in rejected)
        lines.append(f"| {s} | {len(rows[s])} | {len(convs[s])} | {rej} | "
                     f"{', '.join(manifest['splits'][s]['dates'])} |")  # fmt: skip
    lines.append("")
    quotas = manifest.get("quotas", {})
    if quotas:
        lines += ["Tür kotası (senaryo; her biri TR + EN): "
                  + "; ".join(f"{s} " + ", ".join(f"{k} {v}" for k, v in quotas[s].items())
                              for s in SPLITS),  # fmt: skip
                  "", f"Dolmayan kota: {manifest.get('shortfall') or 'yok'}.", ""]  # fmt: skip
    kinds = sorted({r["kind"] for s in SPLITS for r in rows[s]})
    lines += ["## Dağılımlar (konuşma)", ""]
    lines += table(
        "Soru türü", {s: Counter(c["kind"] for c in convs[s].values()) for s in SPLITS}, kinds
    )
    lines += table(
        "Dil", {s: Counter(c["lang"] for c in convs[s].values()) for s in SPLITS}, ["tr", "en"]
    )
    variants = sorted({c["variant"] for s in SPLITS for c in convs[s].values()})
    lines += table("İdeal / hata türü", {s: Counter(c["variant"] for c in convs[s].values())
                                         for s in SPLITS}, variants)  # fmt: skip
    states = sorted({r["state"] for s in SPLITS for r in rows[s]})
    lines += ["## Dağılımlar (örnek)", ""]
    lines += table(
        "Karar noktası (durum)", {s: Counter(r["state"] for r in rows[s]) for s in SPLITS}, states
    )
    ents = defaultdict(Counter)
    for s in SPLITS:
        for c in convs[s].values():
            ents[s][c["as_of"]] += 1
    lines += ["## Token uzunluğu (HF şablonu, araç alt kümesiyle; bağlam + hedef)", ""]
    for s in SPLITS:
        lines.append(f"- {s}: {quantiles([r['tokens'] for r in rows[s]])}")
    longest = max((r for s in SPLITS for r in rows[s]), key=lambda r: r["tokens"], default=None)
    if longest:
        lines += ["", f"En uzun örnek: `{longest['id']}` ({longest['split']}, {longest['kind']}, "
                  f"{longest['state']}, {longest['variant']}) **{longest['tokens']} token** "
                  f"(bağlam {longest['prompt_tokens']})."]  # fmt: skip
    total_target = sum(r["tokens"] - r["prompt_tokens"] for r in rows["train"])
    lines += ["", f"Eğitim bölümünde toplam token {sum(r['tokens'] for r in rows['train'])}, "
              f"öğretilen (hedef) token {total_target}.", ""]  # fmt: skip
    lines += ["## Elenenler", "", f"Toplam {len(rejected)} konuşma.", ""]
    reasons = Counter(r["reason"].split(":")[0].split(" [")[0].split(" ")[0] for r in rejected)
    lines += ["| Neden (ilk sözcük) | Sayı |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in reasons.most_common()]
    lines += ["", "Ayrıntı (ilk 30):", ""]
    lines += [f"- {r['id']} {r['kind']} {r['entity']} {r['as_of']} {r['variant']}: {r['reason']}"
              for r in rejected[:30]]  # fmt: skip
    lines += ["", "## Dosyalar", "", "| Dosya | Bayt | SHA-256 |", "|---|---|---|"]
    lines += [f"| {k} | {v['bytes']} | `{v['sha256']}` |" for k, v in manifest["files"].items()]
    (DATA / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(DATA / "report.md")


if __name__ == "__main__":
    main()
