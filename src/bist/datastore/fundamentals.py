"""KAP mali tablolarından point-in-time temel metrikler.

Kaynak: data/raw/kap/statements.parquet (python -m bist.pipeline.kap_import) ve
kalem eşleme tablosu data/reference/kap_items.csv. Tanımlar ve gerekçeler:
docs/fundamentals.md.

İlkeler:
    - Bir dönemin metrikleri yalnız o dönemin raporundaki sütunlarla hesaplanır
      (cari ve önceki dönem aynı satın alma gücündedir, UMS 29).
    - Rapor, `available_from` gününden itibaren bilinir: yayın işlem günü 10:00'dan
      önceyse o gün, değilse sonraki işlem günü.
    - Aynı dönem için konsolide rapor önceliklidir; `available_from <= as_of` olan
      en yeni sürüm seçilir.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import pandas as pd

from bist import config
from bist.datastore.guard import check_as_of
from bist.datastore.macro import cpi_index
from bist.datastore.prices import trading_calendar

STATEMENTS_FILE = "statements.parquet"
ITEMS_FILE = "kap_items.csv"
IAS29_FILE = "ias29.csv"
MARKET_OPEN = pd.Timedelta(hours=10)  # BIST pay piyasası açılışı
FILE_KEYS = ["period", "notification_id"]
# quality_flags değerleri (docs/fundamentals.md)
FLAG_IAS29_UNCERTAIN = "ias29_uncertain"  # UMS 29 durumu belirsiz: TTM'ye dayananlar NaN
FLAG_Q4_APPROX = "q4_approx"  # 4. çeyrek = yıllık - 9 aylık (farklı satın alma gücü)
FLAG_HOLDING_EBITDA = "holding_ebitda_limited"  # Konsolide FAVÖK farklı sektörleri içerir


@lru_cache(maxsize=1)
def load_statements() -> pd.DataFrame:
    """Ayrıştırılmış KAP uzun tablosu (tüm hisseler, tüm sürümler)."""
    path = config.KAP_DIR / STATEMENTS_FILE
    if not path.exists():
        raise FileNotFoundError(
            f"KAP tablosu yok: {path}. Önce: python -m bist.pipeline.kap_import <klasör>"
        )
    return pd.read_parquet(path)


@lru_cache(maxsize=1)
def kap_items() -> pd.DataFrame:
    """Metrik -> (şablon, tablo, etiket, sıra) eşlemesi."""
    return pd.read_csv(config.REFERENCE_DIR / ITEMS_FILE, dtype={"note": str})


@lru_cache(maxsize=1)
def ias29_table() -> pd.DataFrame:
    """Hisse bazında UMS 29 uygulaması (veriyle doğrulanmış; docs/fundamentals.md)."""
    table = pd.read_csv(
        config.REFERENCE_DIR / IAS29_FILE, dtype=str, keep_default_na=False
    ).set_index("symbol")
    table["applies"] = table["applies"].map({"True": True, "False": False, "": None})
    return table


def ias29_applies(symbol: str, periods: pd.Index) -> pd.Series:
    """Dönem başına UMS 29 uygulanıyor mu: True, False veya None (belirsiz).

    Raises:
        KeyError: Hisse data/reference/ias29.csv içinde yoksa.
    """
    row = ias29_table().loc[symbol]
    values = [row["applies"] if period >= row["from_period"] else False for period in periods]
    return pd.Series(values, index=periods, dtype=object)


def available_from(published_at: pd.Timestamp, calendar: pd.DatetimeIndex) -> pd.Timestamp:
    """Raporun piyasada bilindiği ilk işlem günü.

    İşlem günü 10:00'dan önce yayımlanan rapor o gün, diğerleri (seans içi,
    akşam, hafta sonu, tatil) sonraki işlem günü kullanılabilir. Takvim
    bittikten sonraki tarihler için iş günü (pazartesi-cuma) varsayılır.
    """
    day = published_at.normalize()
    if published_at - day < MARKET_OPEN and _is_trading_day(day, calendar):
        return day
    later = calendar[calendar > day]
    if len(later):
        return later[0]
    return day + pd.offsets.BDay(1)


def _is_trading_day(day: pd.Timestamp, calendar: pd.DatetimeIndex) -> bool:
    if len(calendar) and day <= calendar[-1]:
        return day in calendar
    return day.weekday() < 5


def known_statements(as_of: pd.Timestamp) -> pd.DataFrame:
    """as_of gününün sonuna kadar yayımlanmış satırlar; sonrası hiç işlenmez (look-ahead).

    available_from her zaman yayın gününe eşit veya sonradır; bu ön süzme sonucu
    değiştirmez, yalnız gelecekteki raporların hesaba girmemesini garanti eder.
    """
    statements = load_statements()
    return statements[statements["published_at"] < as_of.normalize() + pd.Timedelta(days=1)]


def report_versions(
    symbol: str,
    calendar: pd.DatetimeIndex | None = None,
    statements: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Hissenin rapor dosyaları ve `available_from` tarihleri (seçim yapılmadan).

    statements verilmezse tüm satırlar (veri denetimi için); araçlar known_statements verir.
    """
    statements = load_statements() if statements is None else statements
    files = (
        statements.loc[statements["symbol"] == symbol]
        .drop_duplicates(FILE_KEYS)[
            [*FILE_KEYS, "published_at", "consolidated", "template", "period_end"]
        ]
        .reset_index(drop=True)
    )
    if files.empty:
        raise KeyError(f"{symbol} için KAP raporu yok")
    calendar = trading_calendar() if calendar is None else calendar
    files["available_from"] = [available_from(t, calendar) for t in files["published_at"]]
    return files


def select_reports(versions: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    """Dönem başına tek rapor: as_of'ta bilinenler içinde konsolide öncelikli, en yeni."""
    known = versions[versions["available_from"] <= as_of]
    ranked = known.sort_values(
        ["period", "consolidated", "published_at"], ascending=[True, False, False]
    )
    return ranked.drop_duplicates("period").sort_values("period_end").reset_index(drop=True)


def item_values(statements: pd.DataFrame) -> pd.DataFrame:
    """Uzun tablodan eşleme tablosundaki kalemleri seçer (metric kolonu eklenir)."""
    items = kap_items()
    merged = statements.merge(items, on=["template", "statement", "label", "occurrence"])
    total_part = merged["column_kind"] == "stock_total"
    keep = np.where(total_part, merged["part"] == "Toplam", merged["part"].isna())
    merged = merged[keep]
    return merged.assign(value=merged["value_tl"] * merged["sign"])


def _wide(values: pd.DataFrame) -> pd.DataFrame:
    """(dönem) x (metrik, sütun) tablosu.

    Birden fazla kalemden oluşan metrikler (ör. kiralama borçları) toplanır;
    kalemlerin hepsi boşsa sonuç NaN'dır (raporlanmamış, sıfır değil).
    """
    grouped = values.groupby(["period", "metric", "column"])["value"].sum(min_count=1)
    return grouped.unstack(["metric", "column"])


def _growth(current: pd.Series, previous: pd.Series) -> pd.Series:
    """current / previous - 1; önceki değer <= 0 ise NaN."""
    return (current / previous.where(previous > 0)) - 1


def fundamental_metrics(symbol: str, as_of: str | None = None) -> pd.DataFrame:
    """`as_of` tarihinde bilinen raporlardan dönem başına temel metrikler.

    Kolonlar: period, period_end, published_at, available_from, notification_id,
    consolidated, template, q4_approx, quality_flags (";" ile ayrılmış FLAG_* değerleri)
    ve şablona göre metrikler (tanımlar: docs/fundamentals.md).

    as_of'ta bilinen rapor yoksa boş tablo döner (sonraki raporlara bakılmaz).

    Raises:
        LookAheadError: as_of analiz tarihinden sonraysa.
    """
    as_of_ts = check_as_of(as_of or config.ANALYSIS_DATE)
    statements = known_statements(as_of_ts)
    if not (statements["symbol"] == symbol).any():
        return pd.DataFrame(columns=["period"])  # as_of'ta bilinen rapor yok
    reports = select_reports(report_versions(symbol, statements=statements), as_of_ts)
    if reports.empty:
        return reports
    template = reports["template"].iloc[0]
    chosen = statements.merge(reports[FILE_KEYS], on=FILE_KEYS)
    wide = _wide(item_values(chosen)).reindex(reports["period"])
    calc = _Calculator(symbol, reports.set_index("period"), wide, as_of_ts)
    metrics = {
        "banks": calc.banks,
        "insurance": calc.insurance,
    }.get(template, calc.industrial)()
    out = reports.set_index("period").join(metrics).reset_index()
    first = ["period", "period_end", "published_at", "available_from", "notification_id"]
    rest = ["consolidated", "template", "q4_approx", "quality_flags"]
    return out[first + rest + [c for c in out.columns if c not in first + rest]]


class _Calculator:
    """Seçilmiş raporların kalem değerlerinden metrikleri hesaplar."""

    def __init__(
        self, symbol: str, reports: pd.DataFrame, wide: pd.DataFrame, as_of: pd.Timestamp
    ) -> None:
        self.reports = reports
        self.wide = wide
        self.year = reports.index.str[:4].astype(int)
        self.quarter = reports.index.str[-1].astype(int)
        self.inflation_adjusted = ias29_applies(symbol, reports.index)
        self.cpi = cpi_index(as_of.strftime("%Y-%m-%d"))

    def col(self, metric: str, column: str) -> pd.Series:
        key = (metric, column)
        if key in self.wide.columns:
            return self.wide[key]
        return pd.Series(np.nan, index=self.wide.index)

    def _cpi_at(self, dates: pd.Series) -> pd.Series:
        months = dates.dt.to_period("M").dt.to_timestamp()
        return pd.Series(self.cpi.reindex(months).to_numpy(), index=dates.index)

    def _prior_annual(self) -> pd.Index:
        return pd.Index([f"{y - 1}_4" for y in self.year])

    def ttm(self, metric: str) -> pd.Series:
        """Son 12 ay: cari + önceki tam yıl x TÜFE oranı - aynı raporun onceki'si."""
        current = self.col(metric, "cari")
        prior_periods = self._prior_annual()
        prior_full = self.col(metric, "cari").reindex(prior_periods).to_numpy()
        ends = self.reports["period_end"]
        prior_ends = ends.reindex(prior_periods).set_axis(ends.index)
        cpi_factor = self._cpi_at(ends) / self._cpi_at(prior_ends)
        # UMS 29 uygulanıyorsa TÜFE oranı, uygulanmıyorsa 1, bilinmiyorsa NaN.
        applies = self.inflation_adjusted
        factor = pd.Series(
            np.where(applies.eq(True), cpi_factor, np.where(applies.eq(False), 1.0, np.nan)),
            index=current.index,
        )
        ttm = current + prior_full * factor - self.col(metric, "onceki")
        # UMS 29 durumu belirsizse karşılaştırma rakamlarına güvenilmez: tüm TTM'ler NaN.
        return ttm.where(self.quarter != 4, current).where(applies.notna())

    def _nine_months(self) -> pd.Index:
        return pd.Index([f"{y}_3" for y in self.year])

    def quarter_values(self, metric: str) -> tuple[pd.Series, pd.Series]:
        """(çeyrek, geçen yılın aynı çeyreği). 4. çeyrek = yıllık - 9 aylık (yaklaşık)."""
        ytd, prev = self.col(metric, "cari"), self.col(metric, "onceki")
        nine = self._nine_months()
        q4 = ytd - self.col(metric, "cari").reindex(nine).to_numpy()
        q4_prev = prev - self.col(metric, "onceki").reindex(nine).to_numpy()
        current = self.col(metric, "cari_3a").where(self.quarter.isin([2, 3]))
        previous = self.col(metric, "onceki_3a").where(self.quarter.isin([2, 3]))
        current = current.where(self.quarter != 1, ytd).where(self.quarter != 4, q4)
        previous = previous.where(self.quarter != 1, prev).where(self.quarter != 4, q4_prev)
        return current, previous

    def _flow_block(self, metric: str, name: str) -> dict[str, pd.Series]:
        quarter, previous_quarter = self.quarter_values(metric)
        ytd = self.col(metric, "cari")
        return {
            f"{name}_ytd": ytd,
            f"{name}_q": quarter,
            f"{name}_ttm": self.ttm(metric),
            f"{name}_growth_ytd": _growth(ytd, self.col(metric, "onceki")),
            f"{name}_growth_q": _growth(quarter, previous_quarter),
        }

    def _roe(self, income_ttm: pd.Series, equity_metric: str) -> pd.Series:
        average = (self.col(equity_metric, "cari") + self.col(equity_metric, "onceki")) / 2
        return income_ttm / average.where(average > 0)

    def _base(self) -> dict[str, pd.Series]:
        q4 = pd.Series(self.quarter == 4, index=self.wide.index)
        holding = self.reports["template"].eq("holding")
        flags = [
            ";".join(
                flag
                for flag, on in [
                    (FLAG_IAS29_UNCERTAIN, uncertain),
                    (FLAG_Q4_APPROX, is_q4),
                    (FLAG_HOLDING_EBITDA, is_holding),
                ]
                if on
            )
            for uncertain, is_q4, is_holding in zip(
                self.inflation_adjusted.isna(), q4, holding, strict=True
            )
        ]
        return {"q4_approx": q4, "quality_flags": pd.Series(flags, index=self.wide.index)}

    def industrial(self) -> pd.DataFrame:
        out = self._base()
        out |= self._flow_block("revenue", "revenue")
        out["operating_profit_ytd"] = self.col("operating_profit", "cari")
        out["dep_amort_ytd"] = self.col("dep_amort", "cari")
        out["ebitda_ytd"] = out["operating_profit_ytd"] + out["dep_amort_ytd"]
        out["ebitda_margin"] = out["ebitda_ytd"] / out["revenue_ytd"].where(out["revenue_ytd"] > 0)
        # Aynı raporun önceki yıl sütunu (UMS 29'da aynı satın alma gücü). Amortisman nakit
        # akış tablosundan gelir ve yalnız kümülatiftir: 2-3. çeyrekte yıl başından itibaren.
        revenue_prev = self.col("revenue", "onceki")
        ebitda_prev = self.col("operating_profit", "onceki") + self.col("dep_amort", "onceki")
        out["ebitda_margin_prev_year"] = ebitda_prev / revenue_prev.where(revenue_prev > 0)
        out["ebitda_ttm"] = self.ttm("operating_profit") + self.ttm("dep_amort")
        out |= self._flow_block("net_income_parent", "net_income")
        debt_parts = ["st_borrowings", "current_portion_lt_borrowings", "lt_borrowings"]
        for part in [*debt_parts, "cash", "equity_parent"]:
            out[part] = self.col(part, "cari")
        out["net_debt"] = (
            pd.concat([out[p] for p in debt_parts], axis=1).sum(axis=1, min_count=1) - out["cash"]
        )
        out["net_debt_to_ebitda"] = out["net_debt"] / out["ebitda_ttm"].where(out["ebitda_ttm"] > 0)
        # Kiralama alt kalemi doldurulmamışsa NaN (borçlanmalar içinde ama ayrıştırılmamış).
        out["lease_liabilities"] = self.col("lease_liabilities", "cari")
        out["net_debt_ex_leases"] = out["net_debt"] - out["lease_liabilities"]
        out["roe_ttm"] = self._roe(out["net_income_ttm"], "equity_parent")
        return pd.DataFrame(out)

    def banks(self) -> pd.DataFrame:
        out = self._base()
        out |= self._flow_block("net_interest_income", "nii")
        out |= self._flow_block("net_income", "net_income")
        for metric in ["equity", "loans", "deposits"]:
            out[metric] = self.col(metric, "cari")
        out["loan_to_deposit"] = out["loans"] / out["deposits"]
        out["roe_ttm"] = self._roe(out["net_income_ttm"], "equity")
        return pd.DataFrame(out)

    def insurance(self) -> pd.DataFrame:
        out = self._base()
        out |= self._flow_block("gross_written_premiums", "gwp")
        out |= self._flow_block("net_income_parent", "net_income")
        for metric in ["equity", "cash"]:
            out[metric] = self.col(metric, "cari")
        out["roe_ttm"] = self._roe(out["net_income_ttm"], "equity")
        return pd.DataFrame(out)


def unreported_periods(reports: pd.DataFrame, as_of: pd.Timestamp) -> list[dict]:
    """Dönem sonu as_of'a kadar geçmiş ama raporu henüz bilinmeyen çeyrekler.

    Yalnız takvime bakılır: bilinen son raporun dönem sonundan 3'er ay ilerlenir.
    Gelecekte yayımlanan raporlar okunmaz (reports: as_of'ta bilinen raporlar).
    """
    if reports.empty:
        return []
    last = reports.sort_values("period_end").iloc[-1]
    year, quarter = int(last["period"][:4]), int(last["period"][-1])
    end, missing = pd.Timestamp(last["period_end"]), []
    while True:
        end = (end + pd.offsets.MonthEnd(3)).normalize()
        year, quarter = (year + 1, 1) if quarter == 4 else (year, quarter + 1)
        if end > as_of:
            return missing
        missing.append({"period": f"{year}_{quarter}", "period_end": end})


def clear_cache() -> None:
    for cached in (load_statements, kap_items, ias29_table):
        cached.cache_clear()
