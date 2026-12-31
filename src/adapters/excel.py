"""Plantilla (HU-01) y lectura del archivo (HU-02)."""

from datetime import date, timedelta
from io import BytesIO
from zipfile import ZipFile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from openpyxl.worksheet.datavalidation import DataValidation

from src.core.validation import COLUMNS, TYPES, Issue, Result, validate

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
MAX_UNZIPPED = 50 * 1024 * 1024
MAX_COLUMNS = 50
SHEET = "Datos"


def build_template(today: date) -> bytes:
    book = Workbook()
    sheet = book.active
    sheet.title = SHEET
    sheet.append(COLUMNS)
    sheet.append(
        [
            "EXT-01",
            "extintor",
            "Bodega de ejemplo",
            "Zona A",
            today + timedelta(days=90),
            "Persona de ejemplo",
            "",
        ]
    )
    sheet["E2"].number_format = "DD/MM/YYYY"
    sheet.freeze_panes = "A2"
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        sheet.column_dimensions[cell.column_letter].width = 22

    choices = DataValidation(type="list", formula1=f'"{",".join(TYPES)}"', allow_blank=True)
    sheet.add_data_validation(choices)
    choices.add(f"B2:B{MAX_ROWS + 1}")

    help_sheet = book.create_sheet("Instrucciones")
    for line in (
        "Llena la hoja Datos: una fila por equipo o certificación.",
        "Reemplaza la fila de ejemplo.",
        "Obligatorios: codigo, tipo, sede, fecha_vencimiento y responsable.",
        "Opcionales: ubicacion y correo.",
        "tipo: " + ", ".join(TYPES) + ".",
        "fecha_vencimiento: dd/mm/aaaa.",
        "El codigo no se repite dentro de una sede.",
    ):
        help_sheet.append([line])
    help_sheet.column_dimensions["A"].width = 70

    output = BytesIO()
    book.save(output)
    return output.getvalue()


def _fail(message):
    return Result([], [Issue(None, None, message)])


def read_workbook(filename: str, content: bytes) -> Result:
    if not filename.lower().endswith(".xlsx"):
        return _fail("Sube un archivo .xlsx.")
    if len(content) > MAX_BYTES:
        return _fail("El archivo supera 5 MB.")
    try:
        with ZipFile(BytesIO(content)) as archive:
            if sum(entry.file_size for entry in archive.infolist()) > MAX_UNZIPPED:
                return _fail("El archivo descomprimido es demasiado grande.")
        book = load_workbook(BytesIO(content), read_only=True, data_only=True)
        sheet = book[SHEET] if SHEET in book.sheetnames else book.worksheets[0]
        rows = []
        # Una fila extra permite saber si se superó el máximo.
        for row in sheet.iter_rows(values_only=True, max_row=MAX_ROWS + 2, max_col=MAX_COLUMNS):
            rows.append(row)
        book.close()
    except Exception:  # un archivo dañado puede fallar de muchas formas
        return _fail("No se pudo leer el archivo. Guárdalo de nuevo como .xlsx.")

    if len(rows) > MAX_ROWS + 1:
        return _fail(f"El archivo supera {MAX_ROWS} filas.")
    if not rows:
        return _fail("El archivo está vacío.")
    return validate(rows[0], enumerate(rows[1:], start=2))
