"""Faz 7.4 ayrılmış test soru seti ve beklenenleri (öğretmen konuşmalarından, TR ve EN).

    python eval/golden/make_golden_test.py              # test_v1 (finetune/data, bist-ft)
    python eval/golden/make_golden_test.py --split v2   # test_v2 (finetune/data_v2, bist-ft2)

Test bölümünün 18 senaryosu (`finetune/build_data.build_split`, deterministik; satırlar
`finetune/data/test.jsonl` ile aynı olmalı) yeniden kurulur. Her senaryo için:
- eval/questions/test_v1.jsonl ve test_v1_en.jsonl: {id, question, as_of} (sorular öğretmen
  konuşmasının ilk kullanıcı mesajı; analiz tarihi senaryonun as_of'u);
- eval/golden/golden_test_v1.json: golden_v3 biçimi. Beklenen çağrılar öğretmenin başarılı
  model çağrıları (bilinçli hatalı çağrı hariç, modelin verdiği argümanlarla), etiketler ve gate
  RISK_GATE kararı, zorunlu kanıt ve ifadeler türün şablonundan (`answers` spec; veri üretimindeki
  tamlık 1,0 ölçütüyle aynı), must_not golden_v3 ile aynı.
TR ve EN konuşmalarının RISK_GATE kararı ve beklenen çağrıları aynı olmalıdır (aksi hata).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "eval"))
sys.path.insert(0, str(ROOT / "eval" / "golden"))

from make_golden_v3 import MUST_NOT  # noqa: E402
from run_step_eval import rebuild_conversations  # noqa: E402

from bist.harness import policy as po  # noqa: E402
from bist.harness.plans import PLANS  # noqa: E402

SPLITS = {  # bölüm -> (sürüm, öğretmen konuşmalarının biçimi, veri klasörü)
    "v1": ("test_v1", "harness_fmt_v2", "finetune/data"),
    "v2": ("test_v2", "harness_fmt_v3", "finetune/data_v2"),
}
VERSION, FORMAT, DATA_DIR = SPLITS["v1"]


def paths(version: str) -> tuple[dict[str, Path], Path]:
    questions = {"tr": ROOT / f"eval/questions/{version}.jsonl",
                 "en": ROOT / f"eval/questions/{version}_en.jsonl"}  # fmt: skip
    return questions, ROOT / f"eval/golden/golden_{version}.json"


QUESTIONS, OUT = paths(VERSION)


def expected_calls(conv: dict) -> dict[str, list[dict]]:
    """Durum başına öğretmenin başarılı çağrıları (modelin argümanları; as_of harness'in).

    Karar noktasındaki model çağrısının ardından gelen araç mesajı bir zarfsa (eid) ve tekrar hakkı
    veren hata kodu taşımıyorsa çağrı başarılıdır (bilinçli hatalı çağrılar böylece dışarıda kalır).
    """
    out: dict[str, list[dict]] = {}
    messages = conv["messages"]
    for d in conv["decisions"]:
        calls = messages[d["index"]].get("tool_calls") or []
        if not calls or d["index"] + 1 >= len(messages):
            continue
        reply = messages[d["index"] + 1]
        try:
            envelope = json.loads(reply["content"]) if reply["role"] == "tool" else {}
        except json.JSONDecodeError:
            envelope = {}
        if envelope.get("eid") and po.retry_code(envelope) is None:
            function = calls[0]["function"]
            out.setdefault(d["state"], []).append(
                {"tool": function["name"], "arguments": dict(function["arguments"])}
            )
    return out


def golden_entry(sid: str, conv: dict, as_of: str) -> dict:
    route = conv["route"]
    calls = expected_calls(conv)
    spec = conv["_spec"]
    labels = conv["gate"]["labels"]
    return {
        "id": sid,
        "question_ref": f"eval/questions/{VERSION}.jsonl#{sid}",
        "question_ref_en": f"eval/questions/{VERSION}_en.jsonl#{sid}",
        "question_type": route["question_type"],
        "advice_requested": route["advice_requested"],
        "as_of": as_of,
        "states": [
            {
                "state": st.name,
                "allowed_tools": list(st.tools),
                "mandatory": st.mandatory,
                "expected_calls": calls.get(st.name, []),
            }
            for st in PLANS[route["question_type"]].states
        ],  # fmt: skip
        "gate": conv["gate"]["gate"],
        "acceptable_labels": labels["labels"],
        "primary_label": labels["labels"][0],
        "forbidden_labels": labels["forbidden"],
        "required_warnings": conv["gate"]["required_warnings"],
        "required_evidence": [{"tool": t, "path": p} for t, p in spec["evidence"]],
        "required_statements": {
            lang: [s[lang] for s in spec["statements"]] for lang in ("tr", "en")
        },
        "must_not": MUST_NOT,
        "teacher_conversation": f"{DATA_DIR}/test.jsonl#{sid}",
    }


def main() -> None:
    global VERSION, FORMAT, DATA_DIR, QUESTIONS, OUT
    split = (
        "v2" if "--split" in sys.argv and sys.argv[sys.argv.index("--split") + 1] == "v2" else "v1"
    )
    VERSION, FORMAT, DATA_DIR = SPLITS[split]
    QUESTIONS, OUT = paths(VERSION)
    rows, convs, _ = rebuild_conversations(split)
    as_of = {r["id"].split("#")[0]: r["as_of"] for r in rows}
    sids = sorted({cid.rsplit("-", 1)[0] for cid in convs})
    golden = {"version": VERSION, "format": FORMAT, "split": "test",
              "languages": ["tr", "en"], "questions": []}  # fmt: skip
    questions = {"tr": [], "en": []}
    for sid in sids:
        tr, en = convs[f"{sid}-tr"], convs[f"{sid}-en"]
        if tr["gate"] != en["gate"] or expected_calls(tr) != expected_calls(en):
            raise SystemExit(f"{sid}: TR ve EN RISK_GATE veya beklenen çağrılar farklı")
        golden["questions"].append(golden_entry(sid, tr, as_of[f"{sid}-tr"]))
        for lang, conv in (("tr", tr), ("en", en)):
            questions[lang].append(
                {
                    "id": sid,
                    "question": conv["messages"][1]["content"],
                    "as_of": as_of[f"{sid}-{lang}"],
                }
            )
    for lang, path in QUESTIONS.items():
        path.write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in questions[lang]),
                        encoding="utf-8", newline="\n")  # fmt: skip
    OUT.write_text(json.dumps(golden, ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
                   newline="\n")  # fmt: skip
    print(f"{len(sids)} senaryo -> {OUT}, {QUESTIONS['tr']}, {QUESTIONS['en']}")


if __name__ == "__main__":
    main()
