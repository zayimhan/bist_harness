"""02 Sektör geride kalan / catch-up raporu (PDF §36 "Sector laggard/catch-up research report")."""

from __future__ import annotations

from common import Doc, Run, get, num, p, yesno
from holm_table import adjust, family_note

from bist.tools.core.labels import labels_for

SLUG = "02_sector"
TITLE = "Sektör geride kalan / catch-up raporu"
CASE = "PERAKENDE (Soru 1)"
PERIOD = {"start": "2024-01-01", "end": "2026-09-10"}
HORIZONS = [5, 10, 20]
HOLD = 10


def _backtest(run: Run, group: str):
    return run.call(
        "run_backtest",
        {"strategy": "sector_catch_up", **PERIOD, "group": group, "horizons": HORIZONS},
    )


def build(u: dict) -> tuple[Run, Doc, dict]:
    run, doc = Run(SLUG), Doc()
    rank = run.call("rank_sector_relative_strength", {"group": "PERAKENDE", "window": 20})
    case_bt = _backtest(run, "PERAKENDE")
    label = labels_for("sector_catch_up", [rank.envelope, case_bt.envelope])

    ranks, groups = {"PERAKENDE": rank}, []
    for group in u["peer_groups"]:
        r = ranks.get(group) or run.call(
            "rank_sector_relative_strength", {"group": group, "window": 20}
        )
        ranks[group] = r
        bt = case_bt if group == "PERAKENDE" else _backtest(run, group)
        cell = get(bt.envelope, f"result.signal_study.horizons.{HOLD}", {})
        money = get(bt.envelope, "result.portfolio.excess_vs.money_market.cumulative_pp")
        groups.append(
            {
                "ticker": group,  # aile birimi: grup (sinyaller grup içinde birleşir)
                "eid": bt.eid,
                "n": cell.get("n"),
                "hit": cell.get("hit_rate_pct"),
                "base": cell.get("base_hit_rate_pct"),
                "p_value": cell.get("p_value"),
                "money_pp": money,
                "walk": get(bt.envelope, "result.walk_forward.summary", {}),
                "codes": sorted({w["code"] for w in bt.envelope["warnings"]}),
            }
        )
    groups = adjust(run, f"sector_catch_up h={HOLD} (gruplar)", groups, ["p_value"])
    n_sig = sum(bool(g["p_value_significant"]) for g in groups)

    group_of = {m: g for g, members in u["peer_groups"].items() for m in members}
    tickers = []
    for ticker in u["universe"]:
        group = group_of.get(ticker)
        member = None
        if group:
            members = get(ranks[group].envelope, "result.members", [])
            member = next((m for m in members if m["ticker"] == ticker), None)
        tickers.append((ticker, group, ranks[group].eid if group else None, member))

    doc.h(2, "Özet")
    doc.text(
        f"Vaka: {CASE}. Etiket kuraldan gelir (`tools.core.labels`, docs/labels.md); yatırım "
        "tavsiyesi değildir. Aday etiketi için karar p'si (ufuk ailesinde Holm) < 0,05 gerekir."
    )
    doc.data(
        f"Vaka etiketi: **{label['primary']}** (izin verilen: {', '.join(label['labels'])}; "
        f"yasak: {', '.join(label['forbidden'])}). Gerekçe: {'; '.join(label['reasons'])}."
    )
    doc.data(
        f"Evren: {len(groups)} peer grubunda sector_catch_up h={HOLD} isabeti tabana karşı; "
        f"gruplar arası Holm'a göre anlamlı grup sayısı: {n_sig}."
    )

    doc.h(2, "Yöntem")
    doc.text(
        "Geride kalma lag_20 = hisse getirisi − grubun diğer üyelerinin medyan getirisi "
        "(20 işlem günü; docs/relative.md). Strateji `sector_catch_up`: lag_20 ≤ −5 puan bölgesine "
        "giriş günü sinyal; giriş t+1 açılış, çıkış t+h kapanış; isabet = peer medyanına göre "
        "göreli getiri > 0; taban = tüm günler (docs/backtest.md). Maliyet %0,2 + slippage "
        "0,0005 yön başına; portföy para piyasası (politika faizi) ve XU100 ile karşılaştırılır."
    )

    doc.h(2, f"Vaka: {CASE}")
    r = rank.envelope
    doc.data(
        f"{rank.eid}: en çok geride kalan {get(r, 'result.laggard.ticker')} (lag_20 "
        f"{num(get(r, 'result.laggard.lag_pp'))} puan, kendi geçmişinde yüzdelik "
        f"{num(get(r, 'result.laggard.lag_percentile_pct'))}); lider "
        f"{get(r, 'result.leader.ticker')} ({num(get(r, 'result.leader.lag_pp'))} puan); "
        f"sektör güçlü: {yesno(get(r, 'result.sector_strong'))}."
    )
    e = case_bt.envelope
    rows = []
    for h in HORIZONS:
        c = get(e, f"result.signal_study.horizons.{h}", {})
        rows.append(
            [
                str(h), num(c.get("n")), num(c.get("hit_rate_pct")),
                num(c.get("base_hit_rate_pct")),
                p(c.get("p_value")), p(c.get("p_holm")), yesno(c.get("significant")),
                num(c.get("closing_rate_pct")), num(c.get("false_positive_rate_pct")),
            ]
        )  # fmt: skip
    doc.data(f"{case_bt.eid}: {num(get(e, 'result.signal_study.n_signals'))} sinyal.")
    doc.table(
        ["Ufuk", "n", "İsabet %", "Taban %", "p (ham)", "Holm p (ufuklar)", "Anlamlı",
         "Kapanma %", "Yanlış pozitif %"],
        rows,
    )  # fmt: skip
    walk = get(e, "result.walk_forward.summary", {})
    doc.data(
        f"Walk-forward (h={HOLD}): {num(walk.get('n_folds'))} dilim, tabanın üstünde "
        f"{num(walk.get('folds_above_base'))}, Holm'a göre anlamlı "
        f"{num(walk.get('folds_significant'))}. Portföy, para piyasasına göre "
        f"{num(get(e, 'result.portfolio.excess_vs.money_market.cumulative_pp'))} puan "
        f"(kümülatif), XU100'e göre "
        f"{num(get(e, 'result.portfolio.excess_vs.XU100.cumulative_pp'))} puan."
    )
    fps = get(e, "result.signal_study.false_positives", [])[:5]
    doc.h(3, f"En kötü 5 sinyal (h={HOLD}, yanlış pozitif)")
    doc.table(
        ["Tarih", "Hisse", "Sinyal lag (puan)", f"Göreli {HOLD}g %"],
        [
            [
                f["date"],
                f["ticker"],
                num(f.get("signal_lag_pp")),
                num(f.get(f"relative_{HOLD}d_pct")),
            ]
            for f in fps
        ],
    )

    doc.h(2, f"Grup tablosu (sector_catch_up, h={HOLD})")
    doc.text(
        family_note({"p_value": f"p (h={HOLD})"}, unit="grup")
        + " Sinyaller grup içinde birleştiği için aile birimi gruptur."
    )
    doc.table(
        ["Grup", "Zarf", "n", "İsabet %", "Taban %", "p (ham)", "Holm p", "Anlamlı (Holm)",
         "Para piyasasına göre (puan)", "WF tabanın üstünde", "Uyarılar"],
        [
            [
                g["ticker"], g["eid"], num(g["n"]), num(g["hit"]), num(g["base"]), p(g["p_value"]),
                p(g["p_value_holm"]), yesno(g["p_value_significant"]), num(g["money_pp"]),
                f"{num(g['walk'].get('folds_above_base'))}/{num(g['walk'].get('n_folds'))}",
                ", ".join(g["codes"]),
            ]
            for g in groups
        ],
    )  # fmt: skip

    doc.h(2, "Evren tablosu (30 hisse, güncel lag_20)")
    doc.text(
        "Grubu olmayan 8 hissede sektör-göreli analiz yapılmaz (docs/strategies.md, evren "
        "açıklaması). Lag yüzdeliği hissenin kendi lag geçmişine göredir. Bu tabloda test yoktur."
    )
    doc.table(
        ["Hisse", "Grup", "Zarf", "lag_20 (puan)", "lag_60 (puan)", "Lag yüzdeliği", "Sıra"],
        [
            [
                t, g or "grup yok", eid or "—",
                num(get(m, "lags_pp.20")), num(get(m, "lags_pp.60")),
                num(get(m, "lag_percentile_pct")), num(get(m, "rank")),
            ]
            for t, g, eid, m in tickers
        ],
    )  # fmt: skip

    doc.h(2, "Sınırlamalar")
    doc.text(
        "Geride kalmanın kalıcı mı geçici mi olduğu temel ve makro veriyle ayrıca incelenmelidir "
        "(04 ve 05 raporları). Hisse getirisi temettü dahil, endeksler fiyat endeksidir "
        "(RETURN_BASIS_MISMATCH). Grupların çoğu 2–4 hisselidir; medyan küçük grupta oynaktır."
    )
    summary = {
        "case": CASE,
        "label": label,
        "family": f"sector_catch_up h={HOLD} (10 grup)",
        "n_significant": n_sig,
    }
    return run, doc, summary
