"""Advanced interactive filtering (sidebar). Filters change the *view*, never the working dataset."""
import numpy as np
import pandas as pd
import streamlit as st


def _reset_filters() -> None:
    for key in [k for k in st.session_state if str(k).startswith("flt_")]:
        del st.session_state[key]


def apply_filters(df: pd.DataFrame, groups: dict):
    """Render filter widgets and return (view, notes). `view is df` when no filter is active."""
    notes = []
    mask = pd.Series(True, index=df.index)
    with st.sidebar.expander("🎛️ Interactive filters"):
        cols = st.multiselect("Filter by columns", list(df.columns), key="flt_cols")
        keep_na = st.checkbox("Keep rows with missing values", key="flt_keepna")
        for c in cols:
            s, kind = df[c], groups["types"].get(c)
            if kind == "numeric":
                lo, hi = s.min(), s.max()
                if pd.isna(lo) or not np.isfinite(float(lo)) or lo == hi:
                    st.caption(f"`{c}` has no range to filter.")
                    continue
                if pd.api.types.is_integer_dtype(s):
                    lo, hi, step = int(lo), int(hi), 1
                else:
                    lo, hi = float(lo), float(hi)
                    step = (hi - lo) / 200
                a, b = st.slider(c, lo, hi, (lo, hi), step=step, key=f"flt_num_{c}")
                if (a, b) != (lo, hi):
                    m = s.between(a, b).fillna(False).astype(bool)
                    mask &= (m | s.isna()) if keep_na else m
                    notes.append(f"{c} in [{a:g}, {b:g}]")
            elif kind == "datetime":
                lo, hi = s.min().date(), s.max().date()
                val = st.date_input(c, (lo, hi), min_value=lo, max_value=hi, key=f"flt_dt_{c}")
                if isinstance(val, (tuple, list)) and len(val) == 2 and tuple(val) != (lo, hi):
                    m = s.between(pd.Timestamp(val[0]), pd.Timestamp(val[1]) + pd.Timedelta(days=1)).fillna(False)
                    mask &= (m | s.isna()) if keep_na else m
                    notes.append(f"{c} between {val[0]} and {val[1]}")
            elif kind in ("categorical", "boolean") and s.nunique() <= 300:
                options = list(s.dropna().astype(str).value_counts().index)
                chosen = st.multiselect(c, options, key=f"flt_cat_{c}")
                if chosen:
                    m = s.astype(str).isin(chosen)
                    mask &= (m | s.isna()) if keep_na else m
                    notes.append(f"{c} in {len(chosen)} selected values")
            else:
                text = st.text_input(f"{c} contains", key=f"flt_txt_{c}")
                if text:
                    m = s.astype(str).str.contains(text, case=False, regex=False, na=False)
                    mask &= (m | s.isna()) if keep_na else m
                    notes.append(f"{c} contains '{text}'")
        if notes:
            st.caption(f"Showing {int(mask.sum()):,} of {len(df):,} rows")
        st.button("Reset filters", key="flt_reset", on_click=_reset_filters)
    return (df[mask] if notes else df), notes
