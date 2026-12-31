"""Fire Expiry Tracker. Los datos cargados viven solo en la sesión: no se guardan ni se cachean."""

import streamlit as st

from src.adapters.excel import build_template, read_workbook
from src.core.demo import demo_items
from src.core.status import today_in_panama
from src.core.validation import Result
from src.ui.dashboard import show

st.set_page_config(page_title="Fire Expiry Tracker", page_icon="🧯", layout="wide")
today = today_in_panama()

st.subheader("Vencimientos de protección contra incendios")
st.caption(
    "Apoya la gestión interna. No certifica el cumplimiento de ninguna norma "
    "ni reemplaza una inspección o un sistema de alarma."
)
st.download_button(
    "Descargar plantilla",
    build_template(today),
    file_name="plantilla-vencimientos.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    on_click="ignore",
)
uploaded = st.file_uploader("Sube tu archivo .xlsx (máximo 5 MB)", type=["xlsx"])

if uploaded is not None:
    show(read_workbook(uploaded.name, uploaded.getvalue()), today)
elif st.session_state.get("demo"):
    st.info("Estás viendo datos ficticios. Sube tu archivo para reemplazarlos.")
    st.button("Salir del ejemplo", on_click=st.session_state.pop, args=("demo",))
    show(Result(demo_items(today), []), today)
else:
    st.info("Descarga la plantilla, llénala y súbela para ver qué está vencido o por vencer.")
    st.button("Probar con datos de ejemplo", on_click=st.session_state.update, kwargs={"demo": True})
