"""Automatic data-type detection: semantic column types and wrong-type suggestions."""
import numpy as np
import pandas as pd

from .config import TYPE_TEXT

BOOL_WORDS = {"true", "false", "yes", "no", "y", "n", "t", "f"}
DATE_RE = r"^\s*(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4})"


def semantic_type(s: pd.Series) -> str:
    """numeric | categorical | boolean | datetime | text / id."""
    if pd.api.types.is_bool_dtype(s):
        return "boolean"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "datetime"
    if pd.api.types.is_numeric_dtype(s):
        return "numeric"
    try:
        n_unique, n = s.nunique(dropna=True), int(s.notna().sum())
    except TypeError:
        return TYPE_TEXT
    if n and n_unique > 50 and n_unique / n > 0.9:
        return TYPE_TEXT
    return "categorical"


def column_groups(df: pd.DataFrame) -> dict:
    types = {c: semantic_type(df[c]) for c in df.columns}

    def pick(*kinds):
        return [c for c, t in types.items() if t in kinds]

    return {
        "types": types,
        "numeric": pick("numeric"),
        "categorical": pick("categorical", "boolean"),
        "datetime": pick("datetime"),
        "text": pick(TYPE_TEXT),
        "all": list(df.columns),
    }


def suggest_conversions(df: pd.DataFrame, sample_size: int = 2000) -> pd.DataFrame:
    """Columns stored as text that look numeric, boolean or datetime."""
    rows = []
    for col in df.columns:
        s = df[col]
        if pd.api.types.is_numeric_dtype(s) or pd.api.types.is_bool_dtype(s) or pd.api.types.is_datetime64_any_dtype(s):
            continue
        v = s.dropna()
        if v.empty:
            continue
        v = v.astype(str).str.strip()
        sample = v.sample(min(len(v), sample_size), random_state=0)
        numeric_share = pd.to_numeric(sample, errors="coerce").notna().mean()
        if numeric_share >= 0.9:
            target, conf = "numeric", numeric_share
        elif set(sample.str.lower().unique()) <= BOOL_WORDS:
            target, conf = "boolean", 1.0
        elif sample.str.match(DATE_RE).mean() >= 0.9:
            target, conf = "datetime", sample.str.match(DATE_RE).mean()
        else:
            continue
        rows.append({
            "Column": col, "Current dtype": str(s.dtype), "Suggested type": target,
            "Confidence %": round(conf * 100, 1), "Example": str(v.iloc[0])[:30],
        })
    return pd.DataFrame(rows, columns=["Column", "Current dtype", "Suggested type", "Confidence %", "Example"])
