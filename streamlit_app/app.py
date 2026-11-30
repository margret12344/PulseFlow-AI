import streamlit as st
from pulseflow_ui import nav, session, ui
from pulseflow_ui.views import ai_review, login, new_ticket, tickets

st.set_page_config(
    page_title="PulseFlow AI",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="collapsed",
)
ui.inject_css()

if not session.is_logged_in():
    login.render()
    st.stop()

if not session.has_ticket_access():
    st.error("حسابك لا يملك صلاحية استخدام النظام. تواصل مع مسؤول النظام.")

    if st.button("تسجيل الخروج"):
        session.logout()
        st.rerun()

    st.stop()

pages = {
    "tickets": st.Page(
        tickets.render, title="التذاكر", icon="📋", url_path="tickets", default=True
    ),
    "new": st.Page(new_ticket.render, title="تذكرة جديدة", icon="➕", url_path="new"),
}

if session.is_staff():
    pages["review"] = st.Page(
        ai_review.render,
        title="مراجعة الذكاء الاصطناعي",
        icon="🤖",
        url_path="review",
    )

nav.register(pages)
current = st.navigation(list(pages.values()), position="top")

name_col, logout_col = st.columns([6, 1])
name_col.caption(f"مرحباً، {session.current_user().get('full_name', '')}")

if logout_col.button("تسجيل الخروج", key="logout"):
    session.logout()
    st.rerun()

current.run()