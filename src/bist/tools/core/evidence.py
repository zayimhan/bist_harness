"""Kanıt paketi: bir analizin araç zarflarından tam ve taahhüt edilmiş kanıt seti (saf fonksiyon).

PDF §22: build_evidence_bundle(analysis id) -> "full and committed evidence sets". Oturum deposu
Faz 4 harness'iyle gelir; o zaman yalnız analysis_id alan ince bir MCP aracı bu fonksiyonu
çağırır (model_visible=False: MCP listesinde, modelin Ollama listesinde değil). Şimdilik kayıt
defterinde değildir. Tanımlar: docs/evidence.md.

    full       Kullanılan her araç: ad, sürüm, as_of, parametreler, veri penceresi, kaynaklar
               (manifest SHA-256), uyarılar ve gate.
    committed  Model cevabındaki her sayı ve geldiği zarf alanları (JSON yolu; sonuç, uyarı
               metni veya veri penceresi). Doğrulayıcının girdisidir: eşleşmeyen sayı
               (unsupported) desteksiz sayıdır. Eval sadakat ölçüsüyle aynı kural.
"""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

from bist import config
from bist.tools.core.numbers import (
    PERIOD_CODE,
    candidates,
    date_years,
    decimals,
    key_numbers,
    numbers_in,
    period_code,
)

# Veri döneminin yılları her zaman izinlidir (soru ve as_of'taki yıllar; 2024, 2025, 2026).
PERIOD_YEARS = {
    float(y)
    for y in range(
        pd.Timestamp(config.DATA_START).year, pd.Timestamp(config.ANALYSIS_DATE).year + 1
    )
}

FULL_KEYS = ("tool", "version", "as_of", "params", "data_window", "sources", "warnings", "gate")


def _leaves(node: Any, path: str = "") -> list[tuple[str, float]]:
    """Sayısal yapraklar: (JSON yolu, değer). Bool sayılmaz, metindeki sayılar da alınır."""
    if isinstance(node, dict):
        leaves = []
        for k, v in node.items():
            child = f"{path}.{k}" if path else k
            # Alan adındaki pencere sayısı (chg_60d_pct -> 60, ufuk anahtarı "20") izinlidir.
            leaves += [(f"{child}#key", n) for n in key_numbers(str(k))]
            leaves += _leaves(v, child)
        return leaves
    if isinstance(node, list):
        return [leaf for i, v in enumerate(node) for leaf in _leaves(v, f"{path}[{i}]")]
    if isinstance(node, bool):
        return []
    if isinstance(node, int | float):
        return [(path, float(node))]
    if isinstance(node, str):
        return [(path, value) for token in numbers_in(node) for value in candidates(token)]
    return []


def _matches(
    token: str, leaves: list[tuple[int, str, str, float]], lang: str | None = None
) -> list[dict]:
    """Yuvarlama toleransıyla (son basamağın yarısı) eşleşen zarf alanları; işaret yok sayılır."""
    tolerance = 0.5 * 10 ** (-decimals(token, lang)) + 1e-9
    values = candidates(token, lang)
    return [
        {"envelope": i, "tool": tool, "path": path, "value": value}
        for i, tool, path, value in leaves
        if any(abs(abs(v) - abs(value)) <= tolerance for v in values)
    ]


def allowed_values(allowed_text: str, lang: str | None = None) -> set[float]:
    """Kanıt gerektirmeyen sayılar: soru ve istemdeki sayılar, tarihlerin yılları, dönem yılları."""
    numbers = {abs(v) for t in numbers_in(allowed_text) for v in candidates(t, lang)}
    return numbers | date_years(allowed_text) | PERIOD_YEARS


def build_evidence_bundle(
    envelopes: list[dict], answer: str, allowed_text: str = "", lang: str | None = None
) -> dict:
    """Tam ve taahhüt edilmiş kanıt seti.

    envelopes: modele gösterilen zarflar (oturum sırasıyla). allowed_text: soru ve istem; burada
    geçen sayılar (tarih aralığı, ufuk) kanıt gerektirmez. lang: cevabın dili ("tr"/"en");
    ondalık ve binlik ayırıcı buna göre okunur (None: iki yorum da aday, eski ölçümler).
    """
    full = [{k: env.get(k) for k in FULL_KEYS if k in env} for env in envelopes]
    leaves = [
        (i, env.get("tool"), path, value)
        for i, env in enumerate(envelopes)
        for path, value in _leaves(env)  # tüm zarf: sonuç, uyarı metinleri, pencere
    ]
    given = allowed_values(allowed_text, lang)
    periods = {f"{y}_{q}" for env in envelopes for y, q in PERIOD_CODE.findall(json.dumps(env))}
    committed, unsupported = [], []
    for token in numbers_in(answer):
        values = candidates(token, lang)
        if not values:
            continue  # ayrıştırılamayan belirteç (ör. "1,3,5" listesi) sayı sayılmaz
        code = period_code(token)
        if code is None and any(abs(v) in given for v in values):
            continue
        if code is not None:  # "2026.2": yalnız zarfta 2026_2 dönemi varsa desteklenir
            found = [{"envelope": None, "tool": None, "path": "period", "value": code}]
            found = found if code in periods else []
        else:
            found = _matches(token, leaves, lang)
        committed.append({"token": token, "sources": found})
        if not found:
            unsupported.append(token)
    gates = [env.get("gate") for env in envelopes if env.get("gate")]
    return {
        "full": full,
        "committed": committed,
        "summary": {
            "tools": [env.get("tool") for env in envelopes],
            "numbers": len(committed),
            "supported": len(committed) - len(unsupported),
            "unsupported": unsupported,
            "worst_gate": str(config.Gate.worst(gates)),
            "warnings": sorted({w["code"] for env in envelopes for w in env.get("warnings", [])}),
        },
    }
