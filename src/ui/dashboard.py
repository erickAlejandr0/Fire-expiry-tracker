"""Vista de resultados. Recibe datos ya validados; no lee archivos."""

from datetime import date

import altair as alt
import pandas as pd
import streamlit as st

from src.adapters.report import build_report
from src.core.safety import safe_cell
from src.core.status import EXPIRED, SOON, STATUSES, VALID, days_left, filter_items, status_of
from src.core.summary import by_month, by_site
from src.core.validation import Result

# Icono y texto: el estado no depende solo del color.
LABELS = {EXPIRED: "▲ Vencido", SOON: "◔ Por vencer", VALID: "✓ Vigente"}
COLORS = {
    LABELS[EXPIRED]: "background-color:#FEE4E2;color:#B42318",
    LABELS[SOON]: "background-color:#FFF4D6;color:#8A5A00",
}


def to_table(items, today: date) -> pd.DataFrame:
    # La tabla permite descargar CSV, por eso se escapan los textos.
    return pd.DataFrame(
        [
            {
                "Estado": LABELS[status_of(i, today)],
                "Código": safe_cell(i.codigo),
                "Vence": i.fecha_vencimiento,
                "Días": days_left(i, today),
                "Tipo": i.tipo,
                "Sede": safe_cell(i.sede),
                "Ubicación": safe_cell(i.ubicacion),
                "Responsable": safe_cell(i.responsable),
                "Correo": safe_cell(i.correo),
            }
            for i in items
        ]
    )


def show_issues(result: Result) -> None:
    file_problems = [x for x in result.issues if x.row is None]
    for problem in file_problems:
        st.error(problem.message)
    rows = [x for x in result.issues if x.row is not None]
    if rows:
        count = len({x.row for x in rows})
        st.warning(f"Revisar: {count} fila(s) con errores no se incluyen en los totales.")
        with st.expander("Ver qué corregir", expanded=not result.items):
            st.dataframe(
                pd.DataFrame(
                    [{"Fila": x.row, "Columna": x.column, "Cómo corregir": x.message} for x in rows]
                ),
                hide_index=True,
            )


def show_charts(items, today: date) -> None:
    # Cada gráfico tiene su tabla con las mismas cifras.
    st.markdown("**Vencimientos en los próximos 12 meses**")
    months = pd.DataFrame(by_month(items, today).items(), columns=["Mes", "Vencimientos"])
    # Gráficos sin zoom: así no atrapan el desplazamiento en el celular.
    st.altair_chart(
        alt.Chart(months)
        .mark_bar(color="#1D4ED8")
        .encode(x=alt.X("Mes:N", title=None), y=alt.Y("Vencimientos:Q", axis=alt.Axis(tickMinStep=1)))
    )
    with st.expander("Ver como tabla"):
        st.dataframe(months, hide_index=True)

    st.markdown("**Estado por sede**")
    sites = pd.DataFrame(
        [{"Sede": safe_cell(site), **counts} for site, counts in by_site(items, today).items()]
    )
    long = sites.melt(id_vars="Sede", var_name="Estado", value_name="Registros")
    st.altair_chart(
        alt.Chart(long)
        .mark_bar()
        .encode(
            x=alt.X("Registros:Q", axis=alt.Axis(tickMinStep=1)),
            y=alt.Y("Sede:N", title=None),
            color=alt.Color(
                "Estado:N",
                scale=alt.Scale(domain=list(STATUSES), range=["#B42318", "#C99700", "#8A94A3"]),
                legend=alt.Legend(orient="top", title=None),
            ),
        )
    )
    with st.expander("Ver como tabla "):
        st.dataframe(sites, hide_index=True)


def show(result: Result, today: date) -> None:
    show_issues(result)
    if not result.items:
        return

    # Los totales van arriba, aunque se calculan después de elegir los filtros.
    summary = st.container()
    with st.expander("Filtros"):
        columns = st.columns(4)

        def choose(column, label, options):
            return column.multiselect(label, options, placeholder="Todos")

        sedes = choose(columns[0], "Sede", sorted({i.sede for i in result.items}))
        tipos = choose(columns[1], "Tipo", sorted({i.tipo for i in result.items}))
        estados = choose(columns[2], "Estado", STATUSES)
        responsables = choose(columns[3], "Responsable", sorted({i.responsable for i in result.items}))
    items = filter_items(
        result.items, today, sedes=sedes, tipos=tipos, estados=estados, responsables=responsables
    )

    totals = summary.columns(3)
    for column, status in zip(totals, STATUSES, strict=True):
        column.metric(LABELS[status], sum(status_of(i, today) == status for i in items))

    if not items:
        st.info("Ningún registro coincide con los filtros.")
        return
    listing, charts = st.tabs(["Lista", "Gráficos"])
    with listing:
        table = to_table(items, today)
        st.dataframe(
            table.style.map(lambda v: COLORS.get(v, ""), subset=["Estado"]),
            hide_index=True,
            column_config={"Vence": st.column_config.DateColumn(format="DD/MM/YYYY")},
        )
    with charts:
        show_charts(items, today)
    st.caption(f"{len(items)} de {len(result.items)} registros. Fecha de corte: {today:%d/%m/%Y}.")
    st.download_button(
        "Descargar informe",
        build_report(items, today, total=len(result.items)),
        file_name=f"informe-vencimientos-{today:%Y-%m-%d}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        on_click="ignore",
    )
