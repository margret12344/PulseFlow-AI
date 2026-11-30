from __future__ import annotations

import streamlit as st

from pulseflow_ui import config, nav, session, ui
from pulseflow_ui.api import ApiError
from pulseflow_ui.views import ai_panel


def render() -> None:
    if not session.is_staff():
        st.error("هذه الصفحة لفريق الدعم الفني والمسؤولين فقط.")
        return

    ui.show_flash()
    st.subheader("مراجعة اقتراحات الذكاء الاصطناعي")
    st.caption(
        "يظهر هنا أحدث اقتراح لكل تذكرة مفتوحة لم تتم مراجعته بعد. "
        "لا يتغير تصنيف التذكرة أو أولويتها إلا بعد موافقتك أو تصحيحك."
    )

    limit = st.session_state.setdefault("review_limit", config.REVIEW_PAGE_SIZE)
    api = session.get_api()

    try:
        items = api.pending_analyses(limit=limit)
        categories = session.lookup("categories")
    except ApiError as exc:
        session.handle_error(exc)
        return

    if not items:
        st.success("لا توجد اقتراحات بانتظار المراجعة.")
        return

    for analysis in items:
        with st.container(border=True):
            try:
                ticket = api.get_ticket(analysis["ticket_id"])
            except ApiError as exc:
                session.handle_error(exc)
                continue

            st.html(ui.text_block(ticket["description"]))

            if st.button("فتح التذكرة", key=f"queue_open_{ticket['id']}"):
                st.session_state["open_ticket"] = ticket["id"]
                nav.go("tickets")

            st.divider()
            ai_panel.render_analysis(analysis, categories)
            ai_panel.render_review_form(analysis, categories, key_prefix="queue")

    if len(items) >= limit and st.button("عرض المزيد", key="queue_more"):
        st.session_state["review_limit"] = limit + config.REVIEW_PAGE_SIZE
        st.rerun()