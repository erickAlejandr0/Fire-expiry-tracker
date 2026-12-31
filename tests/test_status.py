from datetime import UTC, date, datetime, timedelta

import pytest

from src.core.safety import safe_cell
from src.core.status import EXPIRED, SOON, VALID, filter_items, status_of, today_in_panama
from src.core.validation import Item

TODAY = date(2027, 1, 15)


def item(days, **changes):
    values = dict(codigo="E-1", tipo="extintor", sede="A", ubicacion="", responsable="Ana", correo="")
    values.update(changes)
    return Item(fecha_vencimiento=TODAY + timedelta(days=days), **values)


@pytest.mark.parametrize(("days", "expected"), [(-1, EXPIRED), (0, SOON), (60, SOON), (61, VALID)])
def test_status_boundaries(days, expected):
    assert status_of(item(days), TODAY) == expected


def test_uses_panama_date():
    assert today_in_panama(datetime(2027, 1, 16, 3, 0, tzinfo=UTC)) == date(2027, 1, 15)


def test_filters_combine_and_sort_by_urgency():
    items = [item(90), item(-5, codigo="E-2"), item(10, codigo="E-3", sede="B", responsable="Luis")]
    assert [i.codigo for i in filter_items(items, TODAY)] == ["E-2", "E-3", "E-1"]
    assert [i.codigo for i in filter_items(items, TODAY, sedes=["A"], estados=[EXPIRED])] == ["E-2"]
    assert filter_items(items, TODAY, responsables=["Luis"], tipos=["detector"]) == []


@pytest.mark.parametrize("text", ["=1+1", "+1", "-1", "@SUM(A1)"])
def test_escapes_formulas(text):
    assert safe_cell(text) == "'" + text


def test_keeps_normal_text():
    assert safe_cell("Bodega 12") == "Bodega 12"
