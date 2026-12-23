"""Data Cleaning: quick clean, missing values, duplicates, data types, IQR outliers, columns & text."""
import plotly.express as px
import streamlit as st

from .. import cleaning as cl
from .. import typing_utils as tu
from ..config import AMBER
from ..state import commit, get_groups, reset, undo
from ..ui import guarded, kpi, section_header, show_df, show_plot
from ..viz import box


@guarded
def render(df, view, filters_active=False):
    section_header("Data Cleaning")
    groups = get_groups()
    if filters_active:
        st.info("Cleaning always applies to the full dataset, not just the filtered rows.")
    tabs = st.tabs(["Quick Clean", "Missing Values", "Duplicates", "Data Types", "Outliers (IQR)", "Columns & Text", "History"])

    # ---- Quick clean: pick operations, run them together ------------------------------
    with tabs[0]:
        st.write("Tick the operations you want. They run together in a safe order and can be undone.")
        c1, c2 = st.columns(2)
        ops = {}
        with c1:
            ops["trim"] = st.checkbox("Trim spaces in text columns (empty strings become missing)", True, key="w_q_trim")
            ops["types"] = st.checkbox("Fix wrongly typed columns (numbers, dates, yes/no stored as text)", False, key="w_q_types")
            ops["dups"] = st.checkbox("Remove duplicate rows", True, key="w_q_dups")
            ops["const"] = st.checkbox("Drop constant columns (one value only)", False, key="w_q_const")
        with c2:
            ops["highmiss"] = st.checkbox("Drop columns with too many missing values", False, key="w_q_hm")
            thr = st.slider("Drop columns with more than this % missing", 10, 95, 50, key="w_q_thr", disabled=not ops["highmiss"])
            ops["fill"] = st.checkbox("Fill remaining missing values (median for numbers, mode for text)", True, key="w_q_fill")
            ops["outliers"] = st.checkbox("Handle IQR outliers", False, key="w_q_out")
            oa = st.selectbox("Outlier action", cl.OUTLIER_ACTIONS, index=1, key="w_q_oa", disabled=not ops["outliers"])
            ok = st.slider("IQR multiplier", 0.5, 5.0, 1.5, 0.1, key="w_q_ok", disabled=not ops["outliers"])
        if st.button("Run selected operations", type="primary", disabled=not any(ops.values()), key="w_q_run"):
            out, msgs = cl.quick_clean(df, ops, thr, oa, ok)
            commit(out, "Quick clean: " + "; ".join(msgs))

    # ---- Missing values ----------------------------------------------------------------
    with tabs[1]:
        table = cl.missing_table(df)
        a, b, c = st.columns(3)
        with a:
            kpi("Columns with missing", len(table), color=AMBER)
        with b:
            kpi("Missing cells", f"{int(df.isna().sum().sum()):,}", color=AMBER)
        with c:
            kpi("Rows with any missing", f"{int(df.isna().any(axis=1).sum()):,}", color=AMBER)
        if table.empty:
            st.success("No missing values detected.")
        else:
            left, right = st.columns([1, 1])
            with left:
                show_df(table, height=340)
            with right:
                fig = px.bar(table.head(25), x="Missing %", y="Column", orientation="h", title="Missing values (%)")
                fig.update_yaxes(autorange="reversed")
                show_plot(fig)
            st.markdown("#### Handle missing values")
            st.caption("Apply a different strategy to different columns by running this several times.")
            scope = st.radio("Apply to", ["Selected columns", "All columns with missing values"], horizontal=True, key="w_mv_scope")
            cols = st.multiselect("Columns", list(table["Column"]), key="w_mv_cols") if scope == "Selected columns" else list(table["Column"])
            method = st.selectbox("Strategy", cl.MISSING_METHODS + ["Drop rows with missing values", "Drop the columns"], key="w_mv_method")
            const = st.text_input("Constant value", "Unknown", key="w_mv_const") if method == "Constant value" else None
            if st.button("Apply strategy", type="primary", disabled=not cols, key="w_mv_apply"):
                if method == "Drop rows with missing values":
                    out = cl.drop_missing_rows(df, cols)
                    commit(out, f"Dropped {len(df) - len(out):,} rows with missing values in {len(cols)} columns")
                elif method == "Drop the columns":
                    commit(df.drop(columns=cols), f"Dropped {len(cols)} columns with missing values")
                else:
                    try:
                        out, skipped, filled = cl.fill_missing(df, cols, method, const)
                    except ValueError:
                        st.error("The constant must be a number for numeric columns.")
                        st.stop()
                    msg = f"Filled {filled:,} missing cells ({method.split(' (')[0]}) in {len(cols)} columns"
                    commit(out, msg + (f"; skipped: {', '.join(skipped)}" if skipped else ""))

    # ---- Duplicates -----------------------------------------------------------------------
    with tabs[2]:
        subset = st.multiselect("Check duplicates using these columns (empty = all columns)", list(df.columns), key="w_dup_cols")
        n_dup = cl.count_duplicates(df, subset)
        a, b = st.columns(2)
        with a:
            kpi("Duplicate rows", f"{n_dup:,}", "extra copies that would be removed", AMBER)
        with b:
            kpi("Share of dataset", f"{n_dup / max(len(df), 1) * 100:.2f}%", color=AMBER)
        if n_dup:
            with st.expander("Preview duplicated rows"):
                show_df(cl.duplicate_rows(df, subset), hide_index=False)
        keep = st.radio("Which copy to keep", ["first", "last", "none"], horizontal=True, key="w_dup_keep",
                        format_func=lambda v: {"first": "Keep first", "last": "Keep last", "none": "Remove all copies"}[v])
        if st.button("Remove duplicates", type="primary", disabled=n_dup == 0, key="w_dup_apply"):
            out = cl.drop_duplicates(df, subset, keep)
            commit(out, f"Removed {len(df) - len(out):,} duplicate rows")

    # ---- Data types ----------------------------------------------------------------------
    with tabs[3]:
        st.markdown("#### Automatic type detection")
        sug = tu.suggest_conversions(df)
        if sug.empty:
            st.success("Every column already has a sensible type.")
        else:
            show_df(sug)
            st.caption("Values that cannot be converted become missing; the change log shows how many.")
            if st.button("Apply all suggestions", type="primary", key="w_dt_all"):
                out, lost = df, 0
                targets = {"numeric": "Numeric (float)", "boolean": "Boolean", "datetime": "Datetime"}
                for _, r in sug.iterrows():
                    out, n = cl.convert_dtype(out, r["Column"], targets[r["Suggested type"]])
                    lost += max(n, 0)
                commit(out, f"Converted {len(sug)} columns to their detected types ({lost:,} values became missing)")
        st.markdown("#### Convert a column manually")
        c1, c2, c3 = st.columns([2, 2, 1])
        col = c1.selectbox("Column", list(df.columns), key="w_dt_col")
        target = c2.selectbox("Convert to", cl.DTYPE_TARGETS, key="w_dt_target")
        c3.markdown("<div style='height:1.9rem'></div>", unsafe_allow_html=True)
        if c3.button("Convert", key="w_dt_apply"):
            out, lost = cl.convert_dtype(df, col, target)
            commit(out, f"Converted {col} to {target}" + (f" ({lost:,} values became missing)" if lost > 0 else ""))
        st.caption(f"Current dtype of {col}: {df[col].dtype}")

    # ---- Outliers --------------------------------------------------------------------------
    with tabs[4]:
        num = groups["numeric"]
        if not num:
            st.info("This dataset has no numeric columns.")
        else:
            c1, c2 = st.columns([3, 1])
            cols = c1.multiselect("Numeric columns to check", num, default=num[:10], key="w_out_cols")
            k = c2.slider("IQR multiplier", 0.5, 5.0, 1.5, 0.1, key="w_out_k")
            st.caption("Outlier = value below Q1 - k x IQR or above Q3 + k x IQR, where IQR = Q3 - Q1.")
            table = cl.iqr_table(df, cols, k)
            if not table.empty:
                show_df(table.round(3))
                pick = st.selectbox("Box plot of", table["Column"], key="w_out_plot")
                fig, _ = box(df, pick)
                show_plot(fig)
                action = st.radio("What to do with outliers", cl.OUTLIER_ACTIONS, horizontal=True, key="w_out_action")
                total = int(table["Outliers"].sum())
                if st.button(f"Apply to {len(cols)} columns ({total:,} outlier values)", type="primary", disabled=total == 0, key="w_out_apply"):
                    out, found, removed = cl.handle_outliers(df, cols, k, action)
                    commit(out, f"IQR outliers (k={k}): {action.lower()} - {found:,} values in {len(cols)} columns, {removed:,} rows removed")

    # ---- Columns & text ---------------------------------------------------------------------
    with tabs[5]:
        st.markdown("#### Drop columns")
        drop = st.multiselect("Columns to drop", list(df.columns), key="w_col_drop")
        const = cl.constant_columns(df)
        if const:
            st.caption(f"Constant columns you may want to drop: {', '.join(const[:15])}")
        if st.button("Drop selected columns", disabled=not drop, key="w_col_drop_btn"):
            commit(df.drop(columns=drop), f"Dropped columns: {', '.join(drop)}")

        st.markdown("#### Clean text")
        txt = cl.text_columns(df)
        if txt:
            c1, c2, c3 = st.columns([3, 1, 1])
            cols = c1.multiselect("Text columns", txt, key="w_txt_cols")
            case = c2.selectbox("Letter case", ["keep", "lower", "upper", "title"], key="w_txt_case")
            c3.markdown("<div style='height:1.9rem'></div>", unsafe_allow_html=True)
            if c3.button("Clean text", disabled=not cols, key="w_txt_btn"):
                commit(cl.clean_text(df, cols, True, case), f"Cleaned text in {len(cols)} columns (trim, case={case})")
        else:
            st.caption("No text columns.")

        st.markdown("#### Replace values or set them to missing")
        col = st.selectbox("Column", list(df.columns), key="w_rep_col")
        options = df[col].value_counts().head(300).index.tolist()
        picked = st.multiselect("Values to change (top 300 most frequent)", options, key="w_rep_vals")
        to_missing = st.checkbox("Set them to missing instead of replacing", key="w_rep_missing")
        new = None if to_missing else st.text_input("Replace with", key="w_rep_new")
        if st.button("Apply change", disabled=not picked or (not to_missing and not new), key="w_rep_btn"):
            out, n = cl.replace_values(df, col, picked, new)
            commit(out, f"In {col}: {n:,} cells {'set to missing' if to_missing else f'replaced with {new!r}'}")

    # ---- History -------------------------------------------------------------------------------
    with tabs[6]:
        st.write(f"Original: **{st.session_state.raw_df.shape[0]:,} × {st.session_state.raw_df.shape[1]}** → "
                 f"Now: **{df.shape[0]:,} × {df.shape[1]}**")
        b1, b2, _ = st.columns([1, 1, 3])
        b1.button("Undo last step", on_click=undo, disabled=not st.session_state.history, key="w_hist_undo")
        b2.button("Reset to original", on_click=reset, disabled=not st.session_state.log, key="w_hist_reset")
        if st.session_state.log:
            for i, entry in enumerate(st.session_state.log, 1):
                st.markdown(f"{i}. {entry}")
        else:
            st.caption("No changes yet - every cleaning or preprocessing step will be listed here.")
