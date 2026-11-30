"""Showing an AI analysis and recording the human review. Used by the ticket
page and by the review queue."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import streamlit as st

from pulseflow_ui import config, session, ui
from pulseflow_ui.api import ApiError
from pulseflow_ui.labels import (
    DECISION_LABELS,
    EMPTY,
    PRIORITY_OPTIONS,
    category_label,
    format_dt,
    name_of,
    priority_label,
)


def _category_name(analysis: dict[str, Any], categories: list[dict]) -> str | None:
    data = analysis.get("extracted_data") or {}

    return name_of(categories, analysis.get("predicted_category_id")) or data.get(
        "category"
    )


def render_analysis(analysis: dict[str, Any], categories: list[dict]) -> None:
    data = analysis.get("extracted_data") or {}
    priority = analysis.get("predicted_priority")
    confidence = analysis.get("confidence_score")

    first, second, third = st.columns(3)
    first.html(
        ui.field(
            "الفئة المقترحة",
            ui.esc(category_label(_category_name(analysis, categories))),
        )
    )
    second.html(
        ui.field(
            "الأولوية المقترحة",
            ui.priority_badge(priority) if priority else ui.esc(EMPTY),
        )
    )

    if isinstance(confidence, int | float) and not isinstance(confidence, bool):
        level = min(max(float(confidence), 0.0), 1.0)
        third.html(ui.field("درجة الثقة", f"{round(level * 100)}%"))
        third.progress(level)
    else:
        third.html(ui.field("درجة الثقة", ui.esc(EMPTY)))

    if data.get("category") and data.get("category_matched") is False:
        st.caption(
            "الفئة التي اقترحها الذكاء الاصطناعي غير موجودة في النظام، "
            "اختر الفئة الصحيحة عند المراجعة."
        )

    if analysis.get("reasoning"):
        st.html(ui.field("سبب الاقتراح", ui.text_block(analysis["reasoning"])))

    if data.get("suggested_resolution"):
        st.html(ui.field("حل مقترح", ui.text_block(data["suggested_resolution"])))
        st.caption("هذا اقتراح آلي: تحقق منه قبل تطبيقه.")

    if data.get("errors"):
        st.warning("تعذّر إكمال التحليل بالكامل، تعامل مع التذكرة يدوياً.")

    if data.get("safety_flags"):
        st.warning("نبّه فحص الأمان إلى ملاحظات على هذا الاقتراح، راجعه بعناية.")

    if data.get("errors") or data.get("safety_flags"):
        with st.expander("تفاصيل تقنية"):
            for line in [
                *(data.get("errors") or []),
                *(data.get("safety_flags") or []),
            ]:
                st.code(str(line), language=None)

    st.caption(f"وقت الاقتراح: {format_dt(analysis.get('created_at'))}")


def render_review_summary(review: dict[str, Any], categories: list[dict]) -> None:
    lines = [
        f"تمت المراجعة: {DECISION_LABELS.get(review['decision'], review['decision'])}"
    ]

    if review.get("corrected_priority"):
        lines.append(
            f"الأولوية الصحيحة: {priority_label(review['corrected_priority'])}"
        )

    corrected = name_of(categories, review.get("corrected_category_id"))

    if corrected:
        lines.append(f"الفئة الصحيحة: {category_label(corrected)}")

    st.success(" — ".join(lines))

    if review.get("review_notes"):
        st.html(ui.field("ملاحظات المراجع", ui.text_block(review["review_notes"])))


def render_review_form(
    analysis: dict[str, Any], categories: list[dict], key_prefix: str
) -> None:
    analysis_id = analysis["id"]
    key = f"{key_prefix}_{analysis_id}"
    names = {item["id"]: category_label(item["name"]) for item in categories}

    with st.form(f"review_form_{key}"):
        decision = st.radio(
            "قرارك",
            list(DECISION_LABELS),
            format_func=DECISION_LABELS.get,
            horizontal=True,
            key=f"decision_{key}",
        )
        left, right = st.columns(2)
        priority = left.selectbox(
            "الأولوية الصحيحة (عند التصحيح فقط)",
            ["", *PRIORITY_OPTIONS],
            format_func=lambda value: priority_label(value) if value else EMPTY,
            key=f"priority_{key}",
        )
        category = right.selectbox(
            "الفئة الصحيحة (عند التصحيح فقط)",
            ["", *names],
            format_func=lambda value: names.get(value, EMPTY) if value else EMPTY,
            key=f"category_{key}",
        )
        notes = st.text_area("ملاحظات (اختياري)", max_chars=5000, key=f"notes_{key}")
        submitted = st.form_submit_button("حفظ المراجعة", type="primary")

    if not submitted:
        return

    corrected = decision == "corrected"

    if corrected and not (priority or category):
        st.error("اختر الأولوية أو الفئة الصحيحة لتصحيح الاقتراح.")
        return

    try:
        session.get_api().review_analysis(
            analysis_id,
            decision,
            corrected_category_id=(category or None) if corrected else None,
            corrected_priority=(priority or None) if corrected else None,
            notes=notes,
        )
    except ApiError as exc:
        session.handle_error(exc)
        return

    ui.flash("تم حفظ المراجعة")
    st.rerun()


def _is_recent(ticket: dict[str, Any]) -> bool:
    try:
        created = datetime.fromisoformat(ticket["created_at"])
    except (KeyError, ValueError):
        return False

    if created.tzinfo is None:
        created = created.replace(tzinfo=UTC)

    age = (datetime.now(UTC) - created).total_seconds()

    return age < config.AI_EXPECTED_WITHIN_SECONDS


@st.fragment(run_every=config.AI_POLL_SECONDS)
def _poll_for_analysis(ticket_id: str) -> None:
    polls_key = f"ai_polls_{ticket_id}"
    polls = st.session_state.get(polls_key, 0) + 1
    st.session_state[polls_key] = polls

    st.info("⏳ جارٍ تحليل التذكرة بالذكاء الاصطناعي… قد يستغرق ذلك دقيقة.")

    try:
        analysis = session.get_api().get_analysis(ticket_id)
    except ApiError as exc:
        session.handle_error(exc)
        return

    if analysis is not None:
        st.session_state.pop(polls_key, None)
        st.session_state.pop(f"ai_waiting_{ticket_id}", None)
        st.rerun()

    if polls >= config.AI_MAX_POLLS:
        st.session_state[f"ai_gave_up_{ticket_id}"] = True
        st.session_state.pop(f"ai_waiting_{ticket_id}", None)
        st.rerun()


def _render_missing_analysis(ticket: dict[str, Any]) -> None:
    ticket_id = ticket["id"]
    waiting = st.session_state.get(f"ai_waiting_{ticket_id}") or _is_recent(ticket)

    if waiting and not st.session_state.get(f"ai_gave_up_{ticket_id}"):
        _poll_for_analysis(ticket_id)
        return

    st.info("لا يوجد اقتراح من الذكاء الاصطناعي لهذه التذكرة بعد.")

    if ticket["status"] == "Closed":
        return

    if st.button("تشغيل التحليل الآن", key=f"run_ai_{ticket_id}"):
        try:
            session.get_api().request_analysis(ticket_id)
        except ApiError as exc:
            session.handle_error(exc)
            return

        st.session_state[f"ai_waiting_{ticket_id}"] = True
        st.session_state.pop(f"ai_gave_up_{ticket_id}", None)
        st.session_state.pop(f"ai_polls_{ticket_id}", None)
        st.rerun()


def render_ticket_section(ticket: dict[str, Any], categories: list[dict]) -> None:
    """The 'AI suggestion' block of the ticket page (support staff only)."""

    st.markdown("#### اقتراح الذكاء الاصطناعي")

    try:
        analysis = session.get_api().get_analysis(ticket["id"])
    except ApiError as exc:
        session.handle_error(exc)
        return

    if analysis is None:
        _render_missing_analysis(ticket)
        return

    render_analysis(analysis, categories)

    if analysis.get("review"):
        render_review_summary(analysis["review"], categories)
    elif ticket["status"] != "Closed":
        render_review_form(analysis, categories, key_prefix="ticket")

    if ticket["status"] != "Closed" and st.button(
        "إعادة التحليل", key=f"rerun_ai_{ticket['id']}"
    ):
        try:
            session.get_api().request_analysis(ticket["id"])
        except ApiError as exc:
            session.handle_error(exc)
            return

        st.toast("بدأ تحليل جديد، حدّث الصفحة بعد دقيقة.", icon="⏳")