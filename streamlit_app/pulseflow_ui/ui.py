"""Small presentation helpers. Everything that comes from users or the database
goes through ``esc`` before it is placed in HTML."""

from __future__ import annotations

import html

import streamlit as st

from pulseflow_ui.labels import priority_label, status_label

CSS = """
<style>
html, body, .stApp, [data-testid="stAppViewContainer"],
[data-testid="stHeader"], [data-testid="stMain"] { direction: rtl; }
input[aria-label="البريد الإلكتروني"] { direction: ltr; text-align: left; }
input[type="password"] { direction: ltr; text-align: left; }
[data-testid="stForm"] { border-radius: 12px; }
.block-container { padding-top: 2rem; max-width: 1100px; }
</style>
"""

STATUS_COLORS = {
    "Open": ("#e8f1fd", "#0b4f9c"),
    "Assigned": ("#efe9fb", "#5b2fa0"),
    "In Progress": ("#fff4dc", "#8a5a00"),
    "Resolved": ("#e3f6ea", "#1a6b3a"),
    "Closed": ("#eceff2", "#4a5560"),
}

PRIORITY_COLORS = {
    "Low": ("#eceff2", "#4a5560"),
    "Medium": ("#e8f1fd", "#0b4f9c"),
    "High": ("#fff0e0", "#9a4a00"),
    "Critical": ("#fde8e8", "#a31515"),
}


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value))


def _badge(text: str, colors: tuple[str, str] | None) -> str:
    background, foreground = colors or ("#eceff2", "#4a5560")

    return (
        f'<span style="display:inline-block;padding:2px 10px;border-radius:999px;'
        f"font-size:0.85rem;font-weight:600;background:{background};"
        f'color:{foreground}">{esc(text)}</span>'
    )


def status_badge(status: str | None) -> str:
    return _badge(status_label(status), STATUS_COLORS.get(status or ""))


def priority_badge(priority: str | None) -> str:
    return _badge(priority_label(priority), PRIORITY_COLORS.get(priority or ""))


def text_block(text: str) -> str:
    """User text as safe HTML that keeps line breaks."""

    # dir="auto": each block follows its own language, so an English reply
    # inside the Arabic page is laid out left-to-right (and Arabic right-to-left).
    return (
        '<div dir="auto" style="white-space:pre-wrap;overflow-wrap:anywhere;'
        'line-height:1.8;text-align:start">'
        f"{esc(text)}</div>"
    )


def field(title: str, value_html: str) -> str:
    """A small 'title / value' block. ``value_html`` must already be safe."""

    return (
        f'<div style="margin-bottom:0.6rem"><div style="font-size:0.8rem;'
        f'color:#6b7480">{esc(title)}</div><div>{value_html}</div></div>'
    )


def flash(message: str) -> None:
    """Show a message once, on the next page that calls ``show_flash``."""

    st.session_state["flash"] = message


def show_flash() -> None:
    message = st.session_state.pop("flash", None)

    if message:
        st.toast(message, icon="✅")