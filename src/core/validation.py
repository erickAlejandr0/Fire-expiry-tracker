"""Reglas de validación de la lista de equipos (HU-02). No depende de Excel ni de la interfaz."""

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime

COLUMNS = ("codigo", "tipo", "sede", "ubicacion", "fecha_vencimiento", "responsable", "correo")
REQUIRED = ("codigo", "tipo", "sede", "fecha_vencimiento", "responsable")
OPTIONAL_COLUMNS = ("ubicacion", "correo")
TYPES = ("extintor", "detector", "certificacion", "otro")
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


@dataclass(frozen=True)
class Item:
    codigo: str
    tipo: str
    sede: str
    ubicacion: str
    fecha_vencimiento: date
    responsable: str
    correo: str


@dataclass(frozen=True)
class Issue:
    row: int | None  # fila de Excel; None si el problema es del archivo
    column: str | None
    message: str


@dataclass(frozen=True)
class Result:
    items: list[Item]
    issues: list[Issue]


def normalize(text):
    """'Fecha Vencimiento' y 'fecha_vencimiento' son la misma columna."""
    plain = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode()
    return "_".join(plain.lower().split())


def parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(str(value).strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def validate(header, rows):
    """header: nombres de columna. rows: pares (número de fila, valores)."""
    names = [normalize(name) for name in header]
    missing = [c for c in COLUMNS if c not in names and c not in OPTIONAL_COLUMNS]
    if missing:
        return Result(
            [], [Issue(None, None, "Faltan columnas: " + ", ".join(missing) + ". Usa la plantilla.")]
        )

    repeated = [c for c in COLUMNS if names.count(c) > 1]
    if repeated:
        return Result([], [Issue(None, None, "Columnas repetidas: " + ", ".join(repeated) + ".")])

    items, issues, seen = [], [], {}
    for number, values in rows:
        record = dict(zip(names, values, strict=False))  # filas de distinto largo
        if all(str(record.get(c) or "").strip() == "" for c in COLUMNS):
            continue
        text = {c: str(record.get(c) if record.get(c) is not None else "").strip() for c in COLUMNS}
        found = [Issue(number, c, "Está vacío. Escribe un valor.") for c in REQUIRED if not text[c]]

        kind = normalize(text["tipo"])
        if text["tipo"] and kind not in TYPES:
            found.append(Issue(number, "tipo", "Usa uno de estos: " + ", ".join(TYPES) + "."))

        expires = None
        if text["fecha_vencimiento"]:
            expires = parse_date(record["fecha_vencimiento"])
            if expires is None:
                found.append(Issue(number, "fecha_vencimiento", "Fecha no válida. Usa dd/mm/aaaa."))

        if text["correo"] and not EMAIL.fullmatch(text["correo"]):
            found.append(Issue(number, "correo", "Correo no válido. Corrígelo o déjalo vacío."))

        key = (text["sede"].casefold(), text["codigo"].casefold())
        if text["codigo"] and text["sede"]:
            if key in seen:
                found.append(
                    Issue(number, "codigo", f"Repetido en esta sede (ya está en la fila {seen[key]}).")
                )
            else:
                seen[key] = number

        if found:
            issues.extend(found)
        else:
            items.append(
                Item(
                    text["codigo"],
                    kind,
                    text["sede"],
                    text["ubicacion"],
                    expires,
                    text["responsable"],
                    text["correo"],
                )
            )

    if not items and not issues:
        issues.append(Issue(None, None, "El archivo no tiene registros."))
    return Result(items, issues)
