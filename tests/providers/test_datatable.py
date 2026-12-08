"""`row_cells` against both `<stzh-datatable>` row shapes, and the three parsers built on it.

`fixtures/keyed_rows/` holds the price page and Hallenbad City's page as the city served them on
2026-12-07, the day its CMS switched content tables from positional rows to rows keyed by column
`key` — the change that aborted the weekly refresh with `'str' object has no attribute 'get'`.
The sibling fixtures one directory up are the SAME two pages in the old positional shape, and the
city changed no fact in between, so each parser must read the same facts from both.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from swimzh.core.result import Ok
from swimzh.providers.datatable import row_cells
from swimzh.providers.mietobjekt import parse_mietobjekte
from swimzh.providers.price_scraper import parse_prices
from swimzh.providers.schedule_scraper import parse_schedule

FIXTURES = Path(__file__).resolve().parent / "fixtures"
KEYED = FIXTURES / "keyed_rows"
AS_OF = date(2026, 12, 7)

COLUMNS = [{"key": "aaa", "text": "Wochentag"}, {"key": "bbb", "text": "Zeit"}]


def _both(name: str) -> tuple[str, str]:
    return (
        (FIXTURES / name).read_text(encoding="utf-8"),
        (KEYED / name).read_text(encoding="utf-8"),
    )


def test_a_positional_row_reads_each_cells_value_in_order() -> None:
    rows = [[{"value": "Montag"}, {"value": "8–22 Uhr"}]]
    assert row_cells(COLUMNS, rows) == [["Montag", "8–22 Uhr"]]


def test_a_keyed_row_is_ordered_by_the_columns_not_by_its_own_key_order() -> None:
    """The row's `id` is not a cell, and its key order is not the column order."""
    rows = [{"bbb": "8–22 Uhr", "id": "0", "aaa": "Montag"}]
    assert row_cells(COLUMNS, rows) == [["Montag", "8–22 Uhr"]]


def test_a_keyed_row_header_cell_is_an_object_and_reads_as_its_value() -> None:
    rows = [{"id": "0", "aaa": {"value": "Einzeleintritte", "isHeader": True}, "bbb": "Fr. 8.–"}]
    assert row_cells(COLUMNS, rows) == [["Einzeleintritte", "Fr. 8.–"]]


def test_a_keyed_row_missing_a_column_keeps_its_width() -> None:
    assert row_cells(COLUMNS, [{"id": "0", "aaa": "Montag"}]) == [["Montag", ""]]


def test_both_shapes_can_share_one_payload_and_junk_rows_contribute_nothing() -> None:
    rows = [[{"value": "Montag"}, "bare"], {"aaa": "Dienstag", "bbb": 7}, "junk", None]
    assert row_cells(COLUMNS, rows) == [["Montag", ""], ["Dienstag", ""]]


def test_payloads_that_are_not_lists_yield_no_rows() -> None:
    assert row_cells(COLUMNS, {"aaa": "Montag"}) == []
    assert row_cells(None, [{"aaa": "Montag"}]) == [[]]
    assert row_cells(["not-a-column", {"text": "keyless"}], [{"aaa": "Montag"}]) == [["", ""]]


def test_the_keyed_fixtures_really_are_keyed() -> None:
    """Guards the guard: if these were ever re-saved positional, the tests below prove nothing."""
    for name in ("preise_abos.html", "hallenbad_city.html"):
        positional, keyed = _both(name)
        assert 'rows="[{' in keyed
        assert 'rows="[{' not in positional


def test_the_price_page_reads_the_same_tariffs_from_keyed_rows() -> None:
    positional, keyed = _both("preise_abos.html")
    result = parse_prices(keyed, AS_OF)
    assert isinstance(result, Ok), result
    assert result == parse_prices(positional, AS_OF)
    # `Erwachsene<br>(ab 20 J.)` — the keyed page breaks the header; the bound is still read.
    assert result.value.general.entries[0].display == "Erwachsene (ab 20 J.) Fr. 8.00"


def test_a_pool_page_reads_the_same_schedule_from_keyed_rows() -> None:
    positional, keyed = _both("hallenbad_city.html")
    result = parse_schedule(keyed)
    assert isinstance(result, Ok), result
    assert result.value.rules
    assert result == parse_schedule(positional)


def test_a_pool_page_reads_the_same_lockers_and_rentals_from_keyed_rows() -> None:
    positional, keyed = _both("hallenbad_city.html")
    result = parse_mietobjekte(keyed)
    assert isinstance(result, Ok), result
    assert len(result.value.lockers) == 4
    assert len(result.value.rentals) == 3
    assert result == parse_mietobjekte(positional)
