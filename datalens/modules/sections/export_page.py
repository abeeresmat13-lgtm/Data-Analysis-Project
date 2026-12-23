"""Export & Download: cleaned dataset, analysis report and generated charts."""
import streamlit as st

from .. import profiling, reports
from ..state import get_groups, memo
from ..ui import guarded, section_header, show_plot


def _prepared_download(label, key, build, filename, mime, signature):
    """Two-step download: build the file on demand (it can be slow), then offer it."""
    store = st.session_state._prepared
    if st.button(f"Prepare {label}", key=f"w_prep_{key}"):
        with st.spinner(f"Building {label}..."):
            try:
                store[key] = (signature, build())
            except Exception as exc:  # noqa: BLE001
                st.error(f"Could not build {label}: {exc}")
                return
    item = store.get(key)
    if item and item[0] == signature:
        st.download_button(f"Download {label}", item[1], filename, mime, key=f"w_dl_{key}")
    elif item:
        st.caption("The data changed since this file was prepared - prepare it again.")


@guarded
def render(df, view, filters_active=False):
    section_header("Export & Download")
    groups = get_groups()
    version = st.session_state.df_version
    name = st.session_state.name.rsplit(".", 1)[0] or "dataset"

    st.markdown("### Cleaned dataset")
    scope = "Working dataset (all rows)"
    if filters_active:
        scope = st.radio("What to export", ["Working dataset (all rows)", "Filtered rows only"], horizontal=True, key="w_exp_scope")
    data = view if scope.startswith("Filtered") else df
    st.write(f"**{len(data):,} rows × {data.shape[1]} columns** - includes every cleaning and preprocessing step you applied.")
    sig = (version, len(data), scope)
    c1, c2 = st.columns(2)
    with c1:
        _prepared_download("CSV", "csv", lambda: reports.to_csv_bytes(data), f"{name}_cleaned.csv", "text/csv", sig)
    with c2:
        _prepared_download("Excel", "xlsx", lambda: reports.to_excel_bytes(data), f"{name}_cleaned.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", sig)

    st.markdown("### Analysis report")
    st.caption("Overview, data-quality issues, column summary, statistics, correlations, change log and the charts saved in the gallery.")
    quality = memo("quality", df, lambda d: profiling.quality_report(d, groups))
    figures = reports.gallery_figures()
    rsig = (version, len(figures), tuple(t for t, _ in figures))

    def ctx():
        return reports.build_context(df, groups, quality, st.session_state.log, st.session_state.name)

    c1, c2 = st.columns(2)
    with c1:
        _prepared_download("PDF report", "pdf", lambda: reports.build_pdf(ctx(), figures), f"{name}_report.pdf", "application/pdf", rsig)
    with c2:
        _prepared_download("HTML report", "html", lambda: reports.build_html(ctx(), figures), f"{name}_report.html", "text/html", rsig)

    st.markdown("### Generated visualizations")
    if not figures:
        st.info("Charts you save with 'Add to report gallery' (Visualization and EDA pages) appear here.")
        return
    st.write(f"{len(figures)} saved chart(s).")
    _prepared_download("all charts (ZIP)", "zip", reports.zip_gallery, f"{name}_charts.zip", "application/zip", rsig)
    for i, (title, fig) in enumerate(figures):
        with st.expander(title):
            show_plot(fig, key=f"gallery_{i}")
            a, b, c = st.columns(3)
            a.download_button("HTML", reports.fig_to_html(fig), f"chart_{i + 1}.html", "text/html", key=f"w_g_html_{i}")
            if b.button("Prepare PNG", key=f"w_g_png_{i}"):
                st.session_state[f"_gpng_{i}"] = reports.fig_to_png(fig)
            png = st.session_state.get(f"_gpng_{i}")
            if png:
                c.download_button("Download PNG", png, f"chart_{i + 1}.png", "image/png", key=f"w_g_pngdl_{i}")
            if c.button("Remove from gallery", key=f"w_g_rm_{i}"):
                st.session_state.gallery = [g for j, g in enumerate(st.session_state.gallery) if j != i]
                st.rerun()
