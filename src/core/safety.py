"""Evita que un texto del usuario se ejecute como fórmula al exportarlo a una hoja de cálculo."""

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def safe_cell(value: str) -> str:
    return "'" + value if value.startswith(FORMULA_PREFIXES) else value
