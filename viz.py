"""Figure builders. Every builder returns (figure, note) where note may be an empty string."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from .config import DIVERGING, MAX_PLOT_POINTS, SEQUENTIAL, VIOLET
from .eda import split_values


def _top_categories(df, col, top):
    keep = df[col].astype(str).value_counts().head(top).index
    out = df[df[col].astype(str).isin(keep)].copy()
    out[col] = out[col].astype(str)
    return out


def histogram(df, col, bins=30, color=None, marginal="box", density=False):
    d = df[[col] + ([color] if color else [])].dropna(subset=[col])
    if color:
        d = _top_categories(d, color, 8)
    fig = px.histogram(d, x=col, nbins=bins, color=color, marginal=marginal or None, opacity=0.85,
                       histnorm="probability density" if density else None,
                       title=f"Distribution of {col}")
    fig.update_layout(bargap=0.04, yaxis_title="Density" if density else "Count")
    return fig, f"{len(d):,} non-missing values plotted."


def bar(df, x, agg="count", y=None, top=15, horizontal=False, split_sep=None):
    if agg == "count":
        counts = split_values(df[x], split_sep).value_counts() if split_sep else df[x].value_counts()
        data = counts.head(top).rename_axis(x).reset_index(name="Value")
        label, title = "Count", f"Top {len(data)} values of {x}"
    else:
        data = df.groupby(x, observed=True)[y].agg(agg).sort_values(ascending=False).head(top).reset_index()
        data.columns = [x, "Value"]
        label, title = f"{agg.title()} of {y}", f"{agg.title()} of {y} by {x} (top {len(data)})"
    data[x] = data[x].astype(str)
    fig = px.bar(data, x="Value" if horizontal else x, y=x if horizontal else "Value", text="Value",
                 orientation="h" if horizontal else "v", color="Value", color_continuous_scale=SEQUENTIAL, title=title)
    fig.update_traces(texttemplate="%{text:,.4g}", textposition="outside", cliponaxis=False)
    fig.update_coloraxes(showscale=False)
    (fig.update_xaxes if horizontal else fig.update_yaxes)(title=label)
    if horizontal:
        fig.update_yaxes(autorange="reversed", title=x)
    return fig, ""


def pie(df, names, values=None, top=8, donut=True, split_sep=None):
    if values:
        data = df.groupby(names, observed=True)[values].sum().sort_values(ascending=False).reset_index()
        data.columns = [names, "Value"]
        title = f"{values} (sum) by {names}"
    else:
        counts = split_values(df[names], split_sep).value_counts() if split_sep else df[names].value_counts()
        data = counts.rename_axis(names).reset_index(name="Value")
        title = f"Share of each {names}"
    if len(data) > top:
        rest = data["Value"].iloc[top:].sum()
        data = pd.concat([data.head(top), pd.DataFrame({names: ["Other"], "Value": [rest]})], ignore_index=True)
    data[names] = data[names].astype(str)
    fig = px.pie(data, names=names, values="Value", hole=0.45 if donut else 0, title=title)
    fig.update_traces(textposition="inside", textinfo="percent+label", sort=False)
    return fig, ""


def box(df, y, x=None, top=12, points="outliers"):
    if x:
        d = _top_categories(df[[x, y]].dropna(), x, top)
        fig = px.box(d, x=x, y=y, color=x, points=points or False, title=f"{y} by {x}")
        fig.update_layout(showlegend=False)
    else:
        fig = px.box(df, y=y, points=points or False, title=f"Box plot of {y}")
    return fig, ""


def scatter(df, x, y, color=None, size=None, trend=True, max_points=MAX_PLOT_POINTS):
    cols = list(dict.fromkeys([c for c in (x, y, color, size) if c]))
    d = df[cols].dropna(subset=[x, y] + ([size] if size else []))
    total = len(d)
    if color and not pd.api.types.is_numeric_dtype(d[color]):
        d = _top_categories(d, color, 10)
    fit = d[[x, y]].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    if len(d) > max_points:
        d = d.sample(max_points, random_state=0)
    size_col = None
    if size:
        d = d.copy()
        s = pd.to_numeric(d[size], errors="coerce")
        d["_size"] = s - s.min() + 1 if s.min() < 0 else s
        size_col = "_size"
    fig = px.scatter(d, x=x, y=y, color=color, size=size_col, size_max=18, opacity=0.6, title=f"{y} vs {x}")
    if trend and len(fit) > 2 and pd.api.types.is_numeric_dtype(d[x]) and pd.api.types.is_numeric_dtype(d[y]):
        slope, intercept = np.polyfit(fit[x], fit[y], 1)
        xs = np.array([fit[x].min(), fit[x].max()])
        fig.add_trace(go.Scatter(x=xs, y=slope * xs + intercept, mode="lines", name="Trend line",
                                 line=dict(color="#170B3B", width=2, dash="dash")))
    note = f"Showing a random sample of {len(d):,} of {total:,} points." if total > len(d) else f"{total:,} points plotted."
    return fig, note


def line(df, x, ys, agg="none", max_points=MAX_PLOT_POINTS):
    ys = [c for c in dict.fromkeys(ys) if c != x]
    d = df[[x] + ys].dropna(subset=[x])
    if agg != "none":
        d = d.groupby(x, observed=True)[ys].agg(agg).reset_index()
    d = d.sort_values(x)
    note = ""
    if len(d) > max_points:
        d = d.iloc[np.linspace(0, len(d) - 1, max_points).astype(int)]
        note = f"Downsampled to {max_points:,} evenly spaced points."
    fig = px.line(d, x=x, y=ys, markers=len(d) <= 80, title=f"{', '.join(ys)} over {x}")
    fig.update_layout(yaxis_title=agg.title() if agg != "none" else "Value", legend_title_text="")
    return fig, note


def correlation_heatmap(corr: pd.DataFrame):
    n = len(corr)
    fig = px.imshow(corr, text_auto=".2f" if n <= 15 else False, color_continuous_scale=DIVERGING,
                    zmin=-1, zmax=1, aspect="auto", title="Correlation heatmap")
    fig.update_layout(height=min(900, 380 + n * 22))
    return fig, "Red = positive relationship, blue = negative, white = none."


def crosstab_heatmap(ct: pd.DataFrame):
    fig = px.imshow(ct, text_auto=True, color_continuous_scale=[[0, "#FFFFFF"], [1, VIOLET]], aspect="auto",
                    title="Counts of each category pair")
    return fig
