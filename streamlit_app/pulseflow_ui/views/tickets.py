from __future__ import annotations

import uuid

import streamlit as st

from pulseflow_ui import config, session, ui
from pulseflow_ui.api import ApiError
from pulseflow_ui.events import describe_event
from pulseflow_ui.labels import (
    NEXT_STATUSES,
    PRIORITY_OPTIONS,
    STATUS_ACTION_LABELS,
    STATUS_OPTIONS,
    category_label,
    department_label,
    format_dt,
    location_label,
    name_of,
    priority_label,
    status_label,
    truncate,
)
from pulseflow_ui.views import ai_panel


def render() -> None:
    opened = st.session_state.pop("open_ticket", None)

    if opened:
        st.query_params["ticket"] = opened

    ticket_id = st.query_params.get("ticket")

    if ticket_id:
        _render_detail(ticket_id)
    else:
        _render_list()


# --- list ---------------------------------------------------------------------


def _reset_page() -> None:
    st.session_state["tickets_page"] = 1


def _render_list() -> None:
    ui.show_flash()
    st.subheader("التذاكر")

    first, second, third = st.columns([2, 2, 4])
    status = first.selectbox(
        "الحالة",
        ["", *STATUS_OPTIONS],
        format_func=lambda value: status_label(value) if value else "الكل",
        key="f_status",
        on_change=_reset_page,
    )
    priority = second.selectbox(
        "الأولوية",
        ["", *PRIORITY_OPTIONS],
        format_func=lambda value: priority_label(value) if value else "الكل",
        key="f_priority",
        on_change=_reset_page,
    )
    search = third.text_input(
        "بحث في الوصف",
        key="f_search",
        on_change=_reset_page,
        placeholder="اكتب كلمة ثم اضغط Enter",
    )

    page = st.session_state.setdefault("tickets_page", 1)

    try:
        tickets = session.get_api().list_tickets(
            status=status,
            priority=priority,
            search=search,
            offset=(page - 1) * config.PAGE_SIZE,
            limit=config.PAGE_SIZE,
        )
    except ApiError as exc:
        session.handle_error(exc)
        return

    if not tickets:
        st.info("لا توجد تذاكر مطابقة.")

    for ticket in tickets:
        with st.container(border=True):
            body, state, urgency, created, action = st.columns([5, 1.6, 1.6, 2, 1])
            body.html(ui.text_block(truncate(ticket["description"], 110)))
            state.html(ui.status_badge(ticket["status"]))
            urgency.html(
                ui.priority_badge(ticket["priority"])
                if ticket["priority"]
                else ui.esc("—")
            )
            created.caption(format_dt(ticket["created_at"]))

            if action.button("فتح", key=f"open_{ticket['id']}"):
                st.query_params["ticket"] = ticket["id"]
                st.rerun()

    previous, label, following = st.columns([1, 2, 1])

    if previous.button("السابق", disabled=page <= 1, key="page_prev"):
        st.session_state["tickets_page"] = page - 1
        st.rerun()

    label.caption(f"الصفحة {page}")

    if following.button(
        "التالي", disabled=len(tickets) < config.PAGE_SIZE, key="page_next"
    ):
        st.session_state["tickets_page"] = page + 1
        st.rerun()


# --- detail ------------------------------------------------------------------


def _valid_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
    except ValueError:
        return False

    return True


def _back_to_list() -> None:
    st.query_params.clear()
    st.rerun()


def _render_detail(ticket_id: str) -> None:
    ui.show_flash()

    if st.button("العودة إلى القائمة", key="back_to_list"):
        _back_to_list()

    if not _valid_uuid(ticket_id):
        st.error("رابط التذكرة غير صالح.")
        return

    api = session.get_api()

    try:
        ticket = api.get_ticket(ticket_id)
        events = api.list_events(ticket_id)
        departments = session.lookup("departments")
        locations = session.lookup("locations")
        categories = session.lookup("categories")
    except ApiError as exc:
        session.handle_error(exc)
        return

    st.subheader("تفاصيل التذكرة")
    st.html(ui.text_block(ticket["description"]))

    columns = st.columns(4)
    values = [
        ("الحالة", ui.status_badge(ticket["status"])),
        (
            "الأولوية",
            ui.priority_badge(ticket["priority"])
            if ticket["priority"]
            else ui.esc("—"),
        ),
        (
            "الفئة",
            ui.esc(category_label(name_of(categories, ticket["category_id"]))),
        ),
        (
            "القسم",
            ui.esc(
                department_label(name_of(departments, ticket["assigned_department_id"]))
            ),
        ),
        (
            "الموقع",
            ui.esc(location_label(name_of(locations, ticket["location_id"]))),
        ),
        ("تاريخ الإنشاء", ui.esc(format_dt(ticket["created_at"]))),
        ("تاريخ الحل", ui.esc(format_dt(ticket["resolved_at"]))),
    ]

    for index, (title, value_html) in enumerate(values):
        columns[index % 4].html(ui.field(title, value_html))

    if session.is_staff():
        _render_actions(ticket, departments)
        st.divider()
        ai_panel.render_ticket_section(ticket, categories)

    st.divider()
    st.markdown("#### سجل التذكرة")

    if not events:
        st.caption("لا توجد أحداث بعد.")

    for event in events:
        st.html(
            ui.field(
                format_dt(event["created_at"]),
                ui.esc(describe_event(event, departments, categories)),
            )
        )


def _change_status(ticket: dict, target: str) -> None:
    try:
        session.get_api().update_status(ticket["id"], target)
    except ApiError as exc:
        session.handle_error(exc)
        return

    ui.flash("تم تحديث الحالة")
    st.rerun()


def _render_actions(ticket: dict, departments: list[dict]) -> None:
    ticket_id = ticket["id"]
    targets = NEXT_STATUSES.get(ticket["status"], [])

    st.divider()
    st.markdown("#### إجراءات")

    if targets:
        for column, target in zip(st.columns(len(targets)), targets, strict=True):
            if target == "Closed":
                continue

            if column.button(
                STATUS_ACTION_LABELS[target], key=f"status_{target}_{ticket_id}"
            ):
                _change_status(ticket, target)

        if "Closed" in targets:
            confirm_key = f"confirm_close_{ticket_id}"

            if st.session_state.get(confirm_key):
                st.warning("بعد الإغلاق لا يمكن تعديل التذكرة. هل أنت متأكد؟")
                yes, no, _ = st.columns([1, 1, 4])

                if yes.button(
                    "نعم، أغلق", key=f"close_yes_{ticket_id}", type="primary"
                ):
                    st.session_state.pop(confirm_key, None)
                    _change_status(ticket, "Closed")

                if no.button("إلغاء", key=f"close_no_{ticket_id}"):
                    st.session_state.pop(confirm_key, None)
                    st.rerun()
            elif st.button(STATUS_ACTION_LABELS["Closed"], key=f"close_{ticket_id}"):
                st.session_state[confirm_key] = True
                st.rerun()
    else:
        st.caption("لا توجد إجراءات متاحة لهذه الحالة.")

    if session.is_admin() and ticket["status"] in ("Open", "Assigned"):
        ids = [item["id"] for item in departments]
        names = {item["id"]: department_label(item["name"]) for item in departments}
        choice = st.selectbox(
            "تعيين إلى قسم",
            ids,
            format_func=lambda value: names.get(value) or str(value),
            index=(
                ids.index(ticket["assigned_department_id"])
                if ticket["assigned_department_id"] in ids
                else None
            ),
            placeholder="اختر القسم",
            key=f"assign_choice_{ticket_id}",
        )

        if (
            st.button("تعيين", key=f"assign_{ticket_id}", disabled=not choice)
            and choice
        ):
            try:
                session.get_api().assign_department(ticket_id, choice)
            except ApiError as exc:
                session.handle_error(exc)
                return

            ui.flash("تم تعيين التذكرة")
            st.rerun()