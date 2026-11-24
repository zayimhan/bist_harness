"""Grup tabanlı araçların ortak evren seçimi: group | tickers | ticker ve benchmark kuralı.

Sektör benchmark'ı (göreli/anormal getiri için): grubun sektör endeksi
(config.benchmark_of), yoksa XU100; özel listede üyelerin hepsi aynı gruptaysa o grubun
kuralı, değilse XU100. Piyasa her zaman XU100'dür (docs/relative.md).
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from bist import config
from bist.tools.core.envelope import ParamError, ToolError
from bist.tools.core.window import check_symbol, normalize_symbol

NO_PEER_GROUP = "NO_PEER_GROUP"
MARKET = "XU100"  # Piyasa: sektör gücü her zaman buna göre ölçülür


class UniverseFields(BaseModel):
    """group, tickers, ticker alanları (tam olarak biri; kontrol alt sınıfın validator'ında)."""

    group: str | None = Field(
        default=None,
        description="Peer grubu adı (geçersiz adda hata mesajı geçerli grupları listeler).",
    )
    tickers: list[str] | None = Field(
        default=None, min_length=2, max_length=8, description="Özel karşılaştırma listesi (2-8)."
    )
    ticker: str | None = Field(default=None, description="Bu hissenin grubu kullanılır.")

    @field_validator("group")
    @classmethod
    def _group(cls, value: str | None) -> str | None:
        if value is None:
            return None
        name = value.strip().upper()
        if name not in config.PEER_GROUPS:
            groups = ", ".join(config.PEER_GROUPS)
            raise ParamError(
                f"bilinmeyen grup; geçerli: {groups}", f"unknown group; valid: {groups}"
            )
        return name

    @field_validator("tickers")
    @classmethod
    def _tickers(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        names = list(dict.fromkeys(normalize_symbol(v) for v in value))
        if len(names) < 2:
            raise ParamError(
                "en az 2 farklı sembol gerekir", "at least 2 different symbols are required"
            )
        return names

    @field_validator("ticker")
    @classmethod
    def _ticker(cls, value: str | None) -> str | None:
        return normalize_symbol(value) if value else value

    def check_exactly_one(self) -> None:
        values = {n: getattr(self, n) for n in ("group", "tickers", "ticker")}
        if sum(v is not None for v in values.values()) != 1:
            raise ParamError(exclusive_fix_hint(values), exclusive_fix_hint(values, "en"))


# Birden çok seçim verildiğinde tercih sırası ve ne zaman kullanılacağı (düzeltme ipucu için).
EXCLUSIVE_USE = {
    "group": "Grup sorusu ise",
    "tickers": "Özel hisse listesi ise",
    "ticker": "Tek hissenin kendi grubu ise",
}
EXCLUSIVE_USE_EN = {
    "group": "For a group question",
    "tickers": "For a custom stock list",
    "ticker": "For a single stock's own group",
}


def exclusive_fix_hint(values: dict[str, object], lang: str = "tr") -> str:
    """Karşılıklı dışlayan seçim hatasında modelin uygulayabileceği somut düzeltme.

    values: seçim alanı -> verilen değer (None = verilmedi); sıra tercih sırasıdır.
    """
    names = list(values)
    en = lang == "en"
    uses = EXCLUSIVE_USE_EN if en else EXCLUSIVE_USE
    if en:
        head = f"Give only one of {', '.join(names[:-1])} and {names[-1]}."
    else:
        head = f"{', '.join(names[:-1])} ve {names[-1]}'dan yalnız birini ver."
    given = {n: v for n, v in values.items() if v is not None}
    if not given:
        options = "; ".join(f"{uses.get(n, n)} {n}" for n in names)
        groups = ", ".join(config.PEER_GROUPS)
        if en:
            return f"{head} {options}: use it (groups: {groups})."
        return f"{head} {options} kullan (gruplar: {groups})."
    hints = []
    for name, value in given.items():
        others = (" and " if en else " ve ").join(n for n in given if n != name)
        use = uses.get(name, name)
        use = use[0].lower() + use[1:] if hints else use
        if en:
            hints.append(f"{use} use only {name}={value!r}, remove {others}")
        else:
            hints.append(f"{use} yalnız {name}={value!r} kullan, {others} çıkar")
    return f"{head} " + "; ".join(hints) + "."


def resolve_members(params: UniverseFields) -> tuple[str, str | None, list[str]]:
    """(mod, grup adı, üyeler). Grup üyeleri sepet hisselerini de içerir.

    Raises:
        ToolError: NO_PEER_GROUP (ticker'ın grubu yok), UNKNOWN_SYMBOL, WRONG_SYMBOL_TYPE.
    """
    if params.group:
        return "group", params.group, list(config.PEER_GROUPS[params.group])
    if params.ticker:
        check_symbol(params.ticker, "stock")
        group = config.peer_group_of(params.ticker)
        if group is None:
            raise ToolError(
                NO_PEER_GROUP,
                f"{params.ticker} için peer grubu yok; sektör-göreli analiz yapılmaz. "
                f"Benchmark'a ({config.DEFAULT_BENCHMARK}) göre göreli getiri için "
                "get_stock_history ve get_index_history aynı pencereyle kullanılabilir.",
                f"{params.ticker} has no peer group; no sector-relative analysis. For a return "
                f"relative to the benchmark ({config.DEFAULT_BENCHMARK}) use get_stock_history "
                "and get_index_history with the same window.",
            )
        return "ticker", group, list(config.PEER_GROUPS[group])
    for symbol in params.tickers:
        check_symbol(symbol, "stock")
    return "tickers", None, list(params.tickers)


def sector_benchmark(mode: str, group: str | None, members: list[str]) -> tuple[str, str]:
    """(sektör benchmark'ı, kural açıklaması). Göreli/anormal getiri için.

    Hisse–endeks getiri esası uyarısı core.basis.return_basis_warning'dedir.
    """
    if mode != "tickers":
        symbol = config.GROUP_BENCHMARKS.get(group, config.DEFAULT_BENCHMARK)
        if group in config.GROUP_BENCHMARKS:
            return symbol, f"{group} grubunun sektör endeksi {symbol}."
        return symbol, f"{group} grubunun sektör endeksi yok; {symbol} kullanıldı."
    groups = {config.peer_group_of(m) for m in members}
    if len(groups) == 1 and None not in groups:
        group = groups.pop()
        symbol = config.benchmark_of(members[0])
        source = (
            "sektör endeksi" if group in config.GROUP_BENCHMARKS else "grubun sektör endeksi yok"
        )
        return (
            symbol,
            f"Özel liste: üyelerin hepsi {group} grubunda; o grubun benchmark'ı {symbol} "
            f"({source}).",
        )
    return (
        config.DEFAULT_BENCHMARK,
        f"Özel liste: üyeler aynı grupta değil; {config.DEFAULT_BENCHMARK} kullanıldı.",
    )


def study_universe() -> dict:
    """Çalışma evreni (research/ ve harness için; config'e doğrudan erişmeden).

    analysis_date, universe (30 hisse, sabit sıra), peer_groups (sepet dahil), peer_only,
    data_start.
    """
    return {
        "analysis_date": config.ANALYSIS_DATE,
        "data_start": config.DATA_START,
        "universe": list(config.UNIVERSE),
        "peer_groups": {name: list(members) for name, members in config.PEER_GROUPS.items()},
        "peer_only": list(config.PEER_ONLY),
    }
