"""Page registry kept per user session, so views can jump to other pages."""

from __future__ import annotations

from typing import Any

import streamlit as st

PAGES_KEY = "_pages"


def register(pages: dict[str, Any]) -> None:
    st.session_state[PAGES_KEY] = pages


def go(name: str) -> None:
    st.switch_page(st.session_state[PAGES_KEY][name])