"""Conteos para los gráficos (HU-05) y el informe (HU-06)."""

from datetime import date

from src.core.status import STATUSES, status_of


def by_status(items, today: date) -> dict[str, int]:
    counts = dict.fromkeys(STATUSES, 0)
    for item in items:
        counts[status_of(item, today)] += 1
    return counts


def by_site(items, today: date) -> dict[str, dict[str, int]]:
    sites = sorted({item.sede for item in items})
    return {site: by_status([i for i in items if i.sede == site], today) for site in sites}


def by_month(items, today: date, months: int = 12) -> dict[str, int]:
    """Vencimientos desde hoy, por mes (AAAA-MM). Lo ya vencido no se incluye."""
    counts = {}
    for offset in range(months):
        year, month = divmod(today.month - 1 + offset, 12)
        counts[f"{today.year + year}-{month + 1:02d}"] = 0
    for item in items:
        key = f"{item.fecha_vencimiento:%Y-%m}"
        if item.fecha_vencimiento >= today and key in counts:
            counts[key] += 1
    return counts
