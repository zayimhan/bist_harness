"""Model görünümü: araç zarfının modele verilen kısaltılmış hali (docs/tools.md).

Tam zarf karar günlüğünde kalır; model yalnız soruyu cevaplamak için gereken alanları görür.
Ortak kurallar (her araç):
    - sources, params, version atılır;
    - null ve boş alanlar (özyinelemeli) atılır; incomplete yalnız count > 0 ise kalır;
    - uyarılar code + kısa message_tr (ilk cümle, en fazla WARNING_CHARS) olarak kalır;
    - tool, gate, as_of, data_window, n_observations kalır;
    - hata zarfları (result = null) olduğu gibi kalır: model hata kodunu ve geçerli
      değer listesini görmelidir.
Araca özgü kurallar ToolSpec.model_view ile verilir (zarfın result alanını kısaltır).
Token tahmini: karakter / CHARS_PER_TOKEN (JSON + Türkçe için sabit oran).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import Any

from bist.tools.core.envelope import to_json
from bist.tools.core.messages import localize

WARNING_CHARS = 160
CHARS_PER_TOKEN = 3.5
MODEL_VIEW_BUDGET = 1200  # araç başına model görünümü (tahmini token)
DROP_KEYS = ("sources", "params", "version")


def estimate_tokens(value: dict | list | str) -> int:
    """Tahmini token: deterministik JSON metninin karakter sayısı / CHARS_PER_TOKEN."""
    text = value if isinstance(value, str) else to_json(value)
    return round(len(text) / CHARS_PER_TOKEN)


def prune(value: Any) -> Any:
    """None, boş liste/sözlük ve boş metinleri özyinelemeli olarak atar."""
    if isinstance(value, dict):
        out = {k: prune(v) for k, v in value.items()}
        return {k: v for k, v in out.items() if v not in (None, [], {}, "")}
    if isinstance(value, list):
        return [prune(v) for v in value if v not in (None, [], {}, "")]
    return value


# Cümle sonu: nokta veya noktalı virgül + boşluk; "ör.", "vb." ve sayıdan sonraki nokta
# ("4. çeyrek") cümle sonu değildir.
SENTENCE_END = re.compile(r"(?<!\bör)(?<!\bvb)(?<!\d)[.;]\s")


def first_sentence(text: str) -> str:
    """İlk cümle (bitişi "." ile)."""
    text = text.strip()
    match = SENTENCE_END.search(text)
    return text[: match.start()] + "." if match else text


def short(text: str, limit: int = WARNING_CHARS) -> str:
    """İlk cümle; yine uzunsa `limit` karakterde kesilir."""
    text = first_sentence(text)
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def pick(source: dict | None, keys: Iterable[str]) -> dict:
    """Sözlükten yalnız verilen anahtarlar (yoksa atlanır)."""
    if not source:
        return {}
    return {k: source[k] for k in keys if k in source}


def _warnings(envelope: dict, lang: str, shorten: bool = True) -> list[dict]:
    """Uyarılar yalnız sorunun dilinde (tam zarf iki dili taşır)."""
    key = "message_en" if lang == "en" else "message_tr"
    return [
        {"code": w["code"], key: short(w[key]) if shorten else w[key]}
        for w in envelope.get("warnings", [])
    ]


def model_view(
    envelope: dict, result_view: Callable[[dict, dict], dict] | None = None, lang: str = "tr"
) -> dict:
    """Ortak kurallar + araca özgü result kısaltması. result_view(result, params) -> result."""
    if envelope.get("result") is None:  # hata zarfı: mesaj kısaltılmaz (düzeltme ipucu)
        view = {k: v for k, v in envelope.items() if k not in DROP_KEYS}
        if "warnings" in envelope:
            view["warnings"] = _warnings(envelope, lang, shorten=False)
        return view
    params = envelope.get("params") or {}
    result = result_view(envelope["result"], params) if result_view else envelope["result"]
    view = {k: v for k, v in envelope.items() if k not in DROP_KEYS}
    view["result"] = localize(result, lang)
    view["warnings"] = _warnings(envelope, lang)
    if not (view.get("incomplete") or {}).get("count"):
        view.pop("incomplete", None)
    return prune(view)
