"""Data Explorer: dimensions, column names and types, first/last rows and descriptive statistics."""
import plotly.express as px
import streamlit as st

from .. import eda, profiling
from ..state import get_groups, memo
from ..ui import chips, guarded, kpi, section_header, show_df, show_plot
from ..viz import histogram


@guarded
def render(df, view):
    section_header("Data Explorer")
    groups = get_groups()
    t1, t2, t3, t4 = st.tabs(["Overview", "Rows", "Columns", "Statistics"])

    with t1:
        a, b, c, d = st.columns(4)
        with a:
            kpi("Rows", f"{view.shape[0]:,}", "dimension 1")
        with b:
            kpi("Columns", view.shape[1], "dimension 2")
        with c:
            kpi("Numerical columns", len(groups["numeric"]))
        with d:
            kpi("Categorical columns", len(groups["categorical"]))
        left, right = st.columns(2)
        with left:
            st.markdown("**Numerical columns**")
            chips(groups["numeric"])
        with right:
            st.markdown("**Categorical columns**")
            chips(groups["categorical"])
        if groups["datetime"] or groups["text"]:
            l2, r2 = st.columns(2)
            with l2:
                st.markdown("**Datetime columns**")
                chips(groups["datetime"])
            with r2:
                st.markdown("**Text / identifier columns**")
                chips(groups["text"])
        with st.expander("Column names, data types and non-null counts (df.info)"):
            st.code(profiling.info_text(view))

    with t2:
        n = st.slider("Rows to show", 5, 100, 10, key="w_exp_n")
        default = list(view.columns[:20])
        cols = st.multiselect("Columns to display", list(view.columns), default=default, key="w_exp_cols") or list(view.columns)
        st.markdown("**First rows**")
        show_df(view[cols].head(n), hide_index=False)
        st.markdown("**Last rows**")
        show_df(view[cols].tail(n), hide_index=False)
        with st.expander("Search rows"):
            s1, s2 = st.columns([1, 2])
            col = s1.selectbox("Column", list(view.columns), key="w_exp_search_col")
            text = s2.text_input("Contains", key="w_exp_search_text")
            if text:
                hits = view[view[col].astype(str).str.contains(text, case=False, regex=False, na=False)]
                st.caption(f"{len(hits):,} matching rows (showing up to 200)")
                show_df(hits.head(200), hide_index=False)

    with t3:
        summary = memo("colsum", df, lambda d: profiling.column_summary(d, groups["types"])) if view is df \
            else profiling.column_summary(view, groups["types"])
        show_df(summary, height=420)
        st.markdown("#### Inspect one column")
        col = st.selectbox("Column", list(view.columns), key="w_exp_inspect")
        kind = groups["types"].get(col)
        s = view[col]
        a, b, c = st.columns(3)
        with a:
            kpi("Detected type", kind or str(s.dtype))
        with b:
            kpi("Missing", f"{int(s.isna().sum()):,}", f"{s.isna().mean() * 100:.1f}%")
        with c:
            kpi("Unique values", f"{s.nunique():,}")
        if kind == "numeric":
            fig, _ = histogram(view, col, 30, None, "box")
            show_plot(fig)
        else:
            top = eda.frequency_table(s, top=20)
            fig = px.bar(top, x="Value", y="Count", text="Count", title=f"Most frequent values of {col}")
            show_plot(fig)

    with t4:
        st.markdown("**Numerical columns**")
        if groups["numeric"]:
            show_df(view[groups["numeric"]].describe().T.round(3).reset_index().rename(columns={"index": "Column"}))
        else:
            st.info("No numerical columns.")
        st.markdown("**Categorical columns**")
        if groups["categorical"]:
            show_df(eda.categorical_stats(view, groups["categorical"]))
        else:
            st.info("No categorical columns.")
        st.caption("More statistics (median, mode, skewness...) are in Exploratory Data Analysis.")
