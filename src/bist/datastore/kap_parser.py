"""KAP "Finansal Tablolar" dosyalarını (HTML, .xls uzantılı) uzun tabloya çevirir.

Saf fonksiyonlar: dosya okur, değer döndürür; diske yazmaz. Çağıran
`bist.pipeline.kap_import`tır; analiz sırasında ayrıştırılmış tablo
(`data/raw/kap/statements.parquet`) okunur (bkz. bist.datastore.fundamentals).

Dosya yapısı (1.3a-2 keşfi, docs/fundamentals.md):
    - Başlık: "Gönderim Tarihi", "Yıl", "Periyot", "Sunum Para Birimi",
      "Finansal Tablo Niteliği" (Konsolide / Konsolide Olmayan).
    - Her bölüm bir `table.financial-table tbl_<şablon>_role_<kod>`; satırlar
      taksonominin tamamıdır (doldurulmamış kalemler boş hücreyle gelir).
    - Kalemlerin XBRL kodu yoktur; anahtar (bölüm türü, etiket, aynı etiketin
      bölüm içindeki sırası) olur. Satır numarası taksonomi sürümüyle kayar.
    - Değer olarak görünen metin esastır: `title` niteliği bazı hücrelerde bir
      satır kayık geldiği için yalnız uyuşmazlık sayımında kullanılır.
    - Bankalarda bilanço sütunları TP / YP / Toplam alt sütunlarına ayrılır.
    - Özkaynak değişim tabloları (6xxxxx) sütun başlığı taşımadığı için alınmaz.

Sütunlar (`column`):
    cari / onceki   akım tablolarında (K/Z, nakit akışı) yıl başından kümülatif;
                    bilançoda dönem sonu bakiyesi (onceki = önceki yıl sonu)
    cari_3a / onceki_3a   6 ve 9 aylık K/Z raporlarında son 3 ay
    bir_onceki      geçmişe dönük düzeltmede bilançonun iki yıl önceki sütunu
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup, Tag

# Dosya adı: KOD[-KOD...]_<bildirim no>_<yıl>_<periyot>.xls
FILE_NAME = re.compile(
    r"^(?P<codes>[A-Z0-9]+(?:-[A-Z0-9]+)*)_(?P<notif>\d+)_(?P<year>\d{4})_(?P<period>[1-4])\.xls$"
)

UNIT_SCALE = {"TL": 1, "1.000 TL": 1_000, "1.000.000 TL": 1_000_000}
CONSOLIDATION = {"Konsolide": True, "Konsolide Olmayan": False}
TEMPLATES = ("general", "holding", "banks", "insurance")
OFF_BALANCE_ROLE = "210500"  # Bankalarda nazım hesaplar

_ROLE = re.compile(r"^tbl_(?P<template>[a-z]+)_role_(?P<code>\d{6})$")
_ROW = re.compile(r"-row-(\d+)$")
_DATE = r"(\d{2}\.\d{2}\.\d{4})"
_HEADER = re.compile(
    rf"^(?P<kind>Cari Dönem|Önceki Dönem|Bir Önceki Dönem)(?P<q> 3 Aylık)? {_DATE}(?: - {_DATE})?$"
)
COLUMN_KIND = {
    ("Cari Dönem", False): "cari",
    ("Önceki Dönem", False): "onceki",
    ("Cari Dönem", True): "cari_3a",
    ("Önceki Dönem", True): "onceki_3a",
    ("Bir Önceki Dönem", False): "bir_onceki",
}
PARTS = ("TP", "YP", "Toplam")

LONG_COLUMNS = [
    "section_role",
    "statement",
    "row",
    "label",
    "occurrence",
    "column",
    "part",
    "column_start_date",
    "column_end_date",
    "value_tl",
    "title_mismatch",
]


class KapFormatError(ValueError):
    """Dosya beklenen KAP biçiminde değil (bilinmeyen birim, başlık, sütun sayısı)."""


@dataclass(frozen=True)
class KapFileMeta:
    """Bir KAP mali tablo dosyasının başlık bilgileri."""

    file_name: str
    codes: tuple[str, ...]
    notification_id: str
    company: str
    published_at: pd.Timestamp  # İstanbul saati, saat dilimsiz
    year: int
    period_no: int
    unit: str
    consolidated: bool
    template: str
    period_end: pd.Timestamp  # Bilançonun "Cari Dönem" tarihi (mali yıl farkını taşır)
    title_mismatches: int

    @property
    def period(self) -> str:
        """KAP dönem kodu: yıl_periyot (4 = yıllık)."""
        return f"{self.year}_{self.period_no}"


def parse_file_name(name: str) -> tuple[tuple[str, ...], str, str]:
    """Dosya adından (kodlar, bildirim no, dönem kodu)."""
    match = FILE_NAME.match(name)
    if not match:
        raise KapFormatError(f"KAP dosya adı kalıbına uymuyor: {name}")
    codes = tuple(match["codes"].split("-"))
    return codes, match["notif"], f"{match['year']}_{match['period']}"


def statement_of(role_code: str) -> str | None:
    """Bölüm kodundan tablo türü; alınmayan bölümler için None."""
    if role_code == OFF_BALANCE_ROLE:
        return "off_balance"
    return {"2": "balance", "3": "income", "4": "oci", "5": "cash_flow"}.get(role_code[0])


def parse_number(text: str) -> float:
    """Görünen metni sayıya çevirir: "1.234.567" -> 1234567, "-5" -> -5, "" -> NaN."""
    text = text.strip()
    if not text:
        return float("nan")
    if not re.fullmatch(r"-?\d{1,3}(\.\d{3})*", text):
        raise KapFormatError(f"beklenmeyen sayı biçimi: {text!r}")
    return float(text.replace(".", ""))


def _text(element: Tag | None) -> str:
    return re.sub(r"\s+", " ", element.get_text(" ", strip=True)).strip() if element else ""


def _date(text: str | None) -> pd.Timestamp | None:
    return pd.Timestamp(pd.to_datetime(text, format="%d.%m.%Y")) if text else None


def _header_fields(soup: BeautifulSoup) -> dict[str, str]:
    fields: dict[str, str] = {}
    for div in soup.body.find_all("div", recursive=False):
        key, sep, value = _text(div).partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    for row in soup.select("table.financial-header-table tr"):
        cells = row.find_all("td")
        if len(cells) >= 2:
            fields[_text(cells[0])] = _text(cells[1])
    return fields


@dataclass(frozen=True)
class _Column:
    kind: str
    part: str | None
    start: pd.Timestamp | None
    end: pd.Timestamp


def _columns(headers: list[str]) -> list[_Column]:
    """Sütun başlıklarını değer sırasına göre sütunlara çevirir (TP/YP/Toplam dahil)."""
    main = [h for h in headers if h not in PARTS]
    parts = [h for h in headers if h in PARTS]
    periods = []
    for header in main:
        match = _HEADER.match(header)
        if not match:
            raise KapFormatError(f"bilinmeyen sütun başlığı: {header!r}")
        start, end = (match.group(3), match.group(4)) if match.group(4) else (None, match.group(3))
        kind = COLUMN_KIND[(match["kind"], bool(match["q"]))]
        periods.append((kind, _date(start), _date(end)))
    if not parts:
        return [_Column(kind, None, start, end) for kind, start, end in periods]
    if len(parts) % len(periods):
        raise KapFormatError(f"alt sütunlar ana sütunlara bölünmüyor: {headers}")
    per_period = len(parts) // len(periods)
    return [
        _Column(kind, part, start, end)
        for i, (kind, start, end) in enumerate(periods)
        for part in parts[i * per_period : (i + 1) * per_period]
    ]


def _title_mismatch(title: str | None, shown: str) -> bool:
    """`title` niteliği görünen değerle aynı sayıyı taşımıyorsa True ("-0" = "0")."""
    if title is None or shown == "":
        return (title is None) != (shown == "")
    return float(title) != parse_number(shown)


def _section_rows(table: Tag, role_code: str, columns: list[_Column], scale: int) -> list[dict]:
    rows: list[dict] = []
    seen: dict[str, int] = {}
    for tr in table.find_all("tr"):
        classes = tr.get("class") or []
        number = next((m for c in classes if (m := _ROW.search(c))), None)
        if number is None or "data-input-row" not in classes:
            continue  # başlık satırları ve iç içe tablolar
        label = _text(tr.select_one("td.taxonomy-field-title div.content-tr"))
        cells = tr.select("td.taxonomy-context-value div.taxonomy-label-field")
        if len(cells) != len(columns):
            raise KapFormatError(
                f"{role_code} satır {number.group(1)}: {len(cells)} değer, {len(columns)} sütun"
            )
        seen[label] = seen.get(label, 0) + 1
        for cell, column in zip(cells, columns, strict=True):
            shown = _text(cell)
            rows.append(
                {
                    "row": int(number.group(1)),
                    "label": label,
                    "occurrence": seen[label],
                    "column": column.kind,
                    "part": column.part,
                    "column_start_date": column.start,
                    "column_end_date": column.end,
                    "value_tl": parse_number(shown) * scale,
                    "title_mismatch": _title_mismatch(cell.get("title"), shown),
                }
            )
    return rows


def parse_kap_file(path: Path) -> tuple[KapFileMeta, pd.DataFrame]:
    """Bir KAP dosyasını başlık bilgileri ve uzun tablo olarak döndürür.

    Uzun tablonun kolonları LONG_COLUMNS'tur; dosya düzeyindeki bilgiler
    (sembol, dönem, bildirim, yayın zamanı, nitelik, şablon) KapFileMeta'dadır.

    Raises:
        KapFormatError: Ad, birim, nitelik, şablon veya sütun yapısı beklenmedikse.
    """
    codes, notification_id, period = parse_file_name(path.name)
    soup = BeautifulSoup(path.read_bytes(), "lxml")
    fields = _header_fields(soup)
    unit = fields.get("Sunum Para Birimi", "")
    if unit not in UNIT_SCALE:
        raise KapFormatError(f"{path.name}: bilinmeyen birim {unit!r}")
    nature = fields.get("Finansal Tablo Niteliği", "")
    if nature not in CONSOLIDATION:
        raise KapFormatError(f"{path.name}: bilinmeyen nitelik {nature!r}")
    if f"{fields.get('Yıl')}_{fields.get('Periyot')}" != period:
        raise KapFormatError(f"{path.name}: dosya adı ile başlıktaki dönem farklı")

    templates: set[str] = set()
    records: list[dict] = []
    for table in soup.select("table.financial-table"):
        role = next((m for c in table.get("class", []) if (m := _ROLE.match(c))), None)
        if role is None:
            continue
        templates.add(role["template"])
        statement = statement_of(role["code"])
        if statement is None:
            continue
        headers = [_text(h) for h in table.select("td.context-header")]
        columns = _columns(headers)
        for record in _section_rows(table, role["code"], columns, UNIT_SCALE[unit]):
            record.update(section_role=role.group(0)[4:], statement=statement)
            records.append(record)

    if len(templates) != 1 or not templates <= set(TEMPLATES):
        raise KapFormatError(f"{path.name}: şablon belirlenemedi {sorted(templates)}")
    frame = pd.DataFrame.from_records(records, columns=LONG_COLUMNS)
    balance = frame[(frame["statement"] == "balance") & (frame["column"] == "cari")]
    if balance.empty:
        raise KapFormatError(f"{path.name}: bilanço bulunamadı")
    meta = KapFileMeta(
        file_name=path.name,
        codes=codes,
        notification_id=notification_id,
        company=_text(soup.find("h1")),
        published_at=pd.Timestamp(
            pd.to_datetime(fields["Gönderim Tarihi"], format="%d.%m.%Y %H:%M:%S")
        ),
        year=int(fields["Yıl"]),
        period_no=int(fields["Periyot"]),
        unit=unit,
        consolidated=CONSOLIDATION[nature],
        template=templates.pop(),
        period_end=balance["column_end_date"].iloc[0],
        title_mismatches=int(frame["title_mismatch"].sum()),
    )
    return meta, frame
