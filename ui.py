"""Reusable UI helpers: cards, tables, charts and an error guard for every page."""
import html
import traceback
from functools import wraps

import streamlit as st
from packaging.version import Version

from .config import SECTIONS

try:
    _STRETCH_API = Version(st.__version__.split("+")[0]) >= Version("1.50.0")
except Exception:  # pragma: no cover
    _STRETCH_API = False


def next_key(prefix: str = "plot") -> str:
    """Deterministic widget key (the counter is reset at the top of every run)."""
    st.session_state.plot_n += 1
    return f"{prefix}_{st.session_state.plot_n}"


def show_df(data, height=None, hide_index=True):
    """Full-width dataframe that works on old and new Streamlit versions."""
    kwargs = {"hide_index": hide_index}
    if height:
        kwargs["height"] = height
    if _STRETCH_API:
        st.dataframe(data, width="stretch", **kwargs)
    else:
        st.dataframe(data, use_container_width=True, **kwargs)


def show_plot(fig, key=None):
    key = key or next_key()
    if _STRETCH_API:
        st.plotly_chart(fig, width="stretch", key=key)
    else:
        st.plotly_chart(fig, use_container_width=True, key=key)


def set_hue(hue: str) -> None:
    st.markdown(f"<style>:root{{--hue:{hue};}}</style>", unsafe_allow_html=True)


def section_header(name: str) -> None:
    icon, hue, subtitle = SECTIONS[name]
    set_hue(hue)
    st.markdown(
        f'<div class="spectrum"></div><div class="sec-head">'
        f'<span class="sec-ico" style="background:{hue}1F;color:{hue}">{icon}</span>'
        f"<div><h1>{html.escape(name)}</h1><p>{html.escape(subtitle)}</p></div></div>",
        unsafe_allow_html=True,
    )


def kpi(label, value, hint="", color=None) -> None:
    style = f' style="--c:{color}"' if color else ""
    st.markdown(
        f'<div class="kpi"{style}><div class="kpi-top"><span class="kpi-dot"></span>{html.escape(str(label))}</div>'
        f'<div class="kpi-value">{html.escape(str(value))}</div>'
        f'<div class="kpi-hint">{html.escape(str(hint))}&nbsp;</div></div>',
        unsafe_allow_html=True,
    )


def chips(items, limit: int = 300) -> None:
    items = list(items)
    if not items:
        st.caption("None found")
        return
    body = "".join(f'<span class="chip">{html.escape(str(i))}</span>' for i in items[:limit])
    if len(items) > limit:
        body += f'<span class="chip">+{len(items) - limit} more</span>'
    st.markdown(body, unsafe_allow_html=True)


def badge(severity: str) -> str:
    return f'<span class="badge badge-{severity.lower()}">{severity}</span>'


def guarded(fn):
    """Show a friendly message (and the traceback on demand) instead of crashing the page."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - page-level safety net
            st.error(f"This section hit a problem: {exc}")
            with st.expander("Technical details"):
                st.code(traceback.format_exc())

    return wrapper
