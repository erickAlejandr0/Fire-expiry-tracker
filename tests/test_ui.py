import time

from streamlit.testing.v1 import AppTest

from src.adapters.excel import read_workbook
from tests.test_excel import row, workbook


def dashboard():
    from datetime import date

    from src.core.validation import Issue, Item, Result
    from src.ui.dashboard import show

    def item(code, expires, site):
        return Item(code, "extintor", site, "", expires, "Ana", "")

    items = [
        item("E-1", date(2027, 1, 1), "A"),
        item("E-2", date(2027, 2, 1), "B"),
        item("=E3", date(2027, 12, 1), "B"),
    ]
    show(Result(items, [Issue(5, "sede", "Está vacío.")]), date(2027, 1, 15))


def test_app_starts_without_errors():
    app = AppTest.from_file("../app.py").run(timeout=30)
    assert not app.exception
    assert "plantilla" in app.info[0].value


def test_totals_change_with_filters():
    app = AppTest.from_function(dashboard).run(timeout=30)
    assert [m.value for m in app.metric] == ["1", "1", "1"]
    assert "1 fila(s)" in app.warning[0].value
    app.multiselect[0].select("B").run()
    assert [m.value for m in app.metric] == ["0", "1", "1"]
    listing = next(d.value for d in app.dataframe if "Código" in d.value)
    assert "'=E3" in listing["Código"].tolist()


def test_thousand_rows_under_three_seconds():
    content = workbook(*(row(codigo=f"E-{n}") for n in range(1000)))
    start = time.perf_counter()
    assert len(read_workbook("a.xlsx", content).items) == 1000
    assert time.perf_counter() - start < 3


def test_demo_mode_can_be_entered_and_left():
    app = AppTest.from_file("../app.py").run(timeout=30)
    app.button[0].click().run(timeout=30)
    assert not app.exception
    assert "ficticios" in app.info[0].value
    assert len(app.metric) == 3
    app.button[0].click().run(timeout=30)
    assert len(app.metric) == 0
