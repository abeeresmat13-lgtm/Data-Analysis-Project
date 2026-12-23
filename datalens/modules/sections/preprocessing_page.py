"""Data Preprocessing: missing data, label / one-hot encoding, StandardScaler and MinMaxScaler."""
import pandas as pd
import plotly.express as px
import streamlit as st

from .. import cleaning as cl
from .. import preprocessing as pp
from ..config import GREEN
from ..state import commit, get_groups
from ..ui import guarded, kpi, section_header, show_df, show_plot


@guarded
def render(df, view, filters_active=False):
    section_header("Data Preprocessing")
    groups = get_groups()
    num, cat = groups["numeric"], groups["categorical"]
    if filters_active:
        st.info("Preprocessing always applies to the full dataset, not just the filtered rows.")

    n_missing = int(df.isna().sum().sum())
    non_numeric = [c for c in df.columns if c not in num and c not in groups["datetime"]]
    a, b, c = st.columns(3)
    with a:
        kpi("Missing cells left", f"{n_missing:,}", "step 1 clears these", GREEN)
    with b:
        kpi("Columns still text", len(non_numeric), "step 2 encodes these", GREEN)
    with c:
        kpi("Numeric columns", len(num), "step 3 can scale these", GREEN)

    tabs = st.tabs(["1 · Missing data", "2 · Encoding", "3 · Scaling"])

    with tabs[0]:
        table = cl.missing_table(df)
        if table.empty:
            st.success("No missing data - nothing to do here.")
        else:
            show_df(table, height=260)
            cols = st.multiselect("Columns to fill", list(table["Column"]), default=list(table["Column"]), key="w_pp_mv_cols")
            method = st.selectbox("Strategy", cl.MISSING_METHODS, key="w_pp_mv_method")
            const = st.text_input("Constant value", "0", key="w_pp_mv_const") if method == "Constant value" else None
            if st.button("Fill missing data", type="primary", disabled=not cols, key="w_pp_mv_apply"):
                try:
                    out, skipped, filled = cl.fill_missing(df, cols, method, const)
                except ValueError:
                    st.error("The constant must be a number for numeric columns.")
                    st.stop()
                commit(out, f"Preprocessing: filled {filled:,} missing cells ({method.split(' (')[0]})" + (f"; skipped {', '.join(skipped)}" if skipped else ""))

    with tabs[1]:
        if not cat:
            st.info("No categorical columns to encode.")
        else:
            kind = st.radio("Encoding", ["Label Encoding", "One-Hot Encoding"], horizontal=True, key="w_pp_enc_kind")
            cols = st.multiselect("Columns to encode", cat, key="w_pp_enc_cols")
            opts = {}
            if kind == "One-Hot Encoding":
                c1, c2 = st.columns(2)
                opts["drop_first"] = c1.checkbox("Drop first category (avoid redundancy)", key="w_pp_oh_first")
                opts["max_cat"] = c2.slider("Max categories per column (rest become 'Other')", 2, 100, 30, key="w_pp_oh_max")
                new_cols = sum(min(df[c].nunique(), opts["max_cat"] + 1) for c in cols)
                st.caption(f"This will replace {len(cols)} columns with about {new_cols} new 0/1 columns.")
            else:
                st.caption("Each category becomes an integer (alphabetical order). Missing values stay missing.")
            if st.button("Apply encoding", type="primary", disabled=not cols, key="w_pp_enc_apply"):
                if kind == "Label Encoding":
                    out, maps = pp.label_encode(df, cols)
                    st.session_state["_label_maps"] = maps
                    commit(out, f"Label-encoded {len(cols)} columns: {', '.join(cols)}")
                else:
                    out, notes = pp.one_hot_encode(df, cols, opts["drop_first"], opts["max_cat"])
                    commit(out, f"One-hot encoded {len(cols)} columns -> {out.shape[1] - df.shape[1] + len(cols)} new columns" + (f" ({'; '.join(notes)})" if notes else ""))
        maps = st.session_state.get("_label_maps")
        if maps:
            with st.expander("Label-encoding mappings from your last run"):
                for col, mapping in maps.items():
                    st.markdown(f"**{col}**")
                    show_df(pd.DataFrame({"Category": list(mapping), "Code": list(mapping.values())}).head(100), height=200)

    with tabs[2]:
        if not num:
            st.info("No numeric columns to scale.")
        else:
            method = st.radio("Scaler", ["StandardScaler", "MinMaxScaler"], horizontal=True, key="w_pp_sc_method")
            cols = st.multiselect("Numeric columns to scale", num, key="w_pp_sc_cols")
            rng = (0.0, 1.0)
            if method == "MinMaxScaler":
                c1, c2 = st.columns(2)
                lo = c1.number_input("Range minimum", value=0.0, key="w_pp_sc_lo")
                hi = c2.number_input("Range maximum", value=1.0, key="w_pp_sc_hi")
                rng = (lo, hi)
            st.caption("StandardScaler: mean 0 and standard deviation 1. MinMaxScaler: squeezes values into the chosen range.")
            if cols and rng[0] < rng[1]:
                after = pp.scale(df, cols, method, rng)
                stats = pd.DataFrame({
                    "Column": cols,
                    "Mean before": [pd.to_numeric(df[c], errors="coerce").mean() for c in cols],
                    "Std before": [pd.to_numeric(df[c], errors="coerce").std() for c in cols],
                    "Mean after": [after[c].mean() for c in cols], "Std after": [after[c].std() for c in cols],
                    "Min after": [after[c].min() for c in cols], "Max after": [after[c].max() for c in cols],
                })
                st.markdown("**Preview (nothing is saved until you apply)**")
                show_df(stats.round(3))
                col = st.selectbox("Compare distribution of", cols, key="w_pp_sc_cmp")
                long = pd.concat([pd.DataFrame({"value": pd.to_numeric(df[col], errors="coerce"), "When": "Before"}),
                                  pd.DataFrame({"value": after[col], "When": "After"})]).dropna()
                if len(long) > 60000:
                    long = long.sample(60000, random_state=0)
                fig = px.histogram(long, x="value", color="When", facet_col="When", nbins=40, title=f"{col}: before vs after scaling")
                fig.update_xaxes(matches=None)
                fig.update_layout(showlegend=False)
                show_plot(fig)
            if st.button(f"Apply {method}", type="primary", disabled=not cols or rng[0] >= rng[1], key="w_pp_sc_apply"):
                commit(pp.scale(df, cols, method, rng), f"{method} applied to {len(cols)} columns" + (f" (range {rng[0]:g} to {rng[1]:g})" if method == "MinMaxScaler" else ""))
