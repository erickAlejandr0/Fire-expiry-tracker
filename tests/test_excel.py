from datetime import date
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import openpyxl
from openpyxl import Workbook

from src.adapters.excel import MAX_BYTES, MAX_ROWS, MAX_UNZIPPED, build_template, read_workbook
from src.core.validation import COLUMNS

TODAY = date(2027, 1, 15)


def row(**changes):
    values = dict(
        zip(COLUMNS, ["EXT-01", "extintor", "Bodega", "Zona A", "20/03/2027", "Ana", ""], strict=True)
    )
    values.update(changes)
    return [values[c] for c in COLUMNS]


def workbook(*rows, header=COLUMNS):
    book = Workbook()
    book.active.append(header)
    for values in rows:
        book.active.append(values)
    output = BytesIO()
    book.save(output)
    return output.getvalue()


def read(*rows, **kwargs):
    return read_workbook("lista.xlsx", workbook(*rows, **kwargs))


def test_unchanged_template_is_valid():
    result = read_workbook("plantilla.xlsx", build_template(TODAY))
    assert result.issues == []
    assert result.items[0].fecha_vencimiento == date(2027, 4, 15)


def test_valid_rows_remain_when_others_fail():
    result = read(row(), row(codigo="EXT-02", fecha_vencimiento="31/02/2027"))
    assert [i.codigo for i in result.items] == ["EXT-01"]
    assert (result.issues[0].row, result.issues[0].column) == (3, "fecha_vencimiento")


def test_required_type_and_email():
    result = read(row(responsable="", tipo="manguera", correo="sin-arroba"))
    assert {i.column for i in result.issues} == {"responsable", "tipo", "correo"}


def test_duplicate_code_only_within_same_site():
    result = read(row(), row(codigo="ext-01"), row(sede="Otra"))
    assert len(result.items) == 2
    assert result.issues[0].column == "codigo"


def test_accents_and_header_format_are_accepted():
    header = ["Código", "Tipo", "Sede", "Fecha Vencimiento", "Responsable"]
    result = read(["C-1", "Certificación", "Bodega", "01/02/2027", "Ana"], header=header)
    assert result.issues == []
    assert result.items[0].tipo == "certificacion"


def test_missing_columns():
    result = read(["EXT-01"], header=["codigo"])
    assert "Faltan columnas" in result.issues[0].message


def test_empty_and_blank_rows():
    assert "no tiene registros" in read().issues[0].message
    assert len(read(row(), [""] * 7).items) == 1


def test_rejects_bad_files():
    assert ".xlsx" in read_workbook("a.csv", b"").issues[0].message
    assert "5 MB" in read_workbook("a.xlsx", b"0" * (MAX_BYTES + 1)).issues[0].message
    assert "No se pudo leer" in read_workbook("a.xlsx", b"no es excel").issues[0].message


def test_row_limits():
    thousand = read(*(row(codigo=f"E-{n}") for n in range(1000)))
    assert (len(thousand.items), thousand.issues) == (1000, [])
    too_many = read(*(row(codigo=f"E-{n}") for n in range(MAX_ROWS + 1)))
    assert str(MAX_ROWS) in too_many.issues[0].message


def test_rejects_repeated_columns():
    result = read(row() + ["X"], header=[*COLUMNS, "codigo"])
    assert "repetidas" in result.issues[0].message


def test_rejects_zip_bomb():
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        archive.writestr("xl/big.xml", b"0" * (MAX_UNZIPPED + 1))
    assert len(output.getvalue()) < MAX_BYTES
    assert "descomprimido" in read_workbook("a.xlsx", output.getvalue()).issues[0].message


def test_openpyxl_uses_safe_xml_parser():
    assert openpyxl.DEFUSEDXML
