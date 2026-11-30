from __future__ import annotations

import streamlit as st

from pulseflow_ui import session
from pulseflow_ui.api import ApiError


def render() -> None:
    _, middle, _ = st.columns([1, 2, 1])

    with middle:
        st.title("🩺 PulseFlow AI")
        st.caption("نظام دعم تقنية المعلومات بالمستشفى")

        warning = st.session_state.pop("flash_warning", None)

        if warning:
            st.warning(warning)

        with st.form("login"):
            email = st.text_input("البريد الإلكتروني")
            password = st.text_input("كلمة المرور", type="password")
            submitted = st.form_submit_button("تسجيل الدخول", type="primary")

        if not submitted:
            return

        if not email.strip() or not password:
            st.error("أدخل البريد الإلكتروني وكلمة المرور.")
            return

        try:
            session.login(email, password)
        except ApiError as exc:
            st.error(exc.message)
            return

        st.rerun()