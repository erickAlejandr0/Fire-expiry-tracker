#!/usr/bin/env bash
# Control de fin de fase: se detiene en el primer fallo. Ejecutar con el entorno virtual activo.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== estilo y reglas de seguridad"; ruff check .
echo "== pruebas y cobertura (mínimo 90 %)"; pytest -q --cov=src --cov=app --cov-fail-under=90
echo "== análisis de seguridad del código"; bandit -q -r src app.py
echo "== vulnerabilidades en dependencias"; # Excepción aceptada por el dueño del repositorio (fase 2): pillow entra con Streamlit, no había versión
# corregida y el fallo está en ImageMath con TIFF, que la app no usa. Revisar en la fase 4.
pip-audit -r requirements.lock --ignore-vuln CVE-2026-137940
echo "== archivos sensibles en git"
if git ls-files | grep -E '(^|/)\.env($|\.)|\.pem$|\.key$'; then echo "Hay archivos sensibles versionados"; exit 1; fi
echo "Fase verificada."
