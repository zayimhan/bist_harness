"""Model cevabındaki sayıları ayrıştırma (Türkçe ve İngilizce biçim, tarihler hariç).

Eval sadakat ölçüsü (eval/run_model_eval.py) ve kanıt paketi (tools.core.evidence) aynı
ayrıştırıcıyı kullanır. Binlik "." ve ondalık "," (1.234,56) ile İngilizce biçim (1,234.56)
tanınır; dil verilmezse belirsiz durumlarda (13.704) iki yorum da aday olur. Dil verilirse
(`lang="tr"` / `"en"`) üç haneli grup o dilin binlik ayırıcısıyla okunur (tr 6.424 = 6424,
en 6,424 = 6424); tek yorumlu yabancı biçim (tr metinde 0.11, en metinde 0,11) ondalık sayılır.
Ondalık basamak sayısı yuvarlama toleransını belirler (decimals). Tarihler ve satır başı liste
numaraları sayı sayılmaz.
"""

from __future__ import annotations

import re

NUMBER = re.compile(r"(?<![\w.,])[-−]?\d[\d.,]*\d|(?<![\w.,])[-−]?\d")
DATE_PATTERNS = [
    re.compile(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b"),  # 10.09.2026
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),  # 2026-09-10
    re.compile(r"\b(\d{4})\.(\d{1,2})\.(\d{1,2})\b"),  # 2026.9.10
]
# Dönem kodu ondalık yazımı: "2026.2" = 2026_2 (yıl, çeyrek 1-4).
PERIOD_TOKEN = re.compile(r"(20\d\d)\.([1-4])")
PERIOD_CODE = re.compile(r"\b(20\d\d)_([1-4])\b")


def strip_dates(text: str) -> str:
    for pattern in DATE_PATTERNS:
        text = pattern.sub(" ", text)
    return re.sub(r"^\s*\d+[.)]\s", " ", text, flags=re.MULTILINE)  # liste numaraları


THOUSANDS = {"tr": ".", "en": ","}


def candidates(token: str, lang: str | None = None) -> list[float]:
    """Türkçe/İngilizce biçimlerin olası sayısal yorumları (lang: cevabın dili, yoksa ikisi)."""
    sign = -1 if token[0] in "-−" else 1
    body = token.lstrip("-−")
    options = set()
    if "." in body and "," in body:
        if body.rfind(",") > body.rfind("."):  # 1.234,56
            options.add(body.replace(".", "").replace(",", "."))
        else:  # 1,234.56
            options.add(body.replace(",", ""))
    elif "," in body:
        grouped = re.fullmatch(r"\d{1,3}(,\d{3})+", body)
        if lang != "en" or not grouped:
            options.add(body.replace(",", "."))
        if grouped and lang != "tr":
            options.add(body.replace(",", ""))
    elif "." in body:
        grouped = re.fullmatch(r"\d{1,3}(\.\d{3})+", body)
        if lang != "tr" or not grouped:
            options.add(body)
        if grouped and lang != "en":
            options.add(body.replace(".", ""))
    else:
        options.add(body)
    values = []
    for option in options:
        try:
            values.append(sign * float(option))
        except ValueError:
            continue
    return values


def decimals(token: str, lang: str | None = None) -> int:
    body = token.lstrip("-−")
    separator = max(body.rfind(","), body.rfind("."))
    if separator < 0:
        return 0
    tail = body[separator + 1 :]
    if len(tail) != 3:
        return len(tail)
    if lang in THOUSANDS:  # 3 hane: ayırıcı o dilin binlik ayırıcısı değilse ondalıktır
        return 0 if body[separator] == THOUSANDS[lang] else 3
    return 0  # 1.234 -> binlik ayırıcı varsayımı


def date_years(text: str) -> set[float]:
    """Metindeki tarihlerin yılları (tarihler sayı sayılmadığı için ayrıca alınır)."""
    years = set()
    for pattern in DATE_PATTERNS:
        for match in pattern.finditer(text):
            years |= {float(g) for g in match.groups() if len(g) == 4}
    return years


def period_code(token: str) -> str | None:
    """ "2026.2" -> "2026_2"; dönem kodu biçiminde değilse None."""
    match = PERIOD_TOKEN.fullmatch(token)
    return f"{match.group(1)}_{match.group(2)}" if match else None


def key_numbers(key: str) -> list[float]:
    """Alan adındaki pencere sayıları: "chg_60d_pct" -> [60]; "20" -> [20]."""
    return [float(d) for d in re.findall(r"\d+", key)]


def numbers_in(text: str) -> list[str]:
    return [m.group(0) for m in NUMBER.finditer(strip_dates(text))]
