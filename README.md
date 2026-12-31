# Fire Expiry Tracker

[![CI](https://github.com/erickAlejandr0/Fire-expiry-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/erickAlejandr0/Fire-expiry-tracker/actions/workflows/ci.yml)

Sistema de control de vencimientos de protección contra incendios.

A partir de un archivo Excel, permite saber qué extintores, detectores y certificaciones están vencidos, cuáles vencen pronto y quién es responsable de cada uno, y descargar un informe con esa información. Está pensado para bodegas, propiedades horizontales, locales comerciales y quienes les dan mantenimiento, con Panamá como primer contexto.

**Demo:** <https://fire-expiry-tracker.happydesert-5dfbeb9b.eastus.azurecontainerapps.io/>
La primera visita puede tardar unos segundos. Usa solo datos ficticios.

> La herramienta apoya la gestión interna: no certifica el cumplimiento de ninguna norma ni reemplaza una inspección o un sistema de alarma.

**Estado:** versión 1 desplegada; pendiente la validación con usuarios.

## Funciones

- Plantilla de Excel descargable.
- Validación por fila y columna, con indicaciones para corregir. Las filas válidas se muestran aunque otras fallen.
- Estados **Vencido**, **Por vencer** (de 0 a 60 días) y **Vigente**, con la fecha de Panamá.
- Filtros por sede, tipo, estado y responsable.
- Gráficos por mes (próximos 12) y por sede, cada uno con su tabla.
- Informe en Excel que respeta los filtros.
- Modo de demostración con datos ficticios.

## Arquitectura

Un solo servicio, sin base de datos: el archivo se procesa en memoria durante la sesión y la app no lo guarda.

```mermaid
flowchart LR
    U[Usuario] -->|HTTPS: sube .xlsx| APP
    APP -->|estados, gráficos, informe| U
    subgraph Azure[Azure Container Apps: 0 a 1 réplica]
        APP[Streamlit]
    end
    GIT[Push a main] --> CI[GitHub Actions: verificar y construir]
    CI -->|imagen| GHCR[GitHub Container Registry]
    GHCR -.->|actualización manual| APP
```

### Capas

```mermaid
flowchart TB
    app[app.py] --> ui
    app --> adapters
    app --> core
    ui[src/ui: pantallas] --> core
    ui --> adapters
    adapters[src/adapters: Excel] --> core[src/core: reglas de negocio]
```

| Ruta | Contenido |
|---|---|
| `app.py` | Punto de entrada: plantilla, carga y modo de demostración |
| `src/core/` | Validación, estados, filtros, conteos y datos de ejemplo. No depende de Streamlit ni de openpyxl |
| `src/adapters/` | Plantilla, lectura del archivo e informe |
| `src/ui/` | Totales, filtros, tabla y gráficos |
| `tests/` | Pruebas unitarias y de interfaz |

### Decisiones

| Decisión | Motivo | Consecuencia |
|---|---|---|
| Streamlit sin API aparte | No hay otros clientes | `core` se puede exponer después |
| Sin base de datos | Alcance y costo | El Excel del usuario es el registro |
| Sin recordatorios automáticos | Mantener el alcance reducido | Hay que abrir la app para revisar |
| Container Apps con 0 a 1 réplica | Limitar el consumo | Arranque en frío |
| Imagen en GitHub Container Registry | Sin costo adicional | La imagen es pública |

## Formato del archivo

| Columna | Obligatoria | Regla |
|---|---|---|
| `codigo` | Sí | Único por sede |
| `tipo` | Sí | `extintor`, `detector`, `certificacion` u `otro` |
| `sede` | Sí | |
| `ubicacion` | No | |
| `fecha_vencimiento` | Sí | Celda de fecha o `dd/mm/aaaa` |
| `responsable` | Sí | |
| `correo` | No | Formato válido si se llena |

## Ejecutar en local

Requiere Python 3.12.

```bash
python3.12 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.lock -r requirements-dev.txt
```

```bash
streamlit run app.py
```

Con Docker:

```bash
docker build -t fire-expiry-tracker .
```

```bash
docker run --rm -p 8501:8501 fire-expiry-tracker
```

## Calidad

```bash
./scripts/verify.sh
```

Ejecuta ruff, pytest con cobertura mínima del 90 %, bandit, pip-audit y comprueba que no haya archivos sensibles en git. La CI lo corre en cada pull request y en cada push a `main`.

## Seguridad y privacidad

- Solo `.xlsx`, con límites de 5 MB, 50 MB descomprimido y 5.000 filas.
- Lectura de XML con `defusedxml`.
- Los textos se escapan para que no se ejecuten como fórmulas en el informe ni en las descargas.
- Los errores no muestran trazas y las estadísticas de uso de Streamlit están desactivadas.
- El contenedor corre con un usuario sin privilegios.
- El archivo sí viaja al servidor para procesarse, y la demo es pública y sin inicio de sesión.

**Excepción aceptada:** `pip-audit` ignora `CVE-2026-137940` de `pillow` (dependencia de Streamlit). No había versión corregida y el fallo afecta a operaciones con imágenes TIFF que la app no usa. Se revisa cuando haya una versión nueva.

## Actualizar el despliegue

La CI publica la imagen al hacer push a `main`, pero Azure no se actualiza solo. Para crear una revisión nueva, usa la etiqueta del commit:

```bash
az containerapp update --name fire-expiry-tracker --resource-group rg-fire-expiry --image ghcr.io/erickalejandr0/fire-expiry-tracker:<hash-completo>
```

## Pendiente

- Prueba con usuarios.
- Fuera de la versión 1: recordatorios automáticos, inicio de sesión y base de datos.
