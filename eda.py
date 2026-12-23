"""Exploratory data analysis: statistics, frequencies, group-by, correlations and relationships."""
import numpy as np
import pandas as pd
from scipy import stats


def numeric_stats(df, cols) -> pd.DataFrame:
    rows = []
    for c in cols:
        s = pd.to_numeric(df[c], errors="coerce")
        v = s.dropna()
        mode = v.mode()
        rows.append({
            "Column": c, "Count": len(v), "Missing": int(s.isna().sum()), "Mean": v.mean(), "Median": v.median(),
            "Mode": mode.iloc[0] if len(mode) else np.nan, "Std": v.std(), "Variance": v.var(),
            "Min": v.min(), "Q1": v.quantile(.25), "Q3": v.quantile(.75), "Max": v.max(),
            "Range": v.max() - v.min() if len(v) else np.nan, "Skewness": v.skew(), "Kurtosis": v.kurt(),
        })
    return pd.DataFrame(rows)


def categorical_stats(df, cols) -> pd.DataFrame:
    rows = []
    for c in cols:
        v = df[c].dropna()
        top = v.astype(str).value_counts().head(1)
        rows.append({
            "Column": c, "Count": len(v), "Missing": int(df[c].isna().sum()), "Unique": int(v.nunique()),
            "Mode": top.index[0] if len(top) else "", "Mode frequency": int(top.iloc[0]) if len(top) else 0,
            "Mode %": round(top.iloc[0] / len(v) * 100, 2) if len(top) else 0,
        })
    return pd.DataFrame(rows)


def detect_multivalue(s: pd.Series, sep: str = ";") -> bool:
    """True when many cells hold several answers joined by a separator (e.g. survey multi-select)."""
    if pd.api.types.is_numeric_dtype(s) or pd.api.types.is_datetime64_any_dtype(s):
        return False
    v = s.dropna().astype(str)
    if v.empty:
        return False
    v = v.sample(min(len(v), 3000), random_state=0)
    return bool(v.str.contains(sep, regex=False).mean() > 0.10)


def split_values(s: pd.Series, sep: str) -> pd.Series:
    out = s.dropna().astype(str).str.split(sep).explode().str.strip()
    return out[out != ""]


def frequency_table(s: pd.Series, top=None, sep=None, bins=None) -> pd.DataFrame:
    if bins and pd.api.types.is_numeric_dtype(s):
        counts = pd.cut(s, bins=bins).value_counts(sort=False)
        tbl = pd.DataFrame({"Value": counts.index.astype(str), "Count": counts.values})
    else:
        x = split_values(s, sep) if sep else s.dropna()
        counts = x.value_counts()
        tbl = pd.DataFrame({"Value": counts.index.astype(str), "Count": counts.values})
    total = max(tbl["Count"].sum(), 1)
    tbl["Percent"] = (tbl["Count"] / total * 100).round(2)
    tbl["Cumulative %"] = tbl["Percent"].cumsum().round(2)
    return tbl.head(top) if top else tbl


def groupby_agg(df, by, values, aggs) -> pd.DataFrame:
    grouped = df.groupby(by, dropna=True, observed=True)
    if not values:
        return grouped.size().reset_index(name="count")
    res = grouped[values].agg(aggs)
    res.columns = ["_".join(map(str, c)) for c in res.columns]
    return res.reset_index()


def correlation_matrix(df, cols, method="pearson") -> pd.DataFrame:
    return df[cols].apply(pd.to_numeric, errors="coerce").corr(method=method)


def top_pairs(corr: pd.DataFrame, n=15) -> pd.DataFrame:
    if corr.shape[0] < 2:
        return pd.DataFrame(columns=["Column A", "Column B", "Correlation", "Strength"])
    upper = corr.where(np.triu(np.ones(corr.shape, bool), 1)).stack().dropna().reset_index()
    upper.columns = ["Column A", "Column B", "Correlation"]
    upper["Strength"] = pd.cut(upper["Correlation"].abs(), [0, .1, .3, .5, .7, .9, 1.0001], include_lowest=True,
                               labels=["Negligible", "Weak", "Moderate", "Strong", "Very strong", "Near perfect"]).astype(str)
    order = upper["Correlation"].abs().sort_values(ascending=False).index
    return upper.loc[order].head(n).reset_index(drop=True).round({"Correlation": 4})


def _p_text(p: float) -> str:
    return "statistically significant (p < 0.05)" if p < 0.05 else "not statistically significant (p >= 0.05)"


def analyze_relationship(df, a, b, kind_a, kind_b) -> dict:
    """kind_* is 'num' or 'cat'. Returns {'kind', 'summary', 'table', 'notes', 'data'}."""
    if kind_a == "num" and kind_b == "num":
        d = df[[a, b]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(d) < 3 or d[a].nunique() < 2 or d[b].nunique() < 2:
            raise ValueError("Need at least 3 complete rows and non-constant columns")
        r, p = stats.pearsonr(d[a], d[b])
        rho, ps = stats.spearmanr(d[a], d[b])
        slope, intercept = np.polyfit(d[a], d[b], 1)
        summary = pd.DataFrame({"Measure": ["Rows used", "Pearson r", "Pearson p-value", "Spearman rho", "Spearman p-value",
                                            "R-squared", "Slope", "Intercept"],
                                "Value": [len(d), r, p, rho, ps, r ** 2, slope, intercept]})
        notes = [f"Pearson r = {r:.3f}: the linear relationship is {_p_text(p)}.",
                 f"Each +1 in {a} goes with {slope:+.3g} in {b} on average."]
        return {"kind": "num-num", "summary": summary, "table": None, "notes": notes, "data": d}

    if kind_a == "cat" and kind_b == "cat":
        x = df[[a, b]].dropna().astype(str)
        x = x[x[a].isin(x[a].value_counts().head(15).index) & x[b].isin(x[b].value_counts().head(15).index)]
        ct = pd.crosstab(x[a], x[b])
        if ct.shape[0] < 2 or ct.shape[1] < 2:
            raise ValueError("Both columns need at least two categories")
        chi2, p, dof, _ = stats.chi2_contingency(ct)
        n = ct.values.sum()
        v = float(np.sqrt(chi2 / (n * (min(ct.shape) - 1))))
        summary = pd.DataFrame({"Measure": ["Rows used", "Chi-square", "Degrees of freedom", "p-value", "Cramer's V"],
                                "Value": [n, chi2, dof, p, v]})
        notes = [f"The association is {_p_text(p)}.", f"Cramer's V = {v:.3f} (0 = no association, 1 = perfect)."]
        return {"kind": "cat-cat", "summary": summary, "table": ct, "notes": notes, "data": x}

    cat, num = (a, b) if kind_a == "cat" else (b, a)
    d = df[[cat, num]].copy()
    d[num] = pd.to_numeric(d[num], errors="coerce")
    d = d.dropna()
    d[cat] = d[cat].astype(str)
    d = d[d[cat].isin(d[cat].value_counts().head(20).index)]
    g = d.groupby(cat)[num].agg(["count", "mean", "median", "std", "min", "max"]).sort_values("count", ascending=False)
    arrays = [x.values for _, x in d.groupby(cat)[num] if len(x) >= 2]
    if len(arrays) < 2:
        raise ValueError("Need at least two groups with 2+ values")
    f, p = stats.f_oneway(*arrays)
    h, pk = stats.kruskal(*arrays)
    grand = d[num].mean()
    ssb = sum(len(x) * (x.mean() - grand) ** 2 for x in arrays)
    sst = ((d[num] - grand) ** 2).sum()
    eta = ssb / sst if sst else np.nan
    summary = pd.DataFrame({"Measure": ["Rows used", "Groups compared", "ANOVA F", "ANOVA p-value", "Kruskal-Wallis H",
                                        "Kruskal p-value", "Eta-squared (effect size)"],
                            "Value": [len(d), len(arrays), f, p, h, pk, eta]})
    notes = [f"Mean of {num} differs between {cat} groups: {_p_text(p)}.",
             f"{cat} explains about {eta * 100:.1f}% of the variance in {num}."]
    return {"kind": "cat-num", "summary": summary, "table": g.reset_index(), "notes": notes, "data": d, "cat": cat, "num": num}
