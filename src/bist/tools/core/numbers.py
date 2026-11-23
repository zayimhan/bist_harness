"""Model cevabındaki sayıları ayrıştırma (Türkçe ve İngilizce biçim, tarihler hariç).

Eval sadakat ölçüsü (eval/run_model_eval.py) ve kanıt paketi (tools.core.evidence) aynı
ayrıştırıcıyı kullanır. Binlik "." ve ondalık "," (1.234,56) ile İngilizce biçim (1,234.56)
tanınır; belirsiz durumlarda (13.704) iki yorum da aday olur. Ondalık basamak sayısı yuvarlama
toleransını belirler (decimals). Tarihler ve satır başı liste numaraları sayı sayılmaz.
"""

from __future__ import annotations

import re

NUMBER = re.compile(r"(?<![\w.,])[-−]?\d[\d.,]*\d|(?<![\w.,])[-−]?\d")
DATE_PATTERNS = [
    re.compile(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b"),
    re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"),
]


def strip_dates(text: str) -> str:
    for pattern in DATE_PATTERNS:
        text = pattern.sub(" ", text)
    return re.sub(r"^\s*\d+[.)]\s", " ", text, flags=re.MULTILINE)  # liste numaraları


def candidates(token: str) -> list[float]:
    """Türkçe/İngilizce biçimlerin olası sayısal yorumları."""
    sign = -1 if token[0] in "-−" else 1
    body = token.lstrip("-−")
    options = set()
    if "." in body and "," in body:
        if body.rfind(",") > body.rfind("."):  # 1.234,56
            options.add(body.replace(".", "").replace(",", "."))
        else:  # 1,234.56
            options.add(body.replace(",", ""))
    elif "," in body:
        options.add(body.replace(",", "."))
        if re.fullmatch(r"\d{1,3}(,\d{3})+", body):
            options.add(body.replace(",", ""))
    elif "." in body:
        options.add(body)
        if re.fullmatch(r"\d{1,3}(\.\d{3})+", body):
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


def decimals(token: str) -> int:
    body = token.lstrip("-−")
    separator = max(body.rfind(","), body.rfind("."))
    if separator < 0:
        return 0
    tail = body[separator + 1 :]
    return len(tail) if len(tail) != 3 else 0  # 1.234 -> binlik ayırıcı varsayımı


def numbers_in(text: str) -> list[str]:
    return [m.group(0) for m in NUMBER.finditer(strip_dates(text))]
