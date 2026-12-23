"""Exploratory Data Analysis: statistics, frequencies, group-by, correlation and column relationships."""
import pandas as pd
import plotly.express as px
import streamlit as st

from .. import eda
from ..state import get_groups
from ..ui import guarded, section_header, show_df, show_plot
from ..viz import box, correlation_heatmap, crosstab_heatmap, scatter


def _gallery_button(fig, title, key):
    from .viz_page import add_to_gallery
    if st.button("Add chart to report gallery", key=key):
        add_to_gallery(title, fig)
        st.toast("Saved to the gallery (Export & Download)")


@guarded
def render(df, view):
    section_header("Exploratory Data Analysis")
    groups = get_groups()
    num, cat = groups["numeric"], groups["categorical"]
    tabs = st.tabs(["Descriptive statistics", "Frequency distributions", "Group-by & aggregation", "Correlation analysis", "Column relationships"])

    # ---- Descriptive statistics ----------------------------------------------------------
    with tabs[0]:
        if num:
            cols = st.multiselect("Numerical columns", num, default=num[:30], key="w_eda_num")
            st.caption("Mean, median, mode, standard deviation, minimum and maximum (plus spread and shape).")
            if cols:
                show_df(eda.numeric_stats(view, cols).round(3), height=360)
        else:
            st.info("No numerical columns.")
        if cat:
            st.markdown("**Categorical columns**")
            cols = st.multiselect("Categorical columns", cat, default=cat[:30], key="w_eda_cat")
            if cols:
                show_df(eda.categorical_stats(view, cols), height=300)

    # ---- Frequency distributions ------------------------------------------------------------
    with tabs[1]:
        col = st.selectbox("Column", list(view.columns), key="w_freq_col")
        s = view[col]
        is_num = pd.api.types.is_numeric_dtype(s) and s.nunique() > 15
        c1, c2, c3 = st.columns(3)
        bins = c1.slider("Number of bins", 3, 50, 10, key="w_freq_bins") if is_num else None
        top = c2.slider("Show top N values", 5, 100, 20, key="w_freq_top")
        sep = None
        if not is_num and eda.detect_multivalue(s, ";"):
            c3.markdown("<div style='height:1.9rem'></div>", unsafe_allow_html=True)
            if c3.checkbox("Split multi-answer cells on ';'", True, key="w_freq_split"):
                sep = ";"
        table = eda.frequency_table(s, top=top, sep=sep, bins=bins)
        if table.empty:
            st.info("This column has no values to count.")
        else:
            left, right = st.columns([2, 3])
            with left:
                show_df(table, height=420)
            with right:
                fig = px.bar(table, x="Value", y="Count", text="Percent", title=f"Frequency distribution of {col}")
                fig.update_traces(texttemplate="%{text}%", cliponaxis=False)
                show_plot(fig)

    # ---- Group-by & aggregation ----------------------------------------------------------------
    with tabs[2]:
        by = st.multiselect("Group by", list(view.columns), default=cat[:1], key="w_gb_by")
        values = st.multiselect("Aggregate these numerical columns", [c for c in num if c not in by], key="w_gb_vals")
        aggs = st.multiselect("Aggregations", ["count", "mean", "median", "sum", "min", "max", "std", "nunique"],
                              default=["mean", "count"], key="w_gb_aggs")
        if by and (values and aggs or not values):
            res = eda.groupby_agg(view, by, values, aggs)
            sort_col = st.selectbox("Sort result by", list(res.columns), index=len(res.columns) - 1, key="w_gb_sort")
            res = res.sort_values(sort_col, ascending=False).reset_index(drop=True)
            st.caption(f"{len(res):,} groups")
            show_df(res.head(1000).round(3), height=380)
            st.download_button("Download result (CSV)", res.to_csv(index=False).encode("utf-8-sig"), "groupby_result.csv", "text/csv", key="w_gb_dl")
            if len(by) == 1 and len(res.columns) > 1:
                value_col = res.columns[-1] if not values else [c for c in res.columns if c != by[0]][0]
                top = res.head(20).copy()
                top[by[0]] = top[by[0]].astype(str)
                fig = px.bar(top, x=by[0], y=value_col, text=value_col, title=f"{value_col} by {by[0]} (top 20)")
                fig.update_traces(texttemplate="%{text:,.4g}", cliponaxis=False)
                show_plot(fig)
        else:
            st.info("Pick at least one column to group by, and numerical columns with aggregations.")

    # ---- Correlation analysis ------------------------------------------------------------------------
    with tabs[3]:
        if len(num) < 2:
            st.info("Correlation needs at least two numerical columns.")
        else:
            c1, c2 = st.columns([3, 1])
            cols = c1.multiselect("Columns", num, default=num[:20], key="w_corr_cols")
            method = c2.radio("Method", ["pearson", "spearman"], key="w_corr_method")
            if len(cols) >= 2:
                corr = eda.correlation_matrix(view, cols, method)
                fig, note = correlation_heatmap(corr)
                show_plot(fig)
                st.caption(note)
                _gallery_button(fig, "Correlation heatmap", "w_corr_gal")
                thr = st.slider("Only list pairs with |correlation| at least", 0.0, 1.0, 0.3, 0.05, key="w_corr_thr")
                pairs = eda.top_pairs(corr, 200)
                show_df(pairs[pairs["Correlation"].abs() >= thr].head(50))

    # ---- Relationships between two columns -------------------------------------------------------------
    with tabs[4]:
        usable = num + cat
        if len(usable) < 2:
            st.info("Pick two numerical or categorical columns - this dataset does not have enough of them.")
        else:
            c1, c2 = st.columns(2)
            a = c1.selectbox("First column", usable, key="w_rel_a")
            b = c2.selectbox("Second column", [c for c in usable if c != a], key="w_rel_b")
            kind = lambda c: "num" if c in num else "cat"  # noqa: E731
            try:
                res = eda.analyze_relationship(view, a, b, kind(a), kind(b))
            except ValueError as exc:
                st.warning(str(exc))
                return
            for note in res["notes"]:
                st.markdown(f"- {note}")
            left, right = st.columns([1, 2])
            with left:
                show_df(res["summary"].assign(Value=res["summary"]["Value"].map(lambda v: f"{v:,.4g}")))
            with right:
                if res["kind"] == "num-num":
                    fig, note = scatter(view, a, b, trend=True)
                    st.caption(note)
                elif res["kind"] == "cat-num":
                    fig, _ = box(view, res["num"], res["cat"])
                else:
                    fig = crosstab_heatmap(res["table"])
                show_plot(fig)
            if res["table"] is not None:
                st.markdown("**Detail table**")
                show_df(res["table"].round(3) if res["kind"] == "cat-num" else res["table"], hide_index=res["kind"] == "cat-num")
            _gallery_button(fig, f"{a} vs {b}", "w_rel_gal")
