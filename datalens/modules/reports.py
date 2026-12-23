"""Exports: CSV / Excel bytes, chart images, ZIP of charts, HTML and PDF analysis reports."""
import datetime as dt
import html
import io
import zipfile

import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from . import eda, profiling
from .config import APP_NAME, INK, TAGLINE, VIOLET

EXCEL_MAX_ROWS = 1_048_575


# --- datasets -----------------------------------------------------------------------
def to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8-sig")


def to_excel_bytes(df: pd.DataFrame) -> bytes:
    if len(df) > EXCEL_MAX_ROWS:
        raise ValueError("Excel supports at most 1,048,575 rows - export CSV instead")
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Cleaned data")
    return buf.getvalue()


# --- figures --------------------------------------------------------------------------
def fig_to_html(fig) -> bytes:
    return fig.to_html(include_plotlyjs="cdn", full_html=True).encode("utf-8")


def fig_to_png(fig, scale=2):
    """PNG bytes, or None when the Kaleido image engine is not available."""
    try:
        f = go.Figure(fig)
        f.update_layout(paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF")
        return pio.to_image(f, format="png", scale=scale, width=1100, height=620)
    except Exception:  # noqa: BLE001 - kaleido / chrome missing
        return None


def gallery_figures():
    return [(g["title"], pio.from_json(g["json"])) for g in st.session_state.gallery]


def zip_gallery() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i, (title, fig) in enumerate(gallery_figures(), 1):
            stem = f"{i:02d}_" + "".join(ch if ch.isalnum() else "_" for ch in title)[:60]
            z.writestr(f"{stem}.html", fig_to_html(fig))
            png = fig_to_png(fig)
            if png:
                z.writestr(f"{stem}.png", png)
    return buf.getvalue()


# --- report content ---------------------------------------------------------------------
def build_context(df, groups, quality, log, name) -> dict:
    num = groups["numeric"]
    corr = eda.correlation_matrix(df, num[:40]) if len(num) >= 2 else pd.DataFrame()
    return {
        "name": name, "generated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "shape": df.shape, "groups": groups, "quality": quality, "log": list(log),
        "columns": profiling.column_summary(df, groups["types"]),
        "numeric": eda.numeric_stats(df, num[:25]).round(3) if num else pd.DataFrame(),
        "pairs": eda.top_pairs(corr, 10) if len(num) >= 2 else pd.DataFrame(),
    }


def _fmt(df: pd.DataFrame) -> str:
    return df.to_html(index=False, border=0, classes="tbl", float_format=lambda v: f"{v:,.3f}", na_rep="")


def build_html(ctx, figures) -> bytes:
    q, (n, m) = ctx["quality"], ctx["shape"]
    parts = [
        f"<h1>{html.escape(APP_NAME)} - Analysis report</h1><p class='sub'>{html.escape(TAGLINE)}</p>",
        f"<p><b>Dataset:</b> {html.escape(ctx['name'])} &nbsp;|&nbsp; <b>Generated:</b> {ctx['generated']}</p>",
        f"<div class='kpis'><div><b>{n:,}</b><span>rows</span></div><div><b>{m}</b><span>columns</span></div>"
        f"<div><b>{len(ctx['groups']['numeric'])}</b><span>numeric</span></div>"
        f"<div><b>{len(ctx['groups']['categorical'])}</b><span>categorical</span></div>"
        f"<div><b>{q['score']}</b><span>quality ({q['rating']})</span></div></div>",
        "<h2>Data quality issues</h2>", _fmt(q["issues"]) if len(q["issues"]) else "<p>No issues detected.</p>",
        "<h2>Column summary</h2>", _fmt(ctx["columns"]),
    ]
    if len(ctx["numeric"]):
        parts += ["<h2>Descriptive statistics (numeric)</h2>", _fmt(ctx["numeric"])]
    if len(ctx["pairs"]):
        parts += ["<h2>Strongest correlations</h2>", _fmt(ctx["pairs"])]
    if ctx["log"]:
        parts += ["<h2>Cleaning &amp; preprocessing log</h2><ol>" + "".join(f"<li>{html.escape(s)}</li>" for s in ctx["log"]) + "</ol>"]
    if figures:
        parts.append("<h2>Saved charts</h2>")
        for i, (title, fig) in enumerate(figures):
            parts.append(f"<h3>{html.escape(title)}</h3>" + fig.to_html(full_html=False, include_plotlyjs="cdn" if i == 0 else False))
    css = (f"body{{font-family:Segoe UI,Arial,sans-serif;color:{INK};max-width:1100px;margin:30px auto;padding:0 20px}}"
           f"h1{{color:{VIOLET}}} h2{{border-bottom:3px solid {VIOLET};padding-bottom:4px;margin-top:34px}} .sub{{color:#6B6890}}"
           ".tbl{border-collapse:collapse;font-size:12px;width:100%} .tbl th{background:#7B2FFF;color:#fff;text-align:left;padding:5px 8px}"
           ".tbl td{padding:4px 8px;border-bottom:1px solid #E4E0F2} .kpis{display:flex;gap:14px;margin:14px 0}"
           ".kpis div{border:1px solid #E4E0F2;border-radius:10px;padding:10px 18px}.kpis b{display:block;font-size:24px}.kpis span{color:#6B6890}")
    return f"<!doctype html><html><head><meta charset='utf-8'><title>Analysis report</title><style>{css}</style></head><body>{''.join(parts)}</body></html>".encode("utf-8")


def _latin(text, limit=60) -> str:
    return str(text).encode("latin-1", "replace").decode("latin-1")[:limit]


def build_pdf(ctx, figures) -> bytes:
    """PDF report (fpdf2). Text is limited to Latin-1 because the built-in fonts are used."""
    from fpdf import FPDF
    try:
        from fpdf.fonts import FontFace
        head_style = FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=(109, 74, 255))
    except Exception:  # noqa: BLE001
        head_style = None

    class Report(FPDF):
        def header(self):
            self.set_font("Helvetica", "B", 9)
            self.set_text_color(109, 74, 255)
            self.cell(0, 6, _latin(f"{APP_NAME} - Analysis report"), new_x="LMARGIN", new_y="NEXT")
            self.set_text_color(28, 26, 58)

        def footer(self):
            self.set_y(-12)
            self.set_font("Helvetica", "I", 8)
            self.cell(0, 8, f"Page {self.page_no()}", align="C")

    pdf = Report(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(True, 14)
    pdf.add_page()

    def h(text, size=15):
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", size)
        pdf.set_text_color(109, 74, 255)
        pdf.cell(0, 9, _latin(text, 120), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(28, 26, 58)

    def p(text):
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(0, 5.5, _latin(text, 400), new_x="LMARGIN", new_y="NEXT")

    def table(df, cols=None, max_rows=40, widths=None):
        if df is None or len(df) == 0:
            p("Nothing to report.")
            return
        d = df[cols] if cols else df
        d = d.head(max_rows)
        pdf.set_font("Helvetica", "", 8)
        kwargs = {"headings_style": head_style} if head_style else {}
        with pdf.table(col_widths=widths, line_height=4.5, **kwargs) as t:
            row = t.row()
            for c in d.columns:
                row.cell(_latin(c, 25))
            for _, r in d.iterrows():
                row = t.row()
                for v in r:
                    row.cell(_latin(f"{v:,.3f}" if isinstance(v, float) else v, 55))

    n, m = ctx["shape"]
    q = ctx["quality"]
    pdf.set_font("Helvetica", "B", 22)
    pdf.cell(0, 12, _latin(TAGLINE, 100), new_x="LMARGIN", new_y="NEXT")
    p(f"Dataset: {ctx['name']}    |    Generated: {ctx['generated']}")
    p(f"{n:,} rows x {m} columns  |  {len(ctx['groups']['numeric'])} numeric, {len(ctx['groups']['categorical'])} categorical, "
      f"{len(ctx['groups']['datetime'])} datetime  |  Quality score {q['score']}/100 ({q['rating']})")
    p(f"Issues: {q['counts']['High']} high, {q['counts']['Medium']} medium, {q['counts']['Low']} low. "
      f"Duplicate rows: {q['duplicates']:,}. Missing cells: {q['missing_pct']:.2f}%.")
    h("Data quality issues")
    table(q["issues"], ["Severity", "Column", "Issue", "Details"], 35, (22, 55, 55, 130))
    h("Column summary")
    table(ctx["columns"], ["Column", "Detected type", "Missing %", "Unique", "Example"], 45, (70, 35, 30, 30, 100))
    if len(ctx["numeric"]):
        h("Descriptive statistics (numeric columns)")
        table(ctx["numeric"], ["Column", "Count", "Mean", "Median", "Std", "Min", "Max", "Skewness"], 25)
    if len(ctx["pairs"]):
        h("Strongest correlations")
        table(ctx["pairs"], max_rows=10)
    if ctx["log"]:
        h("Cleaning & preprocessing log")
        for i, s in enumerate(ctx["log"], 1):
            p(f"{i}. {s}")
    for title, fig in figures:
        png = fig_to_png(fig)
        if png:
            pdf.add_page()
            h(title, 13)
            pdf.image(io.BytesIO(png), w=240)
    return bytes(pdf.output())
