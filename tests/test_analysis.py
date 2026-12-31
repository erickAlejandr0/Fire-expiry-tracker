from datetime import date, timedelta
from io import BytesIO

import pytest
from openpyxl import load_workbook

from src.adapters.report import build_report
from src.core.demo import demo_items
from src.core.status import STATUSES
from src.core.summary import by_month, by_site, by_status
from src.core.validation import Item

TODAY = date(2027, 1, 15)


@pytest.mark.parametrize("today", [date(2027, 1, 1), date(2027, 12, 31), date(2028, 2, 29)])
def test_demo_always_shows_every_status(today):
    counts = by_status(demo_items(today), today)
    assert all(counts[status] > 0 for status in STATUSES)


def test_site_totals_match_status_totals():
    items = demo_items(TODAY)
    per_site = by_site(items, TODAY).values()
    for status, total in by_status(items, TODAY).items():
        assert sum(site[status] for site in per_site) == total


def test_months_cross_the_year_and_skip_expired():
    items = demo_items(TODAY)
    months = by_month(items, date(2027, 11, 15))
    assert list(months)[:3] == ["2027-11", "2027-12", "2028-01"]
    assert len(months) == 12
    expected = sum(TODAY <= i.fecha_vencimiento <= date(2027, 12, 31) for i in items)
    assert sum(by_month(items, TODAY).values()) == expected


def test_report_matches_items_and_respects_filter():
    items = [i for i in demo_items(TODAY) if i.sede == "Local de ejemplo"]
    book = load_workbook(BytesIO(build_report(items, TODAY, total=8)))
    assert book.sheetnames == ["Resumen", "Pendientes"]
    assert book["Resumen"]["B3"].value == "3 de 8"
    assert [row[1].value for row in book["Pendientes"].iter_rows(min_row=2)] == ["EXT-01"]


def test_report_never_writes_user_formulas():
    bad = "=HYPERLINK(1)"
    item = Item(bad, "extintor", bad, bad, TODAY - timedelta(days=1), bad, bad)
    book = load_workbook(BytesIO(build_report([item], TODAY, total=1)))
    cells = [cell for sheet in book for row in sheet.iter_rows() for cell in row]
    assert all(cell.data_type != "f" for cell in cells)
