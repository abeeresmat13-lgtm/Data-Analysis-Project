"""DataLens Studio - Automated Data Analysis & Visualization Platform.

Run with:  streamlit run app.py
The app contains no dataset-specific code: every list of columns, chart option and
statistic is derived from whatever file the user uploads.
"""
import base64
import html
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="DataLens Studio", page_icon="🔮", layout="wide", initial_sidebar_state="expanded")

from modules import loader, state  # noqa: E402
from modules.config import APP_NAME, SECTIONS, TAGLINE  # noqa: E402
from modules.filters import apply_filters  # noqa: E402
from modules.sections import (cleaning_page, dashboard, eda_page, explorer, export_page,  # noqa: E402
                              preprocessing_page, viz_page)
from modules.theme import apply_theme, register_plotly_template  # noqa: E402
from modules.ui import set_hue  # noqa: E402

apply_theme()
register_plotly_template()
state.init_state()
st.session_state.plot_n = 0


PHOTO = next(iter(sorted(Path(__file__).parent.joinpath("assets").glob("profile.*"))), None)
OWNER_NAME = "The Powerpuff Girls"          # <- put your name here
OWNER_ROLE = "Data Analysis Project Team"


def profile_card() -> None:
    """Round profile photo in the sidebar, read from assets/profile.(png|jpg|jpeg|webp)."""
    if PHOTO is not None:
        mime = "image/" + PHOTO.suffix.lstrip(".").lower().replace("jpg", "jpeg")
        src = f"data:{mime};base64,{base64.b64encode(PHOTO.read_bytes()).decode()}"
        avatar = f'<img src="{src}">'
    else:  # no photo yet: show the first letter of the name
        avatar = f'<div class="initial">{html.escape(OWNER_NAME[:1].upper())}</div>'
    st.markdown(f'<div class="profile">{avatar}<div class="pname">{html.escape(OWNER_NAME)}</div>'
                f'<div class="prole">{html.escape(OWNER_ROLE)}</div></div>', unsafe_allow_html=True)


def landing() -> None:
    set_hue("#7B2FFF")
    st.markdown('<div class="spectrum"></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="hero-title">Drop in a spreadsheet.<br>Get the whole analysis.</div>'
                f'<div class="hero-sub">{html.escape(TAGLINE)}. Upload any CSV or Excel file from the sidebar - '
                f'columns, types and charts are detected automatically, so nothing needs to be configured in code.</div>',
                unsafe_allow_html=True)
    cols = st.columns(4)
    for i, (name, (icon, hue, desc)) in enumerate(SECTIONS.items()):
        with cols[i % 4]:
            st.markdown(f'<div class="tile" style="--c:{hue}"><b>{icon} {html.escape(name)}</b><p>{html.escape(desc)}</p></div>',
                        unsafe_allow_html=True)
            st.markdown("<div style='height:.8rem'></div>", unsafe_allow_html=True)


# ---------------------------------------------------------------------------------------------
# Sidebar: upload
# ---------------------------------------------------------------------------------------------
with st.sidebar:
    st.markdown(f'<p class="brand">🔮 {APP_NAME}</p><p class="brand-sub">{html.escape(TAGLINE)}</p>', unsafe_allow_html=True)
    profile_card()
    upload = st.file_uploader("Upload a dataset", type=["csv", "tsv", "txt", "xlsx", "xlsm", "xls"],
                              help="CSV and Excel files. Excel workbooks with several sheets let you choose the sheet.")
    if upload is not None:
        raw, sheet = upload.getvalue(), None
        if upload.name.lower().endswith(loader.EXCEL_EXT):
            try:
                sheets = loader.list_sheets(raw, upload.name)
                sheet = st.selectbox("Sheet", sheets, index=sheets.index(loader.default_sheet(sheets)), key="sheet_pick")
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not open the workbook: {exc}")
                st.stop()
        file_key = (upload.name, len(raw), sheet)
        if st.session_state.file_key != file_key:
            try:
                data = loader.read_table(raw, upload.name, sheet)
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not read this file: {exc}")
                st.stop()
            state.set_dataset(data, upload.name + (f" [{sheet}]" if sheet else ""), file_key)

if not state.has_data():
    landing()
    st.stop()

df = st.session_state.df
groups = state.get_groups()

# ---------------------------------------------------------------------------------------------
# Sidebar: navigation, filters, history
# ---------------------------------------------------------------------------------------------
with st.sidebar:
    st.caption(f"📄 {st.session_state.name} · {df.shape[0]:,} rows × {df.shape[1]} columns")
    page = st.radio("Navigate", list(SECTIONS), format_func=lambda s: f"{SECTIONS[s][0]}  {s}",
                    label_visibility="collapsed", key="nav_page")

view, filter_notes = apply_filters(df, groups)

with st.sidebar:
    st.button("↶ Undo last step", on_click=state.undo, disabled=not st.session_state.history, key="sb_undo")
    st.button("⟲ Reset to original", on_click=state.reset, disabled=not st.session_state.log, key="sb_reset")
    if st.session_state.log:
        with st.expander(f"Change log ({len(st.session_state.log)})"):
            for i, entry in enumerate(st.session_state.log, 1):
                st.markdown(f"{i}. {entry}")

if st.session_state.flash:
    st.success(st.session_state.flash)
    st.session_state.flash = None
if filter_notes:
    st.info(f"Filters active: showing {len(view):,} of {len(df):,} rows - " + "; ".join(filter_notes))

filters_active = bool(filter_notes)
if page == "Dashboard":
    dashboard.render(df, view)
elif page == "Data Explorer":
    explorer.render(df, view)
elif page == "Data Cleaning":
    cleaning_page.render(df, view, filters_active)
elif page == "Exploratory Data Analysis":
    eda_page.render(df, view)
elif page == "Visualization":
    viz_page.render(df, view)
elif page == "Data Preprocessing":
    preprocessing_page.render(df, view, filters_active)
else:
    export_page.render(df, view, filters_active)
