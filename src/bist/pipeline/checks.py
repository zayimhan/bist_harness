"""Faz 1 veri setlerinin kalite kontrolleri (fiyat raporu dışındakiler).

`python -m bist.pipeline.quality` bu kontrolleri fiyat kalite raporuyla birlikte
çalıştırır. Her kontrol bir tablo, bir kapı durumu (config.Gate) ve uyarı listesi
döndürür; diske yazmaz.

Kontroller:
    integrity       manifestteki SHA-256 özetleri diskteki dosyalarla aynı mı
    macro           makro serilerin son gözlemi, analiz tarihinde bilinen son gözlem, boşluklar
    fundamentals    hisse x dönem KAP rapor kapsamı, analiz tarihinde görünmeyen raporlar
    reference       data/reference tablolarının şema ve değer kontrolleri
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from bist import config
from bist.datastore import cpi_index, fundamentals, load_macro_series
from bist.datastore.kap_parser import TEMPLATES
from bist.pipeline.manifest import read_manifest, sha256_of

Gate = config.Gate
DAILY_GAP_DAYS = 10  # Günlük seride bundan uzun boşluk uyarıdır (bayram tatilleri ~9 gün).
STALE_DAILY_DAYS = 7  # Analiz tarihinde bilinen son günlük gözlem bundan eskiyse uyarı.
STALE_MONTHS = 2  # Aylık seride bilinen son ay bundan eskiyse uyarı.
MANIFEST_FOLDERS = {
    "prices": lambda: config.PRICE_DIR,
    "actions": lambda: config.ACTIONS_DIR,
    "macro": lambda: config.MACRO_DIR,
    "kap": lambda: config.KAP_DIR,
}


@dataclass
class CheckResult:
    """Bir kalite kontrolünün sonucu."""

    name: str
    status: Gate
    table: pd.DataFrame
    warnings: list[str] = field(default_factory=list)


def worst(statuses: list[Gate | str]) -> Gate:
    """En ağır kapı durumu (config.Gate tanım sırası hafiften ağıra)."""
    order = list(Gate)
    return max((Gate(s) for s in statuses), key=order.index, default=Gate.PASS)


# --- Bütünlük ---------------------------------------------------------------
def _manifest_path(folder: Path, key: str) -> Path:
    path = folder / key
    return path if path.suffix else folder / f"{key}.parquet"


def integrity() -> CheckResult:
    """Her manifest kaydı için dosya var mı ve SHA-256 aynı mı."""
    rows = []
    for dataset, folder_of in MANIFEST_FOLDERS.items():
        folder = folder_of()
        for key, record in read_manifest(folder).get("files", {}).items():
            path = _manifest_path(folder, key)
            if not path.exists():
                state = "missing"
            else:
                state = "ok" if sha256_of(path) == record["sha256"] else "mismatch"
            rows.append({"dataset": dataset, "key": key, "state": state})
    table = pd.DataFrame(rows, columns=["dataset", "key", "state"])
    bad = table[table["state"] != "ok"]
    warnings = [f"{r.dataset}/{r.key}: {r.state}" for r in bad.itertuples()]
    if table.empty:
        return CheckResult("integrity", Gate.HARD_BLOCK, table, ["manifest bulunamadı"])
    return CheckResult("integrity", Gate.HARD_BLOCK if len(bad) else Gate.PASS, table, warnings)


# --- Makro -------------------------------------------------------------------
def _gaps(index: pd.DatetimeIndex, publication: config.Publication) -> str:
    if publication is config.Publication.MONTHLY_CPI:
        expected = pd.date_range(index.min(), index.max(), freq="MS")
        missing = expected.difference(index)
        return ", ".join(f"{d:%Y-%m}" for d in missing)
    period = index[index >= pd.Timestamp(config.DATA_START)]
    steps = period.to_series().diff().dt.days
    long = steps[steps > DAILY_GAP_DAYS]
    return ", ".join(f"{d:%Y-%m-%d} ({n:.0f} gün)" for d, n in long.items())


def macro() -> CheckResult:
    """Seri başına: ham son gözlem, analiz tarihinde bilinen son gözlem, boşluklar."""
    analysis = pd.Timestamp(config.ANALYSIS_DATE)
    # TÜFE iki baz yılıyla zincirlenir (eski seri 2025 sonunda biter): güncellik zincire bakar.
    last_cpi = cpi_index().index.max()
    rows, warnings = [], []
    for name, series in config.MACRO_SERIES.items():
        raw = pd.read_parquet(config.MACRO_DIR / f"{name}.parquet")
        raw.index = pd.to_datetime(raw.index)
        known = load_macro_series(name)
        last_known = known.index.max()
        monthly = series.publication is config.Publication.MONTHLY_CPI
        if monthly:
            stale = (analysis.to_period("M") - last_cpi.to_period("M")).n > STALE_MONTHS
        else:
            stale = (analysis - last_known).days > STALE_DAILY_DAYS
        gaps = _gaps(known.index, series.publication)
        rows.append(
            {
                "series": name,
                "first": f"{raw.index.min():%Y-%m-%d}",
                "last_raw": f"{raw.index.max():%Y-%m-%d}",
                "last_known_at_analysis": f"{last_known:%Y-%m-%d}",
                "known_available_from": f"{known['available_from'].max():%Y-%m-%d}",
                "rows_known": len(known),
                "gaps": gaps,
                "stale": stale,
            }
        )
        if gaps:
            warnings.append(f"makro {name}: boşluk {gaps}")
        if stale:
            warnings.append(f"makro {name}: bilinen son gözlem eski ({last_known:%Y-%m-%d})")
    status = Gate.PASS_WITH_WARNINGS if warnings else Gate.PASS
    return CheckResult("macro", status, pd.DataFrame(rows), warnings)


# --- Temel veri (KAP) ----------------------------------------------------------
def fundamentals_coverage() -> CheckResult:
    """Hisse x dönem rapor kapsamı ve analiz tarihindeki görünürlük."""
    statements = fundamentals.load_statements()
    periods = sorted(statements["period"].unique())
    mismatches = statements.groupby("notification_id")["title_mismatch"].sum()
    rows, warnings, missing = [], [], []
    for symbol in config.UNIVERSE:
        versions = fundamentals.report_versions(symbol)
        metrics = fundamentals.fundamental_metrics(symbol).set_index("period")
        for period in periods:
            files = versions[versions["period"] == period]
            if files.empty:
                missing.append(f"{symbol} {period}")
                rows.append({"symbol": symbol, "period": period, "files": 0})
                continue
            visible = period in metrics.index
            used = metrics.loc[period] if visible else files.sort_values("published_at").iloc[-1]
            nature = "+".join(sorted({"konsolide" if c else "solo" for c in files["consolidated"]}))
            rows.append(
                {
                    "symbol": symbol,
                    "period": period,
                    "files": len(files),
                    "natures": nature,
                    "notification_id": used["notification_id"],
                    "consolidated_used": bool(used["consolidated"]),
                    "available_from": f"{used['available_from']:%Y-%m-%d}",
                    "visible_at_analysis": visible,
                    "quality_flags": metrics.loc[period, "quality_flags"] if visible else "",
                    "title_mismatches": int(mismatches.get(used["notification_id"], 0)),
                }
            )
            if not visible:
                warnings.append(
                    f"KAP {symbol} {period}: analiz tarihinde görünmüyor "
                    f"(available_from {used['available_from']:%Y-%m-%d})"
                )
    table = pd.DataFrame(rows)
    uncertain = table.loc[
        table["quality_flags"].fillna("").str.contains(fundamentals.FLAG_IAS29_UNCERTAIN),
        "symbol",
    ].unique()
    warnings += [f"KAP {s}: UMS 29 durumu belirsiz (TTM metrikleri NaN)" for s in uncertain]
    visible = table.groupby("symbol")["visible_at_analysis"].agg(lambda s: s.eq(True).any())
    no_visible = visible[~visible].index.tolist()
    if missing:
        warnings += [f"KAP rapor eksik: {m}" for m in missing]
    if no_visible:
        status = Gate.ANALYSIS_UNSAFE
        warnings += [f"KAP {s}: analiz tarihinde görünen rapor yok" for s in no_visible]
    elif missing:
        status = Gate.INVESTIGATE
    else:
        status = Gate.PASS_WITH_WARNINGS if warnings else Gate.PASS
    return CheckResult("fundamentals", status, table, warnings)


# --- Referans tabloları -------------------------------------------------------
def _date_ok(values: pd.Series) -> bool:
    return pd.to_datetime(values, format="%Y-%m-%d", errors="coerce").notna().all()


def _check(rows: list[dict], table: str, name: str, ok: bool, detail: str = "") -> None:
    rows.append({"table": table, "check": name, "ok": bool(ok), "detail": "" if ok else detail})


def reference_tables() -> CheckResult:
    """data/reference tablolarının şema ve değer kontrolleri."""
    ref = config.REFERENCE_DIR
    rows: list[dict] = []
    warnings: list[str] = []
    known = set(config.all_stocks())

    actions = pd.read_csv(ref / "corporate_actions.csv")
    columns = ["symbol", "apply_before", "ratio", "event", "official_date", "note", "source"]
    _check(rows, "corporate_actions", "kolonlar", list(actions.columns) == columns)
    _check(rows, "corporate_actions", "hisse bilinen", actions["symbol"].isin(known).all())
    _check(rows, "corporate_actions", "tarih biçimi", _date_ok(actions["apply_before"]))
    _check(rows, "corporate_actions", "oran > 0", (actions["ratio"] > 0).all())
    _check(rows, "corporate_actions", "kaynak dolu", actions["source"].notna().all())

    rates = pd.read_csv(ref / "policy_rate_decisions.csv")
    _check(
        rows,
        "policy_rate_decisions",
        "kolonlar",
        list(rates.columns) == ["decision_date", "announced_at", "rate", "change_bp", "source_url"],
    )
    _check(rows, "policy_rate_decisions", "tarih biçimi", _date_ok(rates["decision_date"]))
    dates = pd.to_datetime(rates["decision_date"])
    _check(
        rows,
        "policy_rate_decisions",
        "tarih sıralı ve tekil",
        dates.is_monotonic_increasing and dates.is_unique,
    )
    _check(rows, "policy_rate_decisions", "oran 0-100", rates["rate"].between(0, 100).all())
    steps = (rates["rate"].diff() * 100).round().iloc[1:]
    _check(
        rows,
        "policy_rate_decisions",
        "change_bp oran farkıyla tutarlı",
        bool((steps == rates["change_bp"].iloc[1:]).all()),
    )
    _check(rows, "policy_rate_decisions", "kaynak dolu", rates["source_url"].notna().all())
    _check(
        rows,
        "policy_rate_decisions",
        "dönem başını kapsıyor",
        dates.min() <= pd.Timestamp(config.DATA_START),
    )

    items = pd.read_csv(ref / fundamentals.ITEMS_FILE)
    keys = ["template", "statement", "label", "occurrence"]
    _check(
        rows,
        "kap_items",
        "kolonlar",
        list(items.columns) == ["metric", *keys[:3], "occurrence", "column_kind", "sign", "note"],
    )
    _check(rows, "kap_items", "şablon geçerli", items["template"].isin(TEMPLATES).all())
    _check(
        rows,
        "kap_items",
        "tablo geçerli",
        items["statement"].isin(["balance", "off_balance", "income", "oci", "cash_flow"]).all(),
    )
    _check(
        rows,
        "kap_items",
        "column_kind geçerli",
        items["column_kind"].isin(["flow", "stock", "stock_total"]).all(),
    )
    _check(rows, "kap_items", "sign ±1", items["sign"].isin([1, -1]).all())
    _check(rows, "kap_items", "occurrence >= 1", (items["occurrence"] >= 1).all())
    duplicated = items.duplicated(keys)
    _check(
        rows,
        "kap_items",
        "kalem tekil",
        not duplicated.any(),
        ", ".join(items.loc[duplicated, "label"]),
    )

    ias29 = pd.read_csv(ref / fundamentals.IAS29_FILE, dtype=str, keep_default_na=False)
    _check(
        rows,
        "ias29",
        "kolonlar",
        list(ias29.columns) == ["symbol", "from_period", "applies", "evidence"],
    )
    _check(rows, "ias29", "evren tam", set(ias29["symbol"]) == set(config.UNIVERSE))
    _check(
        rows, "ias29", "applies True/False/boş", ias29["applies"].isin(["True", "False", ""]).all()
    )
    _check(
        rows,
        "ias29",
        "dönem biçimi",
        ias29["from_period"].map(lambda p: bool(re.fullmatch(r"\d{4}_[1-4]", p))).all(),
    )
    _check(rows, "ias29", "kanıt dolu", (ias29["evidence"].str.len() > 0).all())
    warnings += [
        f"ias29 {s}: applies boş (belirsiz)" for s in ias29.loc[ias29["applies"] == "", "symbol"]
    ]

    table = pd.DataFrame(rows)
    failed = table[~table["ok"]]
    warnings = [
        f"{r.table}: {r.check} başarısız {r.detail}".strip() for r in failed.itertuples()
    ] + warnings
    status = Gate.PASS_WITH_WARNINGS if warnings else Gate.PASS
    return CheckResult("reference", Gate.HARD_BLOCK if len(failed) else status, table, warnings)


ALL_CHECKS = (integrity, macro, fundamentals_coverage, reference_tables)
