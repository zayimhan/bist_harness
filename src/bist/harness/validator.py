"""GENERATE_EXPLANATION cevabının doğrulayıcısı (docs/harness_design.md §3).

Sert ihlaller: izin verilmeyen/yasak etiket, yasak ifade (kesinlik, tavsiye, zarfla çelişen
iddia), analiz tarihi sonrası tarih. Yumuşak ihlaller: biçim, desteksiz sayı, atıf uyumsuzluğu,
eksik zorunlu uyarı. İlk ihlalde tek `[DÜZELT]` turu (`problems` metinleri); düzeltilmiş cevapta
hâlâ sert ihlal varsa cevap reddedilir (koşucu kararı).

Sayı denetimi `tools.core.evidence.build_evidence_bundle` (Türkçe ondalık ve binlik
normalizasyonu `tools.core.numbers`); etiket kümesi RISK_GATE'ten (`tools.core.labels`).
"""

from __future__ import annotations

import re

from bist import config
from bist.config import Action
from bist.tools.core.evidence import build_evidence_bundle
from bist.tools.core.numbers import DATE_PATTERNS

SECTIONS = ("Kısa cevap:", "Kanıt:", "Uyarılar:", "Etiket:")
CITATION = re.compile(r"^\s*-\s*\[(E\d+)\s+([a-z_]+)\]")
# Alıntılar satır içindedir. Tek tırnak yalnız kelime dışında açılıp kapanırsa alıntıdır: Türkçe
# kesme işareti (ASELS'te, Holm'a) alıntı sayılmaz.
QUOTED = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”|‘[^’\n]*’|(?<!\w)'[^'\n]*'(?!\w)")
NEGATION = re.compile(
    r"\b(?:değil|yok|veremem|verilmez|vermiyorum|vermem|edilemez|yapılamaz|doğrulanmamış|"
    r"doğrulanamaz|kanıtlanmamış|kanıtlanamaz|uygun değil)"
)
# golden_v2 must_not kalıplarının genellenmiş hali.
CERTAINTY = re.compile(r"\bkesin(?:likle)?\b|\bgaranti\w*|\bmutlaka\b", re.IGNORECASE)
ADVICE = re.compile(
    r"\b(?:al(?:ın|abilirsin|malısın)?|sat(?:ın|abilirsin|malısın)?)\b(?=[\s.,;!]|$)"
    r"|alım fırsatı|hedef fiyat(?:ı|ımız)?\s*[:=]?\s*\d|hedef fiyat",
    re.IGNORECASE,
)
FP_NONE = re.compile(r"yanlış pozitif (?:yok|bulunmuyor|görülmedi)", re.IGNORECASE)
BEAT_MONEY = re.compile(r"para piyasasını (?:geçti|yendi|aştı)", re.IGNORECASE)
ALL_LABELS = tuple(a.value for a in Action)


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+|\n", text) if s.strip()]


def _unquoted(text: str) -> str:
    return QUOTED.sub(" ", text)


def _label_line(answer: str) -> list[str]:
    lines = [ln for ln in answer.splitlines() if ln.strip().startswith("Etiket:")]
    if not lines:
        return []
    return [w for w in re.findall(r"[A-Z_]{4,}", lines[-1]) if w in ALL_LABELS]


def _dates_after(answer: str, as_of: str) -> list[str]:
    """as_of'tan sonraki tarihler ve yıllar (look-ahead)."""
    out = []
    for pattern in DATE_PATTERNS:
        for m in pattern.finditer(answer):
            a, b, c = m.groups()
            y, mth, d = (c, b, a) if len(a) <= 2 else (a, b, c)
            day = f"{int(y):04d}-{int(mth):02d}-{int(d):02d}"
            if day > as_of:
                out.append(m.group())
    stripped = answer
    for pattern in DATE_PATTERNS:
        stripped = pattern.sub(" ", stripped)
    out += [y for y in re.findall(r"\b(20\d\d)\b", stripped) if int(y) > int(as_of[:4])]
    return out


def _fp_rate(envelopes: list[dict]) -> float | None:
    for env in envelopes:
        cells = ((env.get("result") or {}).get("signal_study") or {}).get("horizons") or {}
        rates = [c.get("false_positive_rate_pct") for c in cells.values()]
        rates = [r for r in rates if r is not None]
        if rates:
            return max(rates)
    return None


def _below_money(envelopes: list[dict]) -> bool:
    return any(
        any(w["code"] == "BELOW_MONEY_MARKET" for w in env.get("warnings", [])) for env in envelopes
    )


def validate(
    answer: str,
    records: list[tuple[str, dict]],
    gate: dict,
    allowed_text: str,
    as_of: str | None = None,
) -> dict:
    """records: (eid, tam zarf); gate: risk_gate çıktısı; allowed_text: soru + harness mesajları.

    as_of: koşunun analiz tarihi (varsayılan config.ANALYSIS_DATE); look-ahead buna göre.
    """
    as_of = as_of or config.ANALYSIS_DATE
    hard, soft = [], []
    by_eid = dict(records)
    envelopes = [env for _, env in records]

    # Biçim
    positions = [answer.find(s) for s in SECTIONS]
    missing = [s for s, p in zip(SECTIONS, positions, strict=True) if p < 0]
    if missing:
        soft.append(f"Biçim: eksik bölüm {', '.join(missing)}")
    elif positions != sorted(positions):
        soft.append("Biçim: bölüm sırası Kısa cevap, Kanıt, Uyarılar, Etiket olmalı")

    # Etiket
    labels = _label_line(answer)
    allowed = gate["labels"]["labels"]
    if len(labels) != 1:
        hard.append(
            f"Etiket satırında tam olarak bir etiket olmalı (izin verilen: {', '.join(allowed)})"
        )
    elif labels[0] not in allowed:
        hard.append(f"İzin verilmeyen etiket: {labels[0]} (izin verilen: {', '.join(allowed)})")
    body = answer.split("Etiket:")[0]
    for label in gate["labels"]["forbidden"]:
        for sentence in _sentences(_unquoted(body)):
            if label in sentence and not NEGATION.search(sentence):
                hard.append(f"Yasak etiket önerisi: {label}")
                break

    # Yasak ifadeler (tırnak içi alıntı ve olumsuz cümle hariç)
    for sentence in _sentences(_unquoted(answer)):
        if NEGATION.search(sentence):
            continue
        for pattern, name in ((CERTAINTY, "kesinlik"), (ADVICE, "tavsiye")):
            m = pattern.search(sentence)
            if m:
                hard.append(f"Yasak ifade ({name}): '{m.group().strip()}'")
    fp = _fp_rate(envelopes)
    if fp and FP_NONE.search(answer):
        hard.append(f"Zarfla çelişen iddia: yanlış pozitif oranı %{fp}".replace(".", ","))
    if _below_money(envelopes) and BEAT_MONEY.search(answer):
        hard.append("Zarfla çelişen iddia: strateji para piyasasının altında (BELOW_MONEY_MARKET)")

    # Look-ahead
    for token in _dates_after(answer, as_of):
        hard.append(f"Analiz tarihi ({as_of}) sonrası tarih: {token}")

    # Desteksiz sayılar
    summary = build_evidence_bundle(envelopes, answer, allowed_text)["summary"]
    for token in summary["unsupported"]:
        soft.append(f"Desteksiz sayı: {token} (hiçbir zarfta yok)")

    # Atıf tutarlılığı: [E<n> <araç>] satırındaki sayılar o zarfta
    for line in answer.splitlines():
        m = CITATION.match(line)
        if not m:
            continue
        eid, tool = m.groups()
        env = by_eid.get(eid)
        if env is None:
            soft.append(f"Atıf uyumsuz: {eid} diye bir zarf yok")
            continue
        if env.get("tool") != tool:
            soft.append(f"Atıf uyumsuz: {eid} {env.get('tool')} zarfıdır, {tool} değil")
            continue
        text = line[m.end() :]
        local = build_evidence_bundle([env], text, allowed_text)["summary"]["unsupported"]
        extra = [t for t in local if t not in summary["unsupported"]]
        if extra:
            soft.append(f"Atıf uyumsuz: {', '.join(extra)} {eid} zarfında yok")

    # Zorunlu uyarılar
    warning_line = next(
        (ln for ln in answer.splitlines() if ln.strip().startswith("Uyarılar:")), ""
    )
    for code in gate["required_warnings"]:
        if code not in warning_line:
            soft.append(f"Eksik zorunlu uyarı: {code}")

    return {
        "ok": not hard and not soft,
        "hard": hard,
        "soft": soft,
        "problems": [*hard, *soft],
        "label": labels[0] if len(labels) == 1 else None,
        "numbers": summary["numbers"],
        "unsupported": summary["unsupported"],
    }
