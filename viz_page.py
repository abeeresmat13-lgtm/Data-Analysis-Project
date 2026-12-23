"""Visualization: seven chart types driven by user-selected columns."""
import streamlit as st

from .. import eda, reports, viz
from ..config import MAX_PLOT_POINTS
from ..state import get_groups
from ..ui import guarded, section_header, show_plot

CHARTS = ["Histogram", "Bar Chart", "Pie Chart", "Box Plot", "Scatter Plot", "Line Chart", "Correlation Heatmap"]
NONE = "(none)"


def add_to_gallery(title: str, fig) -> None:
    gallery = [g for g in st.session_state.gallery if g["title"] != title]
    gallery.append({"title": title, "json": fig.to_json()})
    st.session_state.gallery = gallery[-30:]


def _opt(label, options, key):
    choice = st.selectbox(label, [NONE] + list(options), key=key)
    return None if choice == NONE else choice


@guarded
def render(df, view):
    section_header("Visualization")
    groups = get_groups()
    num, cat, allc = groups["numeric"], groups["categorical"], groups["all"]
    left, right = st.columns([1, 3])

    with left:
        st.markdown("#### Chart settings")
        chart = st.selectbox("Chart type", CHARTS, key="w_viz_type")
        fig, note, ready = None, "", True

        if chart == "Histogram":
            ready = bool(num)
            if ready:
                col = st.selectbox("Numerical column", num, key="w_h_col")
                bins = st.slider("Bins", 5, 100, 30, key="w_h_bins")
                color = _opt("Split by (categorical)", cat, "w_h_color")
                marginal = st.selectbox("Marginal plot", ["box", "violin", "rug", "none"], key="w_h_marg")
                density = st.checkbox("Show density instead of counts", key="w_h_dens")
                fig, note = viz.histogram(view, col, bins, color, None if marginal == "none" else marginal, density)

        elif chart == "Bar Chart":
            col = st.selectbox("Category column", allc, index=allc.index(cat[0]) if cat else 0, key="w_b_col")
            agg = st.selectbox("Bar height", ["count", "mean", "sum", "median", "min", "max"], key="w_b_agg")
            y = st.selectbox("Numerical column", num, key="w_b_y") if agg != "count" and num else None
            top = st.slider("Show top N", 3, 50, 15, key="w_b_top")
            horizontal = st.checkbox("Horizontal bars", key="w_b_h")
            sep = None
            if agg == "count" and eda.detect_multivalue(view[col], ";") and st.checkbox("Split multi-answer cells on ';'", True, key="w_b_split"):
                sep = ";"
            ready = agg == "count" or y is not None
            if ready:
                fig, note = viz.bar(view, col, agg, y, top, horizontal, sep)

        elif chart == "Pie Chart":
            col = st.selectbox("Category column", allc, index=allc.index(cat[0]) if cat else 0, key="w_p_col")
            val = _opt("Size by (sum of numerical column)", num, "w_p_val")
            top = st.slider("Slices before 'Other'", 3, 15, 8, key="w_p_top")
            donut = st.checkbox("Donut style", True, key="w_p_donut")
            sep = ";" if val is None and eda.detect_multivalue(view[col], ";") and st.checkbox("Split multi-answer cells on ';'", True, key="w_p_split") else None
            fig, note = viz.pie(view, col, val, top, donut, sep)

        elif chart == "Box Plot":
            ready = bool(num)
            if ready:
                y = st.selectbox("Numerical column", num, key="w_x_y")
                x = _opt("Group by (categorical)", cat, "w_x_x")
                top = st.slider("Max groups", 3, 30, 12, key="w_x_top")
                pts = st.selectbox("Points", ["outliers", "all", "none"], key="w_x_pts")
                fig, note = viz.box(view, y, x, top, False if pts == "none" else pts)

        elif chart == "Scatter Plot":
            ready = len(num) >= 2
            if ready:
                x = st.selectbox("X axis", num, key="w_s_x")
                y = st.selectbox("Y axis", num, index=1, key="w_s_y")
                color = _opt("Color by", cat + num, "w_s_color")
                size = _opt("Size by", num, "w_s_size")
                trend = st.checkbox("Add trend line", True, key="w_s_trend")
                pts = st.slider("Max points drawn", 1000, 100000, MAX_PLOT_POINTS, 1000, key="w_s_pts")
                fig, note = viz.scatter(view, x, y, color, size, trend, pts)

        elif chart == "Line Chart":
            ready = bool(num)
            if ready:
                x = st.selectbox("X axis", allc, index=allc.index(groups["datetime"][0]) if groups["datetime"] else 0, key="w_l_x")
                ys = st.multiselect("Y axis (one or more numerical)", [c for c in num if c != x], default=[c for c in num if c != x][:1], key="w_l_y")
                agg = st.selectbox("Aggregate repeated X values", ["none", "mean", "sum", "median", "count"], key="w_l_agg")
                if ys:
                    fig, note = viz.line(view, x, ys, agg)

        else:
            ready = len(num) >= 2
            if ready:
                cols = st.multiselect("Numerical columns", num, default=num[:20], key="w_c_cols")
                method = st.radio("Method", ["pearson", "spearman"], horizontal=True, key="w_c_method")
                if len(cols) >= 2:
                    fig, note = viz.correlation_heatmap(eda.correlation_matrix(view, cols, method))

    with right:
        if not ready:
            st.info("This chart needs columns the dataset does not have (for example two numerical columns).")
        elif fig is None:
            st.info("Pick the columns on the left to draw the chart.")
        else:
            custom = st.text_input("Chart title (optional)", key="w_viz_title")
            if custom:
                fig.update_layout(title=custom)
            show_plot(fig)
            if note:
                st.caption(note)
            title = custom or fig.layout.title.text or chart
            a, b, c = st.columns(3)
            a.download_button("Download interactive HTML", reports.fig_to_html(fig), f"{chart.lower().replace(' ', '_')}.html", "text/html", key="w_viz_html")
            if b.button("Prepare PNG image", key="w_viz_png_btn"):
                png = reports.fig_to_png(fig)
                st.session_state["_png"] = (title, png)
            if c.button("Add to report gallery", key="w_viz_gal"):
                add_to_gallery(title, fig)
                st.toast(f"Saved '{title}' - find it in Export & Download")
            saved = st.session_state.get("_png")
            if saved and saved[0] == title:
                if saved[1]:
                    st.download_button("Download PNG", saved[1], f"{chart.lower().replace(' ', '_')}.png", "image/png", key="w_viz_png_dl")
                else:
                    st.warning("PNG export needs the Kaleido engine (pip install kaleido). The HTML download always works.")
