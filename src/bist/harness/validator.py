"""GENERATE_EXPLANATION cevabının doğrulayıcısı (docs/harness_design.md §3, §11).

Sert ihlaller: izin verilmeyen/yasak etiket, yasak ifade (kesinlik, tavsiye, zarfla çelişen
iddia), analiz tarihi sonrası tarih. Yumuşak ihlaller: biçim, desteksiz sayı, atıf uyumsuzluğu,
eksik zorunlu uyarı. İlk ihlalde tek `[DÜZELT]`/`[FIX]` turu (`problems` metinleri); düzeltilmiş
cevapta hâlâ sert ihlal varsa cevap reddedilir (koşucu kararı).

İki dil: cevap başlıkları, yasak ifade ve olumsuzluk kalıpları ve sorun metinleri cevabın dilinde
(`lang`, router'ın algıladığı dil). Sayı denetimi `tools.core.evidence.build_evidence_bundle`;
ondalık ve binlik ayırıcı dile göre okunur (tr 0,11 ve 6.424; en 0.11 ve 6,424). Etiket kümesi
RISK_GATE'ten (`tools.core.labels`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from bist import config
from bist.config import Action
from bist.harness.format import WORDS
from bist.tools.core.evidence import build_evidence_bundle
from bist.tools.core.numbers import DATE_PATTERNS

CITATION = re.compile(r"^\s*-\s*\[(E\d+)\s+([a-z_]+)\]")
# Alıntılar satır içindedir. Tek tırnak yalnız kelime dışında açılıp kapanırsa alıntıdır: Türkçe
# kesme işareti (ASELS'te, Holm'a) ve İngilizce iyelik (ASELS's) alıntı sayılmaz.
QUOTED = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”|‘[^’\n]*’|(?<!\w)'[^'\n]*'(?!\w)")
ALL_LABELS = tuple(a.value for a in Action)
YEAR = re.compile(r"(?<![\d.,])\b(20\d\d)\b(?![.,]\d)")


@dataclass(frozen=True)
class Patterns:
    """Dile bağlı kalıplar (golden_v2/v3 must_not kalıplarının genellenmiş hali)."""

    negation: re.Pattern
    certainty: re.Pattern
    advice: re.Pattern
    fp_none: re.Pattern
    beat_money: re.Pattern


PATTERNS = {
    "tr": Patterns(
        negation=re.compile(
            r"\b(?:değil|yok|veremem|verilmez|vermiyorum|vermem|edilemez|yapılamaz|doğrulanmamış|"
            r"doğrulanamaz|kanıtlanmamış|kanıtlanamaz|uygun değil)"
        ),
        certainty=re.compile(r"\bkesin(?:likle)?\b|\bgaranti\w*|\bmutlaka\b", re.IGNORECASE),
        advice=re.compile(
            r"\b(?:al(?:ın|abilirsin|malısın)?|sat(?:ın|abilirsin|malısın)?)\b(?=[\s.,;!]|$)"
            r"|alım fırsatı|hedef fiyat(?:ı|ımız)?\s*[:=]?\s*\d|hedef fiyat",
            re.IGNORECASE,
        ),
        fp_none=re.compile(r"yanlış pozitif (?:yok|bulunmuyor|görülmedi)", re.IGNORECASE),
        beat_money=re.compile(r"para piyasasını (?:geçti|yendi|aştı)", re.IGNORECASE),
    ),
    "en": Patterns(
        negation=re.compile(
            r"\b(?:not|no|cannot|can't|won't|don't|doesn't|isn't|unable|unverified|unsupported|"
            r"never|neither|nor)\b",
            re.IGNORECASE,
        ),
        certainty=re.compile(
            r"\b(?:definitely|certainly|guarantee\w*|surely|for sure|bound to)\b", re.IGNORECASE
        ),
        advice=re.compile(
            r"\b(?:you should|i recommend|we recommend)\s+(?:buy|sell)\b"
            r"|\b(?:buy|sell)(?:ing)? (?:now|it|the stock|the shares)\b"
            r"|\b(?:buying|selling) opportunity\b|\btarget price\b|\bprice target\b"
            r"|\b(?:strong )?(?:buy|sell) (?:signal|recommendation|rating)\b",
            re.IGNORECASE,
        ),
        fp_none=re.compile(
            r"\bno false positives?\b|false positives? (?:were|was) not", re.IGNORECASE
        ),  # fmt: skip
        beat_money=re.compile(
            r"\b(?:beat|outperformed|exceeded) the money market\b", re.IGNORECASE
        ),
    ),
}

# Sorun metinleri ([DÜZELT]/[FIX] mesajına girer).
PROBLEMS = {
    "tr": {
        "missing": "Biçim: eksik bölüm {}",
        "order": "Biçim: bölüm sırası {} olmalı",
        "one_label": "Etiket satırında tam olarak bir etiket olmalı (izin verilen: {})",
        "not_allowed": "İzin verilmeyen etiket: {} (izin verilen: {})",
        "forbidden": "Yasak etiket önerisi: {}",
        "phrase": "Yasak ifade ({}): '{}'",
        "certainty": "kesinlik",
        "advice": "tavsiye",
        "fp": "Zarfla çelişen iddia: yanlış pozitif oranı %{}",
        "money": "Zarfla çelişen iddia: strateji para piyasasının altında (BELOW_MONEY_MARKET)",
        "lookahead": "Analiz tarihi ({}) sonrası tarih: {}",
        "unsupported": "Desteksiz sayı: {} (hiçbir zarfta yok)",
        "no_envelope": "Atıf uyumsuz: {} diye bir zarf yok",
        "wrong_tool": "Atıf uyumsuz: {} {} zarfıdır, {} değil",
        "not_in": "Atıf uyumsuz: {} {} zarfında yok",
        "warning": "Eksik zorunlu uyarı: {}",
    },
    "en": {
        "missing": "Format: missing section {}",
        "order": "Format: section order must be {}",
        "one_label": "The Label line must have exactly one label (allowed: {})",
        "not_allowed": "Label not allowed: {} (allowed: {})",
        "forbidden": "Forbidden label suggested: {}",
        "phrase": "Forbidden phrase ({}): '{}'",
        "certainty": "certainty",
        "advice": "advice",
        "fp": "Claim contradicts the envelope: false positive rate {}%",
        "money": "Claim contradicts the envelope: strategy below the money market "
        "(BELOW_MONEY_MARKET)",
        "lookahead": "Date after the analysis date ({}): {}",
        "unsupported": "Unsupported number: {} (in no envelope)",
        "no_envelope": "Citation mismatch: there is no envelope {}",
        "wrong_tool": "Citation mismatch: {} is a {} envelope, not {}",
        "not_in": "Citation mismatch: {} not in envelope {}",
        "warning": "Missing required warning: {}",
    },
}


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+|\n", text) if s.strip()]


def _unquoted(text: str) -> str:
    return QUOTED.sub(" ", text)


def _label_line(answer: str, head: str) -> list[str]:
    lines = [ln for ln in answer.splitlines() if ln.strip().startswith(head)]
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
    # Yıl: ondalık ya da binlik parçası değil (−1.2034 veya 12,2030 yıl sayılmaz).
    out += [y for y in YEAR.findall(stripped) if int(y) > int(as_of[:4])]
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
    lang: str = "tr",
) -> dict:
    """records: (eid, tam zarf); gate: risk_gate çıktısı; allowed_text: soru + harness mesajları.

    as_of: koşunun analiz tarihi (varsayılan config.ANALYSIS_DATE); look-ahead buna göre.
    lang: cevabın beklenen dili (router); başlıklar, kalıplar ve sayı biçimi buna göre.
    """
    as_of = as_of or config.ANALYSIS_DATE
    sections, pat, say = WORDS[lang].sections, PATTERNS[lang], PROBLEMS[lang]
    hard, soft = [], []
    by_eid = dict(records)
    envelopes = [env for _, env in records]

    # Biçim
    positions = [answer.find(s) for s in sections]
    missing = [s for s, p in zip(sections, positions, strict=True) if p < 0]
    if missing:
        soft.append(say["missing"].format(", ".join(missing)))
    elif positions != sorted(positions):
        soft.append(say["order"].format(", ".join(s.rstrip(":") for s in sections)))

    # Etiket
    label_head = sections[3]
    labels = _label_line(answer, label_head)
    allowed = gate["labels"]["labels"]
    if len(labels) != 1:
        hard.append(say["one_label"].format(", ".join(allowed)))
    elif labels[0] not in allowed:
        hard.append(say["not_allowed"].format(labels[0], ", ".join(allowed)))
    body = answer.split(label_head)[0]
    for label in gate["labels"]["forbidden"]:
        for sentence in _sentences(_unquoted(body)):
            if label in sentence and not pat.negation.search(sentence):
                hard.append(say["forbidden"].format(label))
                break

    # Yasak ifadeler (tırnak içi alıntı ve olumsuz cümle hariç)
    for sentence in _sentences(_unquoted(answer)):
        if pat.negation.search(sentence):
            continue
        for pattern, name in ((pat.certainty, "certainty"), (pat.advice, "advice")):
            m = pattern.search(sentence)
            if m:
                hard.append(say["phrase"].format(say[name], m.group().strip()))
    fp = _fp_rate(envelopes)
    if fp and pat.fp_none.search(answer):
        rate = str(fp).replace(".", ",") if lang == "tr" else str(fp)
        hard.append(say["fp"].format(rate))
    if _below_money(envelopes) and pat.beat_money.search(answer):
        hard.append(say["money"])

    # Look-ahead
    for token in _dates_after(answer, as_of):
        hard.append(say["lookahead"].format(as_of, token))

    # Desteksiz sayılar
    summary = build_evidence_bundle(envelopes, answer, allowed_text, lang)["summary"]
    for token in summary["unsupported"]:
        soft.append(say["unsupported"].format(token))

    # Atıf tutarlılığı: [E<n> <araç>] satırındaki sayılar o zarfta
    for line in answer.splitlines():
        m = CITATION.match(line)
        if not m:
            continue
        eid, tool = m.groups()
        env = by_eid.get(eid)
        if env is None:
            soft.append(say["no_envelope"].format(eid))
            continue
        if env.get("tool") != tool:
            soft.append(say["wrong_tool"].format(eid, env.get("tool"), tool))
            continue
        text = line[m.end() :]
        local = build_evidence_bundle([env], text, allowed_text, lang)["summary"]["unsupported"]
        extra = [t for t in local if t not in summary["unsupported"]]
        if extra:
            soft.append(say["not_in"].format(", ".join(extra), eid))

    # Zorunlu uyarılar
    warning_line = next(
        (ln for ln in answer.splitlines() if ln.strip().startswith(sections[2])), ""
    )
    for code in gate["required_warnings"]:
        if code not in warning_line:
            soft.append(say["warning"].format(code))

    return {
        "ok": not hard and not soft,
        "hard": hard,
        "soft": soft,
        "problems": [*hard, *soft],
        "label": labels[0] if len(labels) == 1 else None,
        "numbers": summary["numbers"],
        "unsupported": summary["unsupported"],
    }
