"""Estado de vencimiento (HU-03) y filtros (HU-04)."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from src.core.validation import Item

EXPIRED, SOON, VALID = "Vencido", "Por vencer", "Vigente"
STATUSES = (EXPIRED, SOON, VALID)
SOON_DAYS = 60
PANAMA = ZoneInfo("America/Panama")


def today_in_panama(now: datetime | None = None) -> date:
    """El servidor puede estar en otra zona; las fechas se evalúan con la hora de Panamá."""
    return (now or datetime.now(PANAMA)).astimezone(PANAMA).date()


def days_left(item: Item, today: date) -> int:
    return (item.fecha_vencimiento - today).days


def status_of(item: Item, today: date) -> str:
    days = days_left(item, today)
    if days < 0:
        return EXPIRED
    return SOON if days <= SOON_DAYS else VALID


def filter_items(items, today, *, sedes=(), tipos=(), estados=(), responsables=()):
    """Un filtro vacío no restringe. El resultado queda ordenado por urgencia."""
    chosen = [
        item
        for item in items
        if (not sedes or item.sede in sedes)
        and (not tipos or item.tipo in tipos)
        and (not estados or status_of(item, today) in estados)
        and (not responsables or item.responsable in responsables)
    ]
    return sorted(chosen, key=lambda i: (i.fecha_vencimiento, i.sede, i.codigo))
