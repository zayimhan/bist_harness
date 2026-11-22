"""Testlerde kullanılan sentetik veri üreticileri."""

from __future__ import annotations

import numpy as np
import pandas as pd


def make_prices(start: str, end: str, seed: int = 0) -> pd.DataFrame:
    """İş günleri için rastgele yürüyüşlü, tutarlı bir OHLCV tablosu üretir."""
    index = pd.bdate_range(start, end, name="date")
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(index))))
    return pd.DataFrame(
        {
            "open": close,
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "adj_close": close,
            "volume": 1_000_000.0,
        },
        index=index,
    )


def _kap_cell(value: str, title: str | None) -> str:
    title_attr = f' title="{title}"' if title is not None else ""
    return (
        '<td class="taxonomy-context-value"><div><div class="gwt-Label taxonomy-label-field"'
        f"{title_attr}>{value}</div></div></td>"
    )


def make_kap_section(role: str, headers: list[str], rows: list[tuple]) -> str:
    """KAP bölüm tablosu. rows: (etiket, [(görünen, title), ...]) veya ("#soyut", etiket)."""
    head = "".join(f'<td class="context-header"><div>{h}</div></td>' for h in headers)
    body = []
    for number, (label, values) in enumerate(rows, start=1):
        if label == "#soyut":
            body.append(
                f'<tr class="{role}-row-{number} abstract-row"><td class="taxonomy-field-title">'
                f'<div class="content-tr">{values}</div></td></tr>'
            )
            continue
        cells = "".join(_kap_cell(v, t) for v, t in values)
        body.append(
            f'<tr class="{role}-row-{number} data-input-row"><td class="taxonomy-field-title">'
            f'<table><tr><td><div class="gwt-Label content-tr">{label}</div></td></tr></table>'
            f'</td><td class="taxonomy-footnote-cell"></td>{cells}</tr>'
        )
    return (
        f'<table class="financial-table tbl_{role}"><tbody><tr><td colspan="3"></td>{head}</tr>'
        + "".join(body)
        + "</tbody></table>"
    )


def make_kap_html(
    sections: list[str],
    unit: str = "1.000 TL",
    nature: str = "Konsolide",
    published: str = "22.05.2024 18:29:38",
    year: int = 2024,
    period: int = 1,
) -> str:
    """KAP "Finansal Tablolar" dosyasının sadeleştirilmiş bir kopyası."""
    return (
        "<html><head><meta charset='utf-8'></head><body>"
        "<h1>ÖRNEK A.Ş.</h1><h1>Finansal Rapor</h1>"
        f"<div>Gönderim Tarihi:{published}</div><div>Bildirim Tipi:FR</div>"
        f"<div>Yıl:{year}</div><div>Periyot:{period}</div>"
        '<table class="financial-header-table">'
        f"<tr><td>Sunum Para Birimi</td><td>{unit}</td></tr>"
        f"<tr><td>Finansal Tablo Niteliği</td><td>{nature}</td></tr></table>"
        + "".join(sections)
        + "</body></html>"
    )
