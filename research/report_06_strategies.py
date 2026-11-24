"""06 Backtest sonuçları ve benchmark karşılaştırması: strateji varyantları A–D (PDF §36, §29)."""

from __future__ import annotations

from common import Doc, Run, get, num, p, yesno

from bist.tools.compare import compare_strategies
from bist.tools.core.labels import LabelEvidence, decide

SLUG = "06_strategies"
TITLE = "Backtest sonuçları ve benchmark karşılaştırması (strateji varyantları)"
CASE = "Varyantlar A–D (strategies_v1)"
NAMES = {
    "variant_a": "A teknik",
    "variant_b": "B + sektör",
    "variant_c": "C + temel",
    "variant_d": "D + makro",
    "sector_catch_up": "Ref. sector_catch_up",
    "all_days": "Ref. tüm günler",
}


def _rows(block: dict) -> list[list[str]]:
    out = []
    for name, r in {**block["variants"], **block["references"]}.items():
        pf = r.get("portfolio") or {}
        out.append(
            [
                NAMES[name], num(r.get("n_signals")), num(r.get("n")), num(r.get("hit_rate_pct")),
                num(r.get("base_hit_rate_pct")), p(r.get("p_value")), p(r.get("p_holm")),
                yesno(r.get("significant")), num(r.get("mean_net_return_pct")),
                num(r.get("median_net_return_pct")), num(r.get("false_positive_rate_pct")),
                num(pf.get("cumulative_pct")), num(pf.get("excess_vs_money_market_pp")),
                yesno(r.get("below_money_market")), yesno(r.get("low_sample")),
            ]
        )  # fmt: skip
    return out


def _catch_up(block: dict) -> dict:
    return {"sector_catch_up": block["references"]["sector_catch_up"]}


HEADERS = [
    "Satır", "Sinyal", "Tamamlanan", "İsabet %", "Taban %", "p (ham)", "Holm p (varyantlar)",
    "Anlamlı", "Ort. net %", "Medyan net %", "Yanlış pozitif %", "Portföy kümülatif %",
    "Para piyasasına göre (puan)", "BELOW_MONEY_MARKET", "LOW_SAMPLE",
]  # fmt: skip


def build(u: dict) -> tuple[Run, Doc, dict]:
    run, doc = Run(SLUG), Doc()
    out = compare_strategies(as_of=u["analysis_date"])
    c = run.record("compare_strategies", out["rules"], {"as_of": out["as_of"]}, out)
    test, sel = out["test"], out["selection"]
    candidate = test["variants"].get(sel["candidate"]) if sel["candidate"] else None
    label = decide(
        LabelEvidence(
            "strategy_comparison",
            p_decision=candidate["p_holm"] if candidate else None,
            edge_positive=candidate["hit_rate_pct"] > candidate["base_hit_rate_pct"]
            if candidate
            else None,
            low_sample=bool(candidate and candidate["low_sample"]),
            below_money_market=bool(candidate and candidate["below_money_market"]),
        )
    )
    n_sig = sum(bool(r["significant"]) for r in test["variants"].values())

    doc.h(2, "Özet")
    doc.text(
        "Ön kayıtlı protokol (docs/strategies.md): kurallar ve dönemler sonuç görülmeden "
        "sabitlendi; seçim yalnız test döneminde, dört varyant tek Holm ailesi. Etiket kuraldan "
        "gelir (docs/labels.md); bu soru türünün aday etiketi yoktur."
    )
    best = sel["best"] or "yok (null)"
    reason = f"Neden: {sel['reason']}. " if sel["reason"] else ""
    doc.data(
        f"{c.eid}: en iyi varyant: **{best}**. {reason}Aday: {sel['candidate']} "
        f"(Holm p {p(candidate['p_holm'] if candidate else None)}); para piyasasının altında: "
        f"{yesno(get(sel, 'money_market.below_money_market'))}, para piyasasına göre "
        f"{num(get(sel, 'money_market.excess_vs_money_market_pp'))} puan."
    )
    doc.data(
        f"Vaka etiketi: **{label['primary']}** (izin verilen: {', '.join(label['labels'])}). "
        f"Test döneminde Holm'a göre anlamlı varyant sayısı: {n_sig}."
    )

    doc.h(2, "Yöntem")
    doc.text(
        "Evren: peer grubu olan 22 hisse. Sinyal t kapanışı, giriş t+1 açılış, çıkış t+10 "
        "kapanış; maliyet yön başına %0,2 + 0,0005. İsabet ve p brüt getiriyle (binom, tabana "
        "karşı), ortalama/medyan net getiri sinyal başına. Referans satırları Holm ailesine "
        "girmez, seçime katılmaz. İç içe varyantlar arasında formal fark testi yapılmaz "
        "(örneklemler bağımsız değil); farklar betimseldir. low_sample: tamamlanan sinyal < 30 "
        "(fizibilite eşiği); seçim kuralı bu alanı kullanmaz."
    )

    for key, title in (
        ("test", "Test dönemi (seçim)"),
        ("development_descriptive", "Geliştirme dönemi (yalnız betimsel)"),
    ):
        block = out[key]
        doc.h(2, title)
        doc.data(f"{block['period']['start']} – {block['period']['end']}.")
        doc.table(HEADERS, _rows(block))
        walk = [
            [
                NAMES[name], num(get(r, "walk_forward.n_folds")),
                num(get(r, "walk_forward.folds_above_base")),
                num(get(r, "walk_forward.folds_significant")),
                num(get(r, "walk_forward.hit_rate_min_pct")),
                num(get(r, "walk_forward.hit_rate_max_pct")),
            ]
            for name, r in {**block["variants"], **_catch_up(block)}.items()
        ]  # fmt: skip
        doc.table(
            ["Satır", "Walk-forward dilim", "Tabanın üstünde", "Anlamlı (Holm)", "İsabet min %",
             "İsabet maks %"],
            walk,
        )  # fmt: skip

    doc.h(2, "Sınırlamalar")
    doc.text(
        "Varyant E (haber/konuşma) kapsam dışıdır. B, C ve D az sinyal üretir; ortalama birkaç "
        "işleme bağlıdır. Portföy getirisi kolların nakitte geçen günlerinin politika faizi "
        "getirisini içerir; karar için para piyasasına göre fark okunmalıdır. `compare_strategies` "
        "kayıt defterinde değildir (modele açık değil); tam çıktı altın dosyadadır "
        "(tests/golden/strategies_v1.json)."
    )
    summary = {
        "case": CASE,
        "label": label,
        "family": "test dönemi varyantları (Holm)",
        "n_significant": n_sig,
    }
    return run, doc, summary
