"""Session state: working dataset, undo history, change log and memoisation."""
import streamlit as st

from .config import MAX_HISTORY

_DEFAULTS = {
    "raw_df": None, "df": None, "name": "", "file_key": None,
    "history": [], "log": [], "gallery": [], "flash": None,
    "df_version": 0, "plot_n": 0, "_memo": {}, "_prepared": {},
}


def init_state() -> None:
    for key, value in _DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value.copy() if hasattr(value, "copy") else value


def has_data() -> bool:
    return st.session_state.get("df") is not None


def clear_widget_state() -> None:
    """Forget column-dependent widget values (called when the column set changes)."""
    for key in [k for k in st.session_state if str(k).startswith(("w_", "flt_"))]:
        del st.session_state[key]


def _bump() -> None:
    st.session_state.df_version += 1


def set_dataset(df, name, file_key) -> None:
    st.session_state.update(
        raw_df=df, df=df, name=name, file_key=file_key, history=[], log=[],
        gallery=[], _memo={}, _prepared={}, flash=f"Loaded {name}: {df.shape[0]:,} rows × {df.shape[1]} columns",
    )
    clear_widget_state()
    _bump()


def _swap(new_df) -> None:
    if list(new_df.columns) != list(st.session_state.df.columns):
        clear_widget_state()
    st.session_state.df = new_df
    _bump()


def commit(new_df, message: str) -> None:
    """Replace the working dataset, remember the old one for undo, and refresh the page."""
    ss = st.session_state
    ss.history = (ss.history + [ss.df])[-MAX_HISTORY:]
    ss.log.append(message)
    ss.flash = message
    _swap(new_df)
    st.rerun()


def undo() -> None:
    ss = st.session_state
    if ss.history:
        _swap(ss.history.pop())
        if ss.log:
            ss.flash = f"Undone: {ss.log.pop()}"


def reset() -> None:
    ss = st.session_state
    _swap(ss.raw_df)
    ss.history, ss.log = [], []
    ss.flash = "Dataset restored to the original upload"


def memo(name, df, fn):
    """Cache an expensive computation on the *working* dataset (invalidated on every change)."""
    cache = st.session_state._memo
    key = (name, st.session_state.df_version)
    if key not in cache:
        if len(cache) > 30:
            cache.clear()
        cache[key] = fn(df)
    return cache[key]


def get_groups():
    from .typing_utils import column_groups
    return memo("groups", st.session_state.df, column_groups)
