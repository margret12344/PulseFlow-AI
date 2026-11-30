"""Login state and shared helpers (the only module that mixes API and Streamlit)."""

from __future__ import annotations

import time
from typing import Any

import streamlit as st

from pulseflow_ui import config
from pulseflow_ui.api import ApiError, PulseFlowAPI

AUTH_KEY = "auth"
LOOKUP_KEY = "_lookups"
LOOKUP_TTL_SECONDS = 300


def _make_api(token: str | None = None) -> PulseFlowAPI:
    return PulseFlowAPI(config.API_URL, token, timeout=config.REQUEST_TIMEOUT)


def get_api() -> PulseFlowAPI:
    auth = st.session_state.get(AUTH_KEY) or {}

    return _make_api(auth.get("token"))


def is_logged_in() -> bool:
    return bool((st.session_state.get(AUTH_KEY) or {}).get("token"))


def current_user() -> dict[str, Any]:
    return (st.session_state.get(AUTH_KEY) or {}).get("user") or {}


def roles() -> list[str]:
    return (st.session_state.get(AUTH_KEY) or {}).get("roles") or []


def is_admin() -> bool:
    return "admin" in roles()


def is_staff() -> bool:
    return bool({"admin", "support"} & set(roles()))


def has_ticket_access() -> bool:
    return bool({"admin", "support", "requester"} & set(roles()))


def login(email: str, password: str) -> None:
    """Raises ApiError when the login fails."""

    token = _make_api().login(email.strip().lower(), password)
    api = _make_api(token)
    user = api.me()
    user_roles = api.my_roles()

    st.session_state[AUTH_KEY] = {"token": token, "user": user, "roles": user_roles}


def logout() -> None:
    for key in list(st.session_state.keys()):
        del st.session_state[key]


def handle_error(exc: ApiError) -> None:
    """Show an API error; an expired session sends the user back to login."""

    if exc.status == 401 and is_logged_in():
        logout()
        st.session_state["flash_warning"] = "انتهت الجلسة، سجّل الدخول من جديد."
        st.rerun()

    st.error(exc.message)


def lookup(name: str) -> list[dict[str, Any]]:
    """departments / locations / categories, cached for a few minutes."""

    cache = st.session_state.setdefault(LOOKUP_KEY, {})
    entry = cache.get(name)

    if entry and time.monotonic() - entry[0] < LOOKUP_TTL_SECONDS:
        return entry[1]

    api = get_api()
    loaders = {
        "departments": api.list_departments,
        "locations": api.list_locations,
        "categories": api.list_categories,
    }
    data = loaders[name]()
    cache[name] = (time.monotonic(), data)

    return data