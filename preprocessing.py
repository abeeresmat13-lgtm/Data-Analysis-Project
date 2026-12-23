"""Preprocessing: label encoding, one-hot encoding and feature scaling."""
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler, StandardScaler


def label_encode(df, cols):
    """Integer codes per category (alphabetical). Missing values stay missing. Returns (df, mappings)."""
    out, maps = df.copy(), {}
    for c in cols:
        cat = pd.Categorical(out[c].astype(object).where(out[c].notna(), np.nan))
        codes = pd.Series(cat.codes, index=out.index)
        out[c] = codes.where(codes >= 0).astype("Int64")
        maps[c] = {str(v): i for i, v in enumerate(cat.categories)}
    return out, maps


def one_hot_encode(df, cols, drop_first=False, max_categories=30):
    """One-hot encode; rare categories beyond `max_categories` are grouped into 'Other'."""
    out, notes = df.copy(), []
    for c in cols:
        s = out[c].astype(object).where(out[c].notna(), np.nan)
        top = s.value_counts().head(max_categories).index
        if s.nunique() > max_categories:
            s = s.where(s.isin(top) | s.isna(), "Other")
            notes.append(f"{c}: kept top {max_categories} categories, others grouped as 'Other'")
        out[c] = s
    return pd.get_dummies(out, columns=cols, drop_first=drop_first, dtype=int), notes


def scale(df, cols, method="StandardScaler", feature_range=(0.0, 1.0)):
    out = df.copy()
    scaler = StandardScaler() if method == "StandardScaler" else MinMaxScaler(feature_range=feature_range)
    values = out[cols].apply(pd.to_numeric, errors="coerce").astype("float64")
    values = values.replace([np.inf, -np.inf], np.nan)
    out[cols] = scaler.fit_transform(values)
    return out
