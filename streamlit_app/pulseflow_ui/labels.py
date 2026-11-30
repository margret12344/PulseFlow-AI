from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

STATUS_LABELS = {
    "Open": "مفتوحة",
    "Assigned": "تم التعيين",
    "In Progress": "قيد التنفيذ",
    "Resolved": "تم الحل",
    "Closed": "مغلقة",
}

PRIORITY_LABELS = {
    "Low": "منخفضة",
    "Medium": "متوسطة",
    "High": "عالية",
    "Critical": "حرجة",
}

STATUS_OPTIONS = ["Open", "Assigned", "In Progress", "Resolved", "Closed"]
PRIORITY_OPTIONS = ["Low", "Medium", "High", "Critical"]

CATEGORY_LABELS = {
    "Software Failure": "أعطال البرمجيات",
    "Network": "الشبكات",
    "Access/Permissions": "الحسابات والصلاحيات",
    "Facilities": "المرافق والتجهيزات",
    "Medical Equipment Failure": "أعطال الأجهزة الطبية",
    "Billing": "الفواتير والحسابات المالية",
}

DEPARTMENT_LABELS = {
    "IT Support": "الدعم الفني",
    "IT Security": "أمن المعلومات",
}

LOCATION_LABELS = {
    "Emergency Department": "الطوارئ",
    "Intensive Care Unit": "العناية المركزة",
    "Outpatient Clinics": "العيادات الخارجية",
    "Radiology": "الأشعة",
    "Laboratory": "المعمل",
    "Pharmacy": "الصيدلية",
    "Reception": "الاستقبال",
    "Server Room": "غرفة الخوادم",
}

# Statuses support staff may move a ticket to (mirrors the API rules).
NEXT_STATUSES = {
    "Open": ["In Progress"],
    "Assigned": ["In Progress"],
    "In Progress": ["Resolved"],
    "Resolved": ["Closed", "Open"],
    "Closed": [],
}

STATUS_ACTION_LABELS = {
    "In Progress": "بدء العمل",
    "Resolved": "تم الحل",
    "Closed": "إغلاق التذكرة",
    "Open": "إعادة فتح",
}

DECISION_LABELS = {
    "approved": "موافقة على الاقتراح",
    "corrected": "تصحيح الاقتراح",
    "rejected": "رفض الاقتراح",
}

EMPTY = "—"
_CAIRO = ZoneInfo("Africa/Cairo")


def _label(mapping: dict[str, str], value: str | None) -> str:
    return mapping.get(value, value) if value else EMPTY


def status_label(value: str | None) -> str:
    return _label(STATUS_LABELS, value)


def priority_label(value: str | None) -> str:
    return _label(PRIORITY_LABELS, value)


def category_label(value: str | None) -> str:
    return _label(CATEGORY_LABELS, value)


def department_label(value: str | None) -> str:
    return _label(DEPARTMENT_LABELS, value)


def location_label(value: str | None) -> str:
    return _label(LOCATION_LABELS, value)


def name_of(items: list[dict], item_id: str | None) -> str | None:
    """Name of the item with this id, or None."""

    for item in items:
        if item.get("id") == item_id:
            return item.get("name")

    return None


def format_dt(value: str | None) -> str:
    """Cairo time, kept left-to-right so digits do not reorder in RTL text."""

    if not value:
        return EMPTY

    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return EMPTY

    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=ZoneInfo("UTC"))

    text = moment.astimezone(_CAIRO).strftime("%Y-%m-%d %H:%M")

    return f"\u2066{text}\u2069"


def truncate(text: str, limit: int) -> str:
    clean = " ".join(text.split())

    return clean if len(clean) <= limit else clean[:limit].rstrip() + "…"