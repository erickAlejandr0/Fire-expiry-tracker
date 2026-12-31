#!/usr/bin/env bash
# Control de fin de fase: se detiene en el primer fallo. Ejecutar con el entorno virtual activo.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== estilo y reglas de seguridad"; ruff check .
echo "== pruebas y cobertura (mínimo 90 %)"; pytest -q --cov=src --cov-fail-under=90
echo "== análisis de seguridad del código"; bandit -q -r src
echo "== vulnerabilidades en dependencias"; pip-audit -r requirements.txt
echo "== archivos sensibles en git"
if git ls-files | grep -E '(^|/)\.env($|\.)|\.pem$|\.key$'; then echo "Hay archivos sensibles versionados"; exit 1; fi
echo "Fase verificada."
