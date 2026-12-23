"""Dataset profiling: df.info(), column summary table and the automatic data-quality report."""
import io

import numpy as np
import pandas as pd

from . import typing_utils as tu
from .cleaning import count_duplicates, iqr_table

SEVERITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def info_text(df: pd.DataFrame) -> str:
    buf = io.StringIO()
    df.info(buf=buf)
    return buf.getvalue()


def safe_nunique(df: pd.DataFrame) -> pd.Series:
    try:
        return df.nunique(dropna=True)
    except TypeError:  # unhashable cells (lists / dicts)
        return pd.Series({c: df[c].astype(str).nunique() for c in df.columns})


def column_summary(df: pd.DataFrame, types: dict) -> pd.DataFrame:
    n = max(len(df), 1)
    miss, nun = df.isna().sum(), safe_nunique(df)
    examples = []
    for c in df.columns:
        v = df[c].dropna()
        examples.append(str(v.iloc[0])[:40] if len(v) else "")
    return pd.DataFrame({
        "Column": df.columns,
        "Dtype": [str(t) for t in df.dtypes],
        "Detected type": [types.get(c, "") for c in df.columns],
        "Non-null": (n - miss.values) if len(df) else 0,
        "Missing": miss.values,
        "Missing %": (miss.values / n * 100).round(2),
        "Unique": nun.values,
        "Unique %": (nun.values / n * 100).round(2),
        "Example": examples,
    })


def rating(score: float) -> str:
    return "Excellent" if score >= 85 else "Good" if score >= 70 else "Fair" if score >= 50 else "Poor"


def quality_report(df: pd.DataFrame, groups: dict) -> dict:
    """Automatic data-quality report: list of issues plus a 0-100 score."""
    n_rows, n_cols = df.shape
    issues = []

    def add(sev, col, issue, detail, fix):
        issues.append({"Severity": sev, "Column": col, "Issue": issue, "Details": detail, "Suggested fix": fix})

    miss = df.isna().sum()
    for c, k in miss[miss > 0].items():
        pct = k / n_rows * 100
        add("High" if pct >= 40 else "Medium" if pct >= 10 else "Low", c, "Missing values",
            f"{k:,} missing ({pct:.1f}%)", "Impute with mean/median/mode, or drop the column if it is mostly empty")

    dup = count_duplicates(df)
    if dup:
        add("High" if dup / n_rows > 0.05 else "Medium", "(all columns)", "Duplicate rows",
            f"{dup:,} duplicated rows ({dup / n_rows * 100:.2f}%)", "Remove duplicates in Data Cleaning")

    nun = safe_nunique(df)
    for c in df.columns:
        if n_rows > 1 and nun[c] <= 1:
            add("Medium", c, "Constant column", "Only one distinct value", "Drop it - it carries no information")
    for c in groups["text"]:
        add("Low", c, "Identifier / free-text column", f"{nun[c]:,} distinct values", "Exclude from modelling and encoding")
    for c in groups["categorical"]:
        if nun[c] > 50:
            add("Low", c, "High cardinality", f"{nun[c]:,} distinct values", "Group rare categories; avoid one-hot encoding")

    for _, r in tu.suggest_conversions(df).iterrows():
        add("Medium", r["Column"], "Wrong data type",
            f"Looks {r['Suggested type']} ({r['Confidence %']}%) but is stored as {r['Current dtype']}",
            "Convert in Data Cleaning > Data Types")

    for c in groups["categorical"]:
        if not (df[c].dtype == object or pd.api.types.is_string_dtype(df[c])):
            continue
        v = df[c].dropna().astype(str)
        if v.empty:
            continue
        v = v.sample(min(len(v), 5000), random_state=0)
        if (v != v.str.strip()).any():
            add("Low", c, "Leading / trailing spaces", "Found in a sample of values", "Trim text in Data Cleaning")
        elif 1 < v.nunique() < 100 and v.str.lower().nunique() < v.nunique():
            add("Low", c, "Inconsistent casing", "Same label written in different cases", "Standardise case or merge values")

    if groups["numeric"]:
        table = iqr_table(df, groups["numeric"], 1.5)
        for _, r in table[table["Outliers"] > 0].iterrows():
            p = r["Outliers %"]
            add("High" if p >= 10 else "Medium" if p >= 2 else "Low", r["Column"], "Outliers (IQR rule)",
                f"{int(r['Outliers']):,} values ({p}%) outside [{r['Lower bound']:.3g}, {r['Upper bound']:.3g}]",
                "Review, then cap, remove or set to missing")
        skew = df[groups["numeric"]].apply(pd.to_numeric, errors="coerce").skew()
        for c, v in skew.items():
            if abs(v) > 1.5:
                add("Low", c, "Highly skewed distribution", f"Skewness = {v:.2f}", "Prefer median imputation; consider a log transform")
        if 2 <= len(groups["numeric"]) <= 60:
            corr = df[groups["numeric"]].apply(pd.to_numeric, errors="coerce").corr().abs()
            upper = corr.where(np.triu(np.ones(corr.shape, bool), 1)).stack()
            for (a, b), v in upper[upper > 0.95].items():
                add("Low", f"{a} / {b}", "Highly correlated pair", f"|r| = {v:.3f}", "Keep one of the two for modelling")

    n_cells = max(n_rows * n_cols, 1)
    miss_pct = float(miss.sum()) / n_cells * 100
    dup_pct = dup / max(n_rows, 1) * 100
    counts = pd.Series([i["Severity"] for i in issues], dtype=object).value_counts()
    score = 100 - min(35, miss_pct * 1.5) - min(15, dup_pct * 3) - min(25, counts.get("High", 0) * 5) \
        - min(15, counts.get("Medium", 0) * 1.5) - min(5, counts.get("Low", 0) * 0.2)
    score = round(max(0.0, score), 1)
    table = pd.DataFrame(issues, columns=["Severity", "Column", "Issue", "Details", "Suggested fix"])
    if not table.empty:
        table = table.sort_values("Severity", key=lambda s: s.map(SEVERITY_ORDER), kind="stable").reset_index(drop=True)
    return {"score": score, "rating": rating(score), "issues": table, "missing_pct": miss_pct,
            "duplicates": dup, "counts": {k: int(counts.get(k, 0)) for k in SEVERITY_ORDER}}
