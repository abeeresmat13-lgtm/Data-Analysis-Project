"""Visual identity: CSS for Streamlit and a matching Plotly template."""
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from .config import INK, LINE, MUTED, PALETTE

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Figtree:wght@400;500;600;700&display=swap');
:root { --ink:#170B3B; --mist:#F4F0FF; --paper:#FFFFFF; --muted:#5E5A8C; --line:#DCD3FF; --hue:#7B2FFF; }
html, body, .stApp, [class*="css"] { font-family:'Figtree','Segoe UI',system-ui,sans-serif; }
.stApp { background:linear-gradient(135deg,#F4F0FF 0%,#FFF0F8 50%,#EAFBFF 100%); background-attachment:fixed; color:var(--ink); }
header[data-testid="stHeader"] { background:transparent; }
.block-container { padding-top:1.2rem; padding-bottom:3rem; max-width:1380px; }
h1,h2,h3,h4,h5 { font-family:'Bricolage Grotesque','Figtree',sans-serif; color:var(--ink); letter-spacing:-.01em; }

/* signature: a segmented bar with the seven section hues */
.spectrum { height:6px; border-radius:99px; margin:0 0 14px 0;
  background:linear-gradient(90deg,#7B2FFF 0 14.2857%,#00C2C7 14.2857% 28.5714%,#FF2E93 28.5714% 42.8571%,#FFB400 42.8571% 57.1428%,#2D5BFF 57.1428% 71.4285%,#00C46A 71.4285% 85.7142%,#FF5A36 85.7142% 100%); }
.sec-head { display:flex; align-items:center; gap:14px; margin:4px 0 18px 0; }
.sec-ico { width:48px; height:48px; border-radius:14px; display:flex; align-items:center; justify-content:center; font-size:1.5rem; }
.sec-head h1 { margin:0; font-size:2rem; font-weight:800; line-height:1.1; padding:0; }
.sec-head p { margin:2px 0 0 0; color:var(--muted); }

.kpi { background:var(--paper); border:1px solid var(--line); border-left:6px solid var(--c,var(--hue)); box-shadow:0 6px 18px rgba(123,47,255,.10); border-radius:14px; padding:14px 16px; margin-bottom:.7rem; }
.kpi-top { display:flex; align-items:center; gap:8px; color:var(--muted); font-size:.88rem; font-weight:600; }
.kpi-dot { width:9px; height:9px; border-radius:50%; background:var(--c,var(--hue)); }
.kpi-value { font-family:'Bricolage Grotesque','Figtree',sans-serif; font-size:2rem; font-weight:800; line-height:1.15; margin-top:4px; color:var(--ink); }
.kpi-hint { color:var(--muted); font-size:.82rem; }

.panel { background:var(--paper); border:1px solid var(--line); border-radius:14px; padding:16px 18px; margin-bottom:.8rem; }
.tile { background:linear-gradient(160deg,#fff 55%,color-mix(in srgb,var(--c) 14%,#fff)); border:1px solid var(--line); border-top:6px solid var(--c); box-shadow:0 8px 22px rgba(23,11,59,.08); border-radius:14px; padding:16px; height:100%; }
.tile b { font-family:'Bricolage Grotesque','Figtree',sans-serif; font-size:1.05rem; }
.tile p { color:var(--muted); margin:.35rem 0 0 0; font-size:.92rem; }
.hero-title { font-family:'Bricolage Grotesque','Figtree',sans-serif; font-weight:800; font-size:2.9rem; line-height:1.05; margin:.2rem 0 .6rem 0; color:var(--ink); }
.hero-sub { color:var(--muted); font-size:1.1rem; max-width:720px; margin-bottom:1.2rem; }

.chip { display:inline-block; padding:3px 11px; margin:3px 5px 3px 0; border-radius:99px; font-size:.82rem; background:var(--paper); border:1px solid var(--line); color:var(--ink); }
.badge { display:inline-block; padding:2px 10px; border-radius:99px; font-size:.78rem; font-weight:700; }
.badge-high { background:#FDE4DE; color:#B42318; } .badge-medium { background:#FFF0CC; color:#8A5A00; } .badge-low { background:#DDF3E4; color:#14683A; }

/* sidebar */
[data-testid="stSidebar"] { background:linear-gradient(180deg,#2A0F6B 0%,#170B3B 60%,#3B0B52 100%); }
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] label, [data-testid="stSidebar"] p, [data-testid="stSidebar"] .stMarkdown { color:#ECEAFB; }
[data-testid="stSidebar"] .stRadio [role="radiogroup"] { gap:3px; }
[data-testid="stSidebar"] .stRadio label { padding:8px 12px; border-radius:10px; width:100%; }
[data-testid="stSidebar"] .stRadio label:hover { background:rgba(255,255,255,.08); }
[data-testid="stSidebar"] .stRadio label:has(input:checked) { background:rgba(255,255,255,.14); box-shadow:inset 3px 0 0 var(--hue); }
[data-testid="stSidebar"] .stButton > button { background:transparent; color:#fff; border:1.5px solid rgba(255,255,255,.35); }
[data-testid="stSidebar"] .stButton > button:hover { background:rgba(255,255,255,.14); border-color:#fff; color:#fff; }
.brand { font-family:'Bricolage Grotesque','Figtree',sans-serif; font-size:1.5rem; font-weight:800; color:#fff; margin:0; }
.brand-sub { color:#A9A5D6; font-size:.85rem; margin:0 0 .6rem 0; }

/* tabs, buttons, containers */
.stTabs [data-baseweb="tab-list"] { gap:6px; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"] { height:42px; padding:0 14px; color:var(--muted); font-weight:600; }
.stTabs [aria-selected="true"] { color:var(--hue); }
.stTabs [data-baseweb="tab-highlight"] { background:var(--hue); height:3px; }
.stButton > button, .stDownloadButton > button { border-radius:10px; border:1.5px solid var(--hue); background:var(--paper); color:var(--hue); font-weight:700; padding:.45rem 1.1rem; }
.stButton > button:hover, .stDownloadButton > button:hover { background:var(--hue); color:#fff; border-color:var(--hue); }
.stButton > button[kind="primary"] { background:linear-gradient(90deg,var(--hue),#FF2E93); color:#fff; border:none; }
.profile { display:flex; flex-direction:column; align-items:center; margin:.2rem 0 .8rem 0; }
.profile img, .profile .initial { width:200px; height:200px; max-width:100%; object-fit:cover; border-radius:50%; border:4px solid transparent; background:linear-gradient(#170B3B,#170B3B) padding-box,linear-gradient(135deg,#FFB400,#FF2E93,#7B2FFF,#00C2C7) border-box; box-shadow:0 8px 24px rgba(0,0,0,.35); }
.profile .initial { display:flex; align-items:center; justify-content:center; font-size:4.5rem; font-weight:800; color:#fff; }
.profile .pname { color:#fff; font-weight:800; font-size:1.2rem; margin-top:.8rem; text-align:center; }
.profile .prole { color:#C9B8FF; font-size:.82rem; text-align:center; }
.stButton > button:disabled { opacity:.45; }
[data-testid="stExpander"] { border:1px solid var(--line); border-radius:12px; background:var(--paper); }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
[data-testid="stPlotlyChart"] { background:var(--paper); border:1px solid var(--line); border-radius:14px; padding:6px; }
div[data-testid="stAlert"] { border-radius:12px; }
</style>
"""


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def register_plotly_template() -> None:
    """Plotly template that shares the app's fonts and colours."""
    template = go.layout.Template(pio.templates["plotly_white"])
    template.layout.update(
        colorway=PALETTE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Figtree, Segoe UI, sans-serif", color=INK),
        title=dict(font=dict(family="Bricolage Grotesque, Figtree, sans-serif", size=19)),
        margin=dict(l=48, r=24, t=64, b=48),
        xaxis=dict(gridcolor=LINE, linecolor=LINE, zerolinecolor=LINE),
        yaxis=dict(gridcolor=LINE, linecolor=LINE, zerolinecolor=LINE),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(font=dict(color=INK), bgcolor="#FFFFFF", bordercolor=MUTED),
    )
    pio.templates["datalens"] = template
    pio.templates.default = "datalens"
