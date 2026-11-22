from __future__ import annotations

import math

import pytest

from bist.datastore.kap_parser import KapFormatError, parse_file_name, parse_kap_file, parse_number
from tests.factories import make_kap_html, make_kap_section

BALANCE = make_kap_section(
    "general_role_210015",
    ["Cari Dönem 31.03.2024", "Önceki Dönem 31.12.2023"],
    [
        ("#soyut", "DÖNEN VARLIKLAR"),
        ("Nakit ve Nakit Benzerleri", [("86.484.782", "86484782"), ("111.982.292", "111982292")]),
        ("Banka Kredileri", [("10", "10"), ("", None)]),
        ("Banka Kredileri", [("0", "0"), ("-5", "-5")]),
    ],
)
INCOME = make_kap_section(
    "general_role_310000",
    [
        "Cari Dönem 01.01.2024 - 30.06.2024",
        "Önceki Dönem 01.01.2023 - 30.06.2023",
        "Cari Dönem 3 Aylık 01.04.2024 - 30.06.2024",
        "Önceki Dönem 3 Aylık 01.04.2023 - 30.06.2023",
    ],
    [("Hasılat", [("370", "370"), ("357", "357"), ("190", "0"), ("183", "183")])],
)
Q2 = "TUPRS_1_2024_2.xls"
EQUITY_CHANGES = make_kap_section("general_role_610000", [], [("Kar Payları", [("1", "1")])])


def _parse(tmp_path, html, name="TUPRS_1289777_2024_1.xls"):
    path = tmp_path / name
    path.write_text(html, encoding="utf-8")
    return parse_kap_file(path)


def test_header_and_balance_values(tmp_path):
    meta, frame = _parse(tmp_path, make_kap_html([BALANCE, EQUITY_CHANGES]))
    assert meta.notification_id == "1289777"
    assert meta.period == "2024_1"
    assert meta.consolidated and meta.template == "general"
    assert str(meta.published_at) == "2024-05-22 18:29:38"
    assert str(meta.period_end.date()) == "2024-03-31"
    cash = frame[(frame.label == "Nakit ve Nakit Benzerleri") & (frame.column == "cari_ytd")]
    assert cash.value_tl.item() == 86_484_782_000
    assert set(frame.statement) == {"balance"}  # özkaynak değişim tablosu alınmaz


def test_blank_is_nan_zero_is_zero_and_occurrence_counts_repeats(tmp_path):
    _, frame = _parse(tmp_path, make_kap_html([BALANCE]))
    loans = frame[frame.label == "Banka Kredileri"].set_index(["occurrence", "column"]).value_tl
    assert math.isnan(loans[(1, "onceki_ytd")])
    assert loans[(2, "cari_ytd")] == 0
    assert loans[(2, "onceki_ytd")] == -5_000


@pytest.mark.parametrize(("unit", "scale"), [("TL", 1), ("1.000 TL", 1e3), ("1.000.000 TL", 1e6)])
def test_unit_scale(tmp_path, unit, scale):
    _, frame = _parse(tmp_path, make_kap_html([BALANCE], unit=unit))
    cash = frame[(frame.label == "Nakit ve Nakit Benzerleri") & (frame.column == "cari_ytd")]
    assert cash.value_tl.item() == 86_484_782 * scale


def test_shown_value_wins_over_title_and_mismatch_is_counted(tmp_path):
    meta, frame = _parse(tmp_path, make_kap_html([BALANCE, INCOME], period=2), Q2)
    quarter = frame[frame.column == "cari_3a"]
    assert quarter.value_tl.item() == 190_000
    assert quarter.title_mismatch.item()
    assert meta.title_mismatches == 1


def test_income_columns_carry_ytd_and_quarter_dates(tmp_path):
    _, frame = _parse(tmp_path, make_kap_html([BALANCE, INCOME], period=2), Q2)
    income = frame[frame.statement == "income"].set_index("column")
    assert list(income.index) == ["cari_ytd", "onceki_ytd", "cari_3a", "onceki_3a"]
    assert str(income.loc["cari_3a", "column_start_date"].date()) == "2024-04-01"


def test_bank_currency_parts(tmp_path):
    bank = make_kap_section(
        "banks_role_210011",
        ["Cari Dönem 31.12.2025", "Önceki Dönem 31.12.2024", *["TP", "YP", "Toplam"] * 2],
        [("Krediler", [(str(v), str(v)) for v in (1, 2, 3, 4, 5, 9)])],
    )
    meta, frame = _parse(tmp_path, make_kap_html([bank], year=2025, period=4), "AKBNK_1_2025_4.xls")
    values = frame.set_index(["column", "part"]).value_tl
    assert meta.template == "banks"
    assert values[("cari_ytd", "Toplam")] == 3_000
    assert values[("onceki_ytd", "Toplam")] == 9_000


def test_unknown_unit_and_period_mismatch_are_rejected(tmp_path):
    with pytest.raises(KapFormatError, match="birim"):
        _parse(tmp_path, make_kap_html([BALANCE], unit="USD"))
    with pytest.raises(KapFormatError, match="dönem"):
        _parse(tmp_path, make_kap_html([BALANCE], period=2))


def test_file_name_with_several_codes():
    codes, notif, period = parse_file_name("KRDMA-KRDMB-KRDMD_1299651_2024_1.xls")
    assert codes == ("KRDMA", "KRDMB", "KRDMD") and notif == "1299651" and period == "2024_1"
    with pytest.raises(KapFormatError):
        parse_file_name("TUPRS_2024_1.xls")


def test_parse_number():
    assert parse_number("-1.330.665") == -1_330_665
    with pytest.raises(KapFormatError):
        parse_number("1,5")
