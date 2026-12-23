"""Reading CSV / TSV / Excel files into a tidy DataFrame."""
import csv
import io

import pandas as pd
import streamlit as st

EXCEL_EXT = (".xlsx", ".xlsm", ".xls")


@st.cache_data(show_spinner=False)
def list_sheets(data: bytes, name: str):
    return pd.ExcelFile(io.BytesIO(data)).sheet_names


def default_sheet(sheets):
    for s in sheets:
        if s.strip().lower() == "data":
            return s
    return sheets[0]


@st.cache_data(show_spinner="Reading file…")
def read_table(data: bytes, name: str, sheet=None) -> pd.DataFrame:
    if name.lower().endswith(EXCEL_EXT):
        df = pd.read_excel(io.BytesIO(data), sheet_name=sheet if sheet is not None else 0)
    else:
        df = _read_delimited(data, name.lower())
    return _tidy(df)


def _sniff(head: str, lower_name: str) -> str:
    try:
        return csv.Sniffer().sniff(head, delimiters=",;\t|").delimiter
    except csv.Error:
        return "\t" if lower_name.endswith((".tsv", ".tab")) else ","


def _read_delimited(data: bytes, lower_name: str) -> pd.DataFrame:
    for encoding in ("utf-8-sig", "latin-1"):  # latin-1 never fails, so it is the last resort
        try:
            sep = _sniff(data[:20000].decode(encoding, errors="replace"), lower_name)
            try:
                return pd.read_csv(io.BytesIO(data), sep=sep, encoding=encoding, low_memory=False)
            except pd.errors.ParserError:
                return pd.read_csv(io.BytesIO(data), sep=sep, encoding=encoding, engine="python", on_bad_lines="skip")
        except UnicodeDecodeError:
            continue
    raise ValueError("Could not decode the file")


def _unique_names(names):
    seen, out = {}, []
    for n in names:
        if n in seen:
            seen[n] += 1
            n = f"{n}_{seen[n]}"
        else:
            seen[n] = 0
        out.append(n)
    return out


def _tidy(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = _unique_names([str(c).strip() or f"column_{i}" for i, c in enumerate(df.columns)])
    df = df.dropna(how="all").dropna(axis=1, how="all").reset_index(drop=True)
    for c in df.columns:  # cells holding lists / dicts cannot be counted or grouped: show them as text
        if df[c].dtype == object:
            first = df[c].dropna()
            if len(first) and isinstance(first.iloc[0], (list, dict, set, tuple)):
                df[c] = df[c].astype(str)
    if df.empty or df.shape[1] == 0:
        raise ValueError("The file contains no data")
    return df
