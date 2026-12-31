"""Datos ficticios para probar la app sin preparar un archivo (HU-10)."""

from datetime import date, timedelta

from src.core.validation import Item

# codigo, tipo, sede, ubicacion, días hasta el vencimiento, responsable
_ROWS = (
    ("EXT-01", "extintor", "Bodega de ejemplo", "Zona A", -30, "Persona A"),
    ("EXT-02", "extintor", "Bodega de ejemplo", "Zona B", -2, "Persona B"),
    ("DET-01", "detector", "Bodega de ejemplo", "Zona A", 15, "Persona C"),
    ("CERT-01", "certificacion", "Bodega de ejemplo", "Oficina", 50, "Persona C"),
    ("EXT-03", "extintor", "Bodega de ejemplo", "Zona C", 120, "Persona A"),
    ("EXT-01", "extintor", "Local de ejemplo", "Entrada", 7, "Persona B"),
    ("DET-02", "detector", "Local de ejemplo", "Pasillo", 200, "Persona B"),
    ("OTR-01", "otro", "Local de ejemplo", "Cocina", 300, "Persona A"),
)


def demo_items(today: date) -> list[Item]:
    """Las fechas son relativas a hoy, así el ejemplo siempre muestra todos los estados."""
    return [
        Item(code, kind, site, place, today + timedelta(days=days), owner, "")
        for code, kind, site, place, days, owner in _ROWS
    ]
