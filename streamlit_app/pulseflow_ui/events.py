from __future__ import annotations

from typing import Any

from pulseflow_ui.labels import (
    category_label,
    department_label,
    name_of,
    priority_label,
    status_label,
)

REVIEW_DECISIONS = {
    "approved": "تمت الموافقة على اقتراح الذكاء الاصطناعي",
    "corrected": "تم تصحيح اقتراح الذكاء الاصطناعي",
    "rejected": "تم رفض اقتراح الذكاء الاصطناعي",
}


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def describe_event(
    event: dict[str, Any],
    departments: list[dict],
    categories: list[dict],
) -> str:
    old = event.get("old_values") or {}
    new = event.get("new_values") or {}
    kind = event.get("event_type")

    if kind == "status_changed":
        return (
            f"تغيّرت الحالة من «{status_label(_text(old.get('status')))}» "
            f"إلى «{status_label(_text(new.get('status')))}»"
        )

    if kind == "department_assigned":
        department = name_of(departments, _text(new.get("assigned_department_id")))

        return f"تم تعيين التذكرة إلى قسم «{department_label(department)}»"

    if kind == "ticket_updated":
        return "تم تعديل بيانات التذكرة"

    if kind == "ai_analysis_created":
        if new.get("had_errors") is True:
            return "حاول الذكاء الاصطناعي تحليل التذكرة لكن لم يكتمل التحليل"

        return "أنشأ الذكاء الاصطناعي اقتراحاً للتصنيف والأولوية"

    if kind == "ai_analysis_reviewed":
        decision = _text(new.get("decision"))
        parts = [
            REVIEW_DECISIONS.get(decision or "") or "تمت مراجعة اقتراح الذكاء الاصطناعي"
        ]

        if _text(new.get("priority")):
            parts.append(f"الأولوية: {priority_label(_text(new.get('priority')))}")

        category = name_of(categories, _text(new.get("category_id")))

        if category:
            parts.append(f"الفئة: {category_label(category)}")

        return " — ".join(parts)

    return str(kind)