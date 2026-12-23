"""Pure data-cleaning functions. Every function returns a NEW DataFrame (inputs are never mutated)."""
import warnings

import numpy as np
import pandas as pd

MISSING_METHODS = [
    "Smart (median for numbers, mode for text)", "Mean", "Median", "Mode",
    "Constant value", "Forward fill", "Backward fill", "Interpolate",
]
DTYPE_TARGETS = ["Numeric (float)", "Integer", "Text", "Category", "Datetime", "Boolean"]
OUTLIER_ACTIONS = ["Remove rows", "Cap (winsorize) to bounds", "Set to missing"]
_BOOL_MAP = {"true": True, "yes": True, "y": True, "t": True, "1": True,
             "false": False, "no": False, "n": False, "f": False, "0": False}


def _is_num(s: pd.Series) -> bool:
    return pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)


def _float(s: pd.Series) -> pd.Series:
    return s.astype("float64")


def text_columns(df: pd.DataFrame) -> list:
    return list(df.select_dtypes(include=["object", "string"]).columns)


# --- Missing values -------------------------------------------------------------
def missing_table(df: pd.DataFrame) -> pd.DataFrame:
    miss = df.isna().sum()
    miss = miss[miss > 0].sort_values(ascending=False)
    return pd.DataFrame({
        "Column": miss.index, "Missing": miss.values,
        "Missing %": (miss.values / max(len(df), 1) * 100).round(2),
        "Dtype": [str(df[c].dtype) for c in miss.index],
    })


def fill_missing(df, cols, method, const=None):
    """Fill NaNs column by column. Returns (new_df, skipped_notes, cells_filled)."""
    out, skipped, filled = df.copy(), [], 0
    for c in cols:
        s = out[c]
        before = int(s.isna().sum())
        if before == 0:
            continue
        num = _is_num(s)
        m = ("Median" if num else "Mode") if method.startswith("Smart") else method
        try:
            if m in ("Mean", "Median", "Interpolate") and not num:
                skipped.append(f"{c} (not numeric)")
                continue
            if m == "Mean":
                out[c] = _float(s).fillna(s.mean())
            elif m == "Median":
                out[c] = _float(s).fillna(s.median())
            elif m == "Mode":
                mode = s.mode(dropna=True)
                if len(mode):
                    out[c] = s.astype(object).fillna(mode.iloc[0]) if str(s.dtype) == "category" else s.fillna(mode.iloc[0])
            elif m == "Constant value":
                out[c] = _float(s).fillna(float(const)) if num else s.astype(object).fillna(const)
            elif m == "Forward fill":
                out[c] = s.ffill()
            elif m == "Backward fill":
                out[c] = s.bfill()
            elif m == "Interpolate":
                out[c] = _float(s).interpolate(limit_direction="both")
        except (ValueError, TypeError) as exc:
            skipped.append(f"{c} ({exc})")
            continue
        filled += before - int(out[c].isna().sum())
    return out, skipped, filled


def drop_missing_rows(df, cols, how="any"):
    return df.dropna(subset=cols, how=how).reset_index(drop=True)


def drop_missing_columns(df, threshold_pct):
    drop = [c for c in df.columns if df[c].isna().mean() * 100 > threshold_pct]
    return df.drop(columns=drop), drop


# --- Duplicates -------------------------------------------------------------------
def count_duplicates(df, subset=None) -> int:
    try:
        return int(df.duplicated(subset=subset or None).sum())
    except TypeError:
        return int(df.astype(str).duplicated(subset=subset or None).sum())


def duplicate_rows(df, subset=None, limit=200):
    mask = df.duplicated(subset=subset or None, keep=False)
    rows = df[mask]
    sort_cols = subset or [df.columns[0]]
    try:
        rows = rows.sort_values(sort_cols)
    except TypeError:
        pass
    return rows.head(limit)


def drop_duplicates(df, subset=None, keep="first"):
    keep = False if keep == "none" else keep
    return df.drop_duplicates(subset=subset or None, keep=keep).reset_index(drop=True)


# --- Data types -------------------------------------------------------------------
def convert_dtype(df, col, target):
    """Convert one column. Returns (new_df, number_of_values_that_became_missing)."""
    out, s = df.copy(), df[col]
    before = int(s.isna().sum())
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if target == "Numeric (float)":
            out[col] = pd.to_numeric(s, errors="coerce")
        elif target == "Integer":
            num = pd.to_numeric(s, errors="coerce").replace([np.inf, -np.inf], np.nan)
            out[col] = num.round().astype("Int64")
        elif target == "Text":
            out[col] = s.astype("string").astype(object).where(s.notna(), np.nan)
        elif target == "Category":
            out[col] = s.astype("category")
        elif target == "Datetime":
            out[col] = pd.to_datetime(s, errors="coerce")
        elif target == "Boolean":
            mapped = s.astype("string").str.strip().str.lower().map(_BOOL_MAP)
            out[col] = mapped.astype("boolean")
        else:
            raise ValueError(f"Unknown target type: {target}")
    return out, int(out[col].isna().sum()) - before


# --- Outliers (IQR) ---------------------------------------------------------------
def iqr_table(df, cols, k=1.5) -> pd.DataFrame:
    rows = []
    for c in cols:
        s = pd.to_numeric(df[c], errors="coerce").dropna()
        if s.empty:
            continue
        q1, q3 = s.quantile(0.25), s.quantile(0.75)
        iqr = q3 - q1
        lo, hi = q1 - k * iqr, q3 + k * iqr
        n_out = int(((s < lo) | (s > hi)).sum()) if iqr > 0 else 0  # IQR = 0 -> rule is meaningless
        rows.append({"Column": c, "Q1": q1, "Q3": q3, "IQR": iqr, "Lower bound": lo, "Upper bound": hi,
                     "Min": s.min(), "Max": s.max(), "Outliers": n_out,
                     "Outliers %": round(n_out / len(s) * 100, 2)})
    return pd.DataFrame(rows)


def handle_outliers(df, cols, k, action):
    """Apply an action to IQR outliers. Returns (new_df, outlier_values_found, rows_removed)."""
    out, table = df.copy(), iqr_table(df, cols, k)
    if table.empty:
        return out, 0, 0
    table = table.set_index("Column")
    drop_mask, found = pd.Series(False, index=out.index), 0
    for c, r in table.iterrows():
        if r["Outliers"] == 0:
            continue
        s = _float(out[c])
        mask = ((s < r["Lower bound"]) | (s > r["Upper bound"])).fillna(False).astype(bool)
        found += int(mask.sum())
        if action == "Remove rows":
            drop_mask |= mask
        elif action.startswith("Cap"):
            out[c] = s.clip(r["Lower bound"], r["Upper bound"])
        else:
            s[mask] = np.nan
            out[c] = s
    removed = int(drop_mask.sum())
    if action == "Remove rows":
        out = out.loc[~drop_mask].reset_index(drop=True)
    return out, found, removed


# --- Text / values / columns ---------------------------------------------------------
def clean_text(df, cols, strip=True, case="keep"):
    out = df.copy()
    for c in cols:
        s = out[c].astype("string")
        if strip:
            s = s.str.strip()
        if case == "lower":
            s = s.str.lower()
        elif case == "upper":
            s = s.str.upper()
        elif case == "title":
            s = s.str.title()
        s = s.replace("", pd.NA)
        out[c] = s.astype(object).where(s.notna(), np.nan)
    return out


def replace_values(df, col, old_values, new_value=None):
    """Replace values with new_value, or set them to missing when new_value is None."""
    out = df.copy()
    s = out[col]
    if new_value is None:
        if _is_num(s):
            s = _float(s)
        out[col] = s.mask(s.isin(old_values), np.nan)
    else:
        out[col] = s.astype(object).where(~s.isin(old_values), new_value)
    return out, int(df[col].isin(old_values).sum())


def constant_columns(df):
    return [c for c in df.columns if df[c].nunique(dropna=True) <= 1]


def quick_clean(df, ops, missing_threshold=50, outlier_action="Cap (winsorize) to bounds", k=1.5):
    """Run the operations ticked in the Quick Clean panel, in a safe order. Returns (df, messages)."""
    from .typing_utils import column_groups, suggest_conversions

    out, msgs = df, []
    if ops.get("trim"):
        cols = text_columns(out)
        out = clean_text(out, cols, strip=True)
        msgs.append(f"trimmed text in {len(cols)} columns")
    if ops.get("types"):
        sug = suggest_conversions(out)
        targets = {"numeric": "Numeric (float)", "boolean": "Boolean", "datetime": "Datetime"}
        for _, r in sug.iterrows():
            out, _lost = convert_dtype(out, r["Column"], targets[r["Suggested type"]])
        msgs.append(f"converted {len(sug)} columns to the detected type")
    if ops.get("dups"):
        n = count_duplicates(out)
        out = drop_duplicates(out)
        msgs.append(f"removed {n:,} duplicate rows")
    if ops.get("const"):
        cols = constant_columns(out)
        out = out.drop(columns=cols)
        msgs.append(f"dropped {len(cols)} constant columns")
    if ops.get("highmiss"):
        out, dropped = drop_missing_columns(out, missing_threshold)
        msgs.append(f"dropped {len(dropped)} columns with >{missing_threshold}% missing")
    if ops.get("fill"):
        cols = [c for c in out.columns if out[c].isna().any()]
        out, _skipped, filled = fill_missing(out, cols, MISSING_METHODS[0])
        msgs.append(f"filled {filled:,} missing cells")
    if ops.get("outliers"):
        num = column_groups(out)["numeric"]
        out, found, removed = handle_outliers(out, num, k, outlier_action)
        msgs.append(f"IQR outliers ({outlier_action.lower()}): {found:,} values, {removed:,} rows removed")
    return out, msgs
