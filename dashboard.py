"""Dashboard: KPIs, data-type mix, missing values and the automatic quality report."""
import html

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from .. import eda, profiling
from ..config import AMBER, BLUE, CORAL, GREEN, PALETTE, PINK, TEAL, VIOLET
from ..state import get_groups, memo
from ..ui import badge, guarded, kpi, section_header, show_df, show_plot


@guarded
def render(df, view):
    section_header("Dashboard")
    groups = get_groups()
    quality = memo("quality", df, lambda d: profiling.quality_report(d, groups))
    n, m = view.shape

    a, b, c, d = st.columns(4)
    with a:
        kpi("Rows", f"{n:,}", f"of {len(df):,} in the dataset" if n != len(df) else "records", VIOLET)
    with b:
        kpi("Columns", f"{m:,}", f"{len(groups['datetime'])} datetime, {len(groups['text'])} text / id", TEAL)
    with c:
        kpi("Numeric columns", len(groups["numeric"]), "measurements and counts", BLUE)
    with d:
        kpi("Categorical columns", len(groups["categorical"]), "labels and groups", PINK)

    miss_pct = view.isna().sum().sum() / max(view.size, 1) * 100
    e, f, g, h = st.columns(4)
    with e:
        kpi("Missing cells", f"{miss_pct:.2f}%", f"{int(view.isna().sum().sum()):,} empty cells", AMBER)
    with f:
        kpi("Duplicate rows", f"{quality['duplicates']:,}", f"{quality['duplicates'] / max(len(df), 1) * 100:.2f}% of the dataset", CORAL)
    with g:
        kpi("Memory (approx.)", f"{view.memory_usage(deep=False).sum() / 1e6:,.1f} MB", "in the browser session", GREEN)
    with h:
        kpi("Quality score", f"{quality['score']:.0f}/100", quality["rating"], VIOLET)

    left, right = st.columns(2)
    with left:
        types = pd.Series(groups["types"]).value_counts().rename_axis("Type").reset_index(name="Columns")
        fig = px.pie(types, names="Type", values="Columns", hole=0.55, title="Column types", color_discrete_sequence=PALETTE)
        fig.update_traces(textinfo="value+label", sort=False)
        fig.update_layout(showlegend=False)
        show_plot(fig)
    with right:
        miss = (view.isna().mean() * 100).sort_values(ascending=False)
        miss = miss[miss > 0].head(15)
        if miss.empty:
            st.success("No missing values in the current view.")
        else:
            data = miss.rename_axis("Column").reset_index(name="Missing %")
            fig = px.bar(data, x="Missing %", y="Column", orientation="h", title="Columns with the most missing values",
                         color="Missing %", color_continuous_scale=[[0, "#FFE3A3"], [1, CORAL]], text="Missing %")
            fig.update_traces(texttemplate="%{text:.1f}%", cliponaxis=False)
            fig.update_yaxes(autorange="reversed")
            fig.update_coloraxes(showscale=False)
            show_plot(fig)

    st.markdown("### Automatic data-quality report")
    st.caption("Computed on the full working dataset (filters do not change it).")
    gauge_col, issues_col = st.columns([1, 2])
    with gauge_col:
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=quality["score"], number={"suffix": "/100"},
            title={"text": f"Quality: {quality['rating']}"},
            gauge={"axis": {"range": [0, 100]}, "bar": {"color": VIOLET, "thickness": 0.28},
                   "steps": [{"range": [0, 50], "color": "#FDE4DE"}, {"range": [50, 70], "color": "#FFF0CC"},
                             {"range": [70, 85], "color": "#D8F0F0"}, {"range": [85, 100], "color": "#DDF3E4"}]}))
        fig.update_layout(height=280, margin=dict(t=70, b=10))
        show_plot(fig)
    with issues_col:
        cnt = quality["counts"]
        st.markdown(f"{badge('High')} **{cnt['High']}** &nbsp; {badge('Medium')} **{cnt['Medium']}** &nbsp; {badge('Low')} **{cnt['Low']}**",
                    unsafe_allow_html=True)
        issues = quality["issues"]
        if issues.empty:
            st.success("No issues found - this dataset is in great shape.")
        else:
            sev = st.multiselect("Show severity", ["High", "Medium", "Low"], default=["High", "Medium"], key="w_dash_sev")
            show_df(issues[issues["Severity"].isin(sev)], height=300)

    st.markdown("### Key insights")
    for line in _insights(df, groups):
        st.markdown(f"- {line}")


def _insights(df, groups):
    out = [f"The dataset has **{len(df):,} rows** and **{df.shape[1]} columns** "
           f"({len(groups['numeric'])} numeric, {len(groups['categorical'])} categorical)."]
    miss = (df.isna().mean() * 100).sort_values(ascending=False)
    if miss.iloc[0] > 0:
        out.append(f"**{html.escape(str(miss.index[0]))}** has the most missing data ({miss.iloc[0]:.1f}%); "
                   f"{int((miss > 0).sum())} columns have at least one gap.")
    num = groups["numeric"]
    if len(num) >= 2:
        corr = memo("corr_pearson", df, lambda d: eda.correlation_matrix(d, num[:60]))
        top = eda.top_pairs(corr, 1)
        if len(top):
            r = top.iloc[0]
            out.append(f"Strongest linear relationship: **{r['Column A']}** and **{r['Column B']}** (r = {r['Correlation']:.2f}, {r['Strength'].lower()}).")
    for c in groups["categorical"][:2]:
        vc = df[c].value_counts(normalize=True)
        if len(vc):
            out.append(f"Most common **{c}**: {vc.index[0]} ({vc.iloc[0] * 100:.1f}% of non-missing rows).")
    return out
