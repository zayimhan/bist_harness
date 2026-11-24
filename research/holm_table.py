"""Evren tabloları: her p sütunu hisseler ailesinde Holm (tools.core.multiple), türetilmiş zarf."""

from __future__ import annotations

from common import Run

from bist.tools.core.multiple import family_size, holm_across


def adjust(run: Run, name: str, rows: list[dict], p_keys: list[str]) -> list[dict]:
    """rows: {'ticker', 'eid', <p_key>...}. Her p_key için `{p}_holm`, `{p}_significant`.

    Sonuç `research.derived` zarfına yazılır: düzeltilmiş p'ler, aile büyüklüğü ve anlamlı hisse
    sayısı (raporda geçen her türetilmiş sayı bu zarftadır).
    """
    for key in p_keys:
        rows = holm_across(rows, key)
    summary = {
        key: {
            "family_size": family_size(rows, key),
            "n_significant": sum(bool(r.get(f"{key}_significant")) for r in rows),
            "significant_tickers": [r["ticker"] for r in rows if r.get(f"{key}_significant")],
        }
        for key in p_keys
    }
    run.derived(
        f"{name}: hisseler arası Holm",
        {
            "n_tickers": len(rows),
            "families": summary,
            "rows": [
                {
                    "ticker": r["ticker"],
                    **{
                        k: r.get(k)
                        for key in p_keys
                        for k in (key, f"{key}_holm", f"{key}_significant")
                    },
                }
                for r in rows
            ],
        },
        inputs=sorted({r["eid"] for r in rows if r.get("eid")}),
    )
    return rows


def family_note(p_keys_labels: dict[str, str], unit: str = "hisse") -> str:
    names = ", ".join(p_keys_labels.values())
    return (
        f"Çoklu test: {names} sütunları evrendeki {unit} ailesinde Holm ile düzeltildi "
        f"(`tools.core.multiple.holm_across`; p'si olmayan {unit} aileye girmez). "
        '"Anlamlı" sütunu Holm p < 0,05\'e göredir; ham p yalnız bilgi içindir.'
    )
