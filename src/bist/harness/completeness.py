"""Evidence completeness (PDF §30; docs/harness_design.md §7): golden_v3 zorunlu kanıt ve ifadeleri.

Zorunlu kanıt: (araç, tam zarf yolu). Cevabın taahhüt edilen kanıtında (`build_evidence_bundle`
committed kaynakları) bu yol varsa karşılanmıştır; sayı tesadüfen başka bir alanla eşleşirse
sayılmaz.
Zorunlu ifade: sayıya indirgenemeyen kanıt (ör. "tamamlanmamış dokunuşlar dışlandı", "nedensellik
değildir"); cevabın dilindeki düzenli ifade, büyük/küçük harf duyarsız.
Tamlık = karşılanan (kanıt + ifade) / toplam zorunlu.
"""

from __future__ import annotations

import re

from bist.tools.core.evidence import build_evidence_bundle


def evidence_completeness(
    golden: dict, envelopes: list[dict], answer: str, lang: str = "tr", allowed_text: str = ""
) -> dict:
    """golden: golden_v3 soru kaydı; envelopes: koşudaki tam zarflar (oturum sırasıyla)."""
    bundle = build_evidence_bundle(envelopes, answer, allowed_text, lang)
    committed = {(s["tool"], s["path"]) for c in bundle["committed"] for s in c["sources"]}
    evidence = [
        {**item, "found": (item["tool"], item["path"]) in committed}
        for item in golden["required_evidence"]
    ]
    statements = [
        {**item, "found": bool(re.search(item["pattern"], answer, re.IGNORECASE))}
        for item in golden["required_statements"].get(lang, [])
    ]
    items = evidence + statements
    found = sum(x["found"] for x in items)
    return {
        "completeness": round(found / len(items), 4) if items else None,
        "found": found,
        "required": len(items),
        "missing": [x.get("path") or x["pattern"] for x in items if not x["found"]],
    }
