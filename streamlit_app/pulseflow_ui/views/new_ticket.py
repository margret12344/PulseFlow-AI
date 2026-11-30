from __future__ import annotations

import streamlit as st

from pulseflow_ui import nav, session, ui
from pulseflow_ui.api import ApiError
from pulseflow_ui.labels import location_label, name_of

MAX_DESCRIPTION = 10000


def render() -> None:
    st.subheader("تذكرة جديدة")
    st.caption("اشرح المشكلة بوضوح: ما الذي حدث، وأين، ومنذ متى.")

    try:
        locations = session.lookup("locations")
    except ApiError as exc:
        session.handle_error(exc)
        locations = []

    location_ids = ["", *[item["id"] for item in locations]]

    with st.form("new_ticket"):
        description = st.text_area(
            "وصف المشكلة",
            max_chars=MAX_DESCRIPTION,
            height=180,
            placeholder="مثال: لا يعمل الإنترنت في قسم الأشعة منذ الصباح",
        )
        location_id = st.selectbox(
            "الموقع (اختياري)",
            location_ids,
            format_func=lambda value: (
                "بدون تحديد" if not value else location_label(name_of(locations, value))
            ),
        )
        submitted = st.form_submit_button("إرسال التذكرة", type="primary")

    if not submitted:
        return

    if not description.strip():
        st.error("اكتب وصفاً للمشكلة.")
        return

    try:
        ticket = session.get_api().create_ticket(
            description.strip(), location_id or None
        )
    except ApiError as exc:
        session.handle_error(exc)
        return

    ui.flash("تم إنشاء التذكرة")
    st.session_state["open_ticket"] = ticket["id"]
    nav.go("tickets")