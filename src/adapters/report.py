"""Informe descargable en .xlsx (HU-06)."""

from datetime import date
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font

from src.core.safety import safe_cell
from src.core.status import VALID, days_left, status_of
from src.core.summary import by_site, by_status


def _style(sheet, width):
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for column in "ABCDEFGHI":
        sheet.column_dimensions[column].width = width


def build_report(items, today: date, *, total: int) -> bytes:
    """items: registros ya filtrados. total: registros antes de filtrar."""
    book = Workbook()
    summary = book.active
    summary.title = "Resumen"
    summary.append(["Informe de vencimientos"])
    summary.append(["Fecha de corte", today])
    summary["B2"].number_format = "DD/MM/YYYY"
    summary.append(["Registros incluidos", f"{len(items)} de {total}"])
    summary.append([])
    counts = by_status(items, today)
    summary.append(["Sede", *counts])
    for site, values in by_site(items, today).items():
        summary.append([safe_cell(site), *values.values()])
    summary.append(["Total", *counts.values()])
    _style(summary, 24)

    pending = book.create_sheet("Pendientes")
    pending.append(
        ["Estado", "Código", "Vence", "Días", "Tipo", "Sede", "Ubicación", "Responsable", "Correo"]
    )
    for item in items:
        status = status_of(item, today)
        if status == VALID:
            continue
        pending.append(
            [
                status,
                safe_cell(item.codigo),
                item.fecha_vencimiento,
                days_left(item, today),
                item.tipo,
                safe_cell(item.sede),
                safe_cell(item.ubicacion),
                safe_cell(item.responsable),
                safe_cell(item.correo),
            ]
        )
        pending.cell(pending.max_row, 3).number_format = "DD/MM/YYYY"
    pending.freeze_panes = "A2"
    _style(pending, 18)

    output = BytesIO()
    book.save(output)
    return output.getvalue()
