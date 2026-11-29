"""bist-ft2 veri raporu ve örnek konuşmalar (finetune/data_v2 -> report.md, samples.md).

    python finetune/report_data_v2.py

Rapor: bölüm/tür/alt tür/varyant/dil sayıları, parametre çeşitliliği (bist-ft verisi finetune/data
ile yan yana), elenme nedenleri, örnek ve cevap token dağılımı. Örnekler: her alt türden bir
konuşma (öğretilen son turun tam bağlamı), TR ve EN dönüşümlü.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "finetune" / "data_v2"
V1 = ROOT / "finetune" / "data"
SPLITS = ("train", "val", "test")
# Parametre çeşitliliği: (araç, alan) -> değer anahtarı.
DIVERSITY = (
    ("test_weekday_pattern", "pattern"),
    ("detect_reversal_events", "event_type"),
    ("detect_reversal_events", "conditions"),
    ("detect_reversal_events", "horizons"),
    ("run_backtest", "strategy"),
    ("run_backtest", "horizons"),
    ("run_backtest", "hold"),
    ("calculate_fundamental_change", "improvement"),
    ("calculate_fundamental_change", "horizons"),
    ("get_macro_context", "fx"),
    ("get_macro_context", "ticker"),
    ("calculate_indicators", "indicators"),
    ("rank_sector_relative_strength", "tickers"),
)


def load(folder: Path, name: str) -> list[dict]:
    path = folder / f"{name}.jsonl"
    return [json.loads(x) for x in path.read_text("utf-8").splitlines()] if path.exists() else []


def quantiles(values: list[int]) -> str:
    if not values:
        return "—"
    v = sorted(values)
    q = lambda p: v[min(len(v) - 1, int(p * len(v)))]  # noqa: E731
    return f"min {v[0]}, medyan {q(0.5)}, p90 {q(0.9)}, p99 {q(0.99)}, maks {v[-1]}"


def calls_of(row: dict) -> list[tuple[str, dict]]:
    target = row["target"]
    out = []
    for call in target.get("tool_calls") or []:
        fn = call.get("function", call)
        args = fn.get("arguments") or {}
        if isinstance(args, str):
            args = json.loads(args)
        out.append((fn["name"], args))
    return out


def key_of(field: str, value) -> str:
    if value is None:
        return "—"
    if field == "pattern" and isinstance(value, dict):
        t = value.get("type")
        detail = value.get("signs") or value.get("direction") or ""
        return f"{t}{':' + detail if detail else ''}"
    if field == "ticker":
        return "verildi"
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def diversity(rows: list[dict]) -> dict[tuple[str, str], Counter]:
    out: dict[tuple[str, str], Counter] = defaultdict(Counter)
    for row in rows:
        for tool, args in calls_of(row):
            for t, field in DIVERSITY:
                if t == tool:
                    out[(t, field)][key_of(field, args.get(field))] += 1
    return out


def top(counter: Counter, k: int = 4) -> str:
    total = sum(counter.values())
    if not total:
        return "—"
    items = ", ".join(f"{v} {n}" for v, n in counter.most_common(k))
    return f"{len(counter)} değer ({total} çağrı): {items}"


def report() -> str:
    data = {name: load(V2, name) for name in SPLITS}
    manifest = json.loads((V2 / "manifest.json").read_text("utf-8"))
    rejected = load(V2, "rejected")
    lines = ["# bist-ft2 veri raporu (finetune/data_v2)", "",
             f"Biçim {manifest['format']}, seed {manifest['seed']}, commit `{manifest['commit']}`; "
             f"en çok {manifest['max_tokens']} token/örnek, cevap ≤ "
             f"{manifest['max_answer_tokens']} "
             "token (B8). Tasarım docs/finetune_v2_design.md.", "",
             "## Örnek sayıları", "",
             "| | " + " | ".join(SPLITS) + " |", "|---|---|---|---|",
             "| örnek (karar noktası) | "
             + " | ".join(str(len(data[s])) for s in SPLITS) + " |"]  # fmt: skip
    scen = {s: len({r["id"].split("#")[0].rsplit("-", 1)[0] for r in data[s]}) for s in SPLITS}
    lines.append("| senaryo (TR+EN) | " + " | ".join(str(scen[s]) for s in SPLITS) + " |")
    lines.append(f"| dolmayan kota | {manifest['shortfall'] or '—'} | | |")
    for title, field in (("Tür", "kind"), ("Alt tür", "subtype"), ("Varyant", "variant"),
                         ("Dil", "lang")):  # fmt: skip
        counts = {s: Counter(r[field] for r in data[s]) for s in SPLITS}
        keys = sorted(set().union(*counts.values()))
        lines += ["", f"## {title} (örnek)", "", "| | " + " | ".join(SPLITS) + " |",
                  "|---|---|---|---|"]  # fmt: skip
        lines += [f"| {k} | " + " | ".join(str(counts[s][k]) for s in SPLITS) + " |" for k in keys]
    v1rows = load(V1, "train")
    d2, d1 = diversity(data["train"]), diversity(v1rows)
    lines += ["", "## Parametre çeşitliliği (eğitim bölümü, öğretilen çağrılar)", "",
              "| Araç.alan | bist-ft (finetune/data) | bist-ft2 (data_v2) |",
              "|---|---|---|"]  # fmt: skip
    lines += [f"| {t}.{f} | {top(d1[(t, f)])} | {top(d2[(t, f)])} |" for t, f in DIVERSITY]
    answers = [r["tokens"] - r["prompt_tokens"] for s in SPLITS for r in data[s]
               if r["state"] == "GENERATE_EXPLANATION"]  # fmt: skip
    lines += ["", "## Uzunluk", "",
              f"- Örnek token: {quantiles([r['tokens'] for s in SPLITS for r in data[s]])}",
              f"- Öğretilen cevap token (B8): {quantiles(answers)}", "",
              "## Elenenler", "", f"Toplam {len(rejected)} konuşma.", "",
              "| Neden | Sayı |", "|---|---|"]  # fmt: skip
    reasons = Counter(r["reason"].split(":")[0].split(" [")[0][:60] for r in rejected)
    lines += [f"| {k} | {v} |" for k, v in reasons.most_common()]
    by_sub = Counter(r["subtype"] for r in rejected)
    lines += [
        "",
        "Alt tür başına elenen: " + ", ".join(f"{k} {v}" for k, v in by_sub.most_common()),
    ]
    return "\n".join(lines) + "\n"


def render(messages: list[dict]) -> str:
    out = []
    for m in messages:
        role = m["role"]
        if role == "system":
            continue
        if m.get("tool_calls"):
            for name, args in calls_of({"target": m}):
                out.append(f"**model → {name}** `{json.dumps(args, ensure_ascii=False)}`")
            continue
        text = m.get("content") or ""
        if role == "tool":
            text = text if len(text) < 700 else text[:700] + " …(kısaltıldı)"
            out.append(f"**araç ({m.get('tool_name', '')})**\n```\n{text}\n```")
        elif role == "user":
            out.append(f"**kullanıcı / harness**\n```\n{text}\n```")
        else:
            out.append(f"**model**\n```\n{text}\n```")
    return "\n\n".join(out)


def samples() -> str:
    rows = [r for s in SPLITS for r in load(V2, s)]
    finals = [r for r in rows if r["state"] == "GENERATE_EXPLANATION" and r["variant"] == "ideal"]
    lines = ["# bist-ft2 örnek konuşmalar (her alt türden bir; TR ve EN dönüşümlü)", "",
             "Her örnek öğretilen son turun (cevap) tam bağlamıdır: soru, harness mesajları "
             "(fmt_v3 \"Sorudan\" satırı dahil), araç çağrıları ve model görünümü, hedef cevap. "
             "Sistem istemi "
             "gösterilmez.", ""]  # fmt: skip
    seen, i = set(), 0
    for sub in sorted({r["subtype"] for r in finals}):
        lang = "tr" if i % 2 == 0 else "en"
        pick = next((r for r in finals if r["subtype"] == sub and r["lang"] == lang), None) or next(
            r for r in finals if r["subtype"] == sub
        )
        seen.add(sub)
        i += 1
        lines += [f"## {i}. {sub} ({pick['lang']}, {pick['split']}, {pick['id']})", "",
                  render([*pick["messages"], pick["target"]]), ""]  # fmt: skip
    variants = [r for r in rows if r["variant"] != "ideal" and r["state"] == "GENERATE_EXPLANATION"]
    for name in ("call:entity_mismatch", "answer:wrong_p", "answer:wrong_direction"):
        pick = next((r for r in variants if r["variant"] == name), None)
        if pick:
            i += 1
            lines += [f"## {i}. varyant {name} ({pick['subtype']}, {pick['lang']}, {pick['id']})",
                      "", render([*pick["messages"], pick["target"]]), ""]  # fmt: skip
    return "\n".join(lines) + "\n"


def main() -> int:
    (V2 / "report.md").write_text(report(), encoding="utf-8", newline="\n")
    (V2 / "samples.md").write_text(samples(), encoding="utf-8", newline="\n")
    print(f"Rapor: {V2 / 'report.md'}\nÖrnekler: {V2 / 'samples.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
