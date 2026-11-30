from __future__ import annotations

import re

from pulseflow_ui.labels import status_label

DETAIL_MESSAGES = {
    "Incorrect email or password.": "البريد الإلكتروني أو كلمة المرور غير صحيحة.",
    "Could not validate credentials.": "انتهت الجلسة، سجّل الدخول من جديد.",
    "Ticket not found.": "التذكرة غير موجودة.",
    "Location not found.": "الموقع غير موجود.",
    "Department not found.": "القسم غير موجود.",
    "Category not found.": "الفئة غير موجودة.",
    "Analysis not found.": "اقتراح الذكاء الاصطناعي غير موجود.",
    "No AI analysis is available for this ticket yet.": (
        "لا يوجد اقتراح من الذكاء الاصطناعي لهذه التذكرة بعد."
    ),
    "This analysis has already been reviewed.": "تمت مراجعة هذا الاقتراح من قبل.",
    "A newer analysis exists. Review the latest one.": (
        "يوجد اقتراح أحدث لهذه التذكرة، راجع الأحدث."
    ),
    "Closed tickets cannot be edited.": "لا يمكن تعديل تذكرة مغلقة.",
    "Closed tickets cannot be reviewed.": "لا يمكن مراجعة تذكرة مغلقة.",
    "Closed tickets cannot be analysed.": "لا يمكن تحليل تذكرة مغلقة.",
    "Only Open or Assigned tickets can be assigned.": (
        "يمكن تعيين التذاكر المفتوحة أو المعيّنة فقط."
    ),
    "AI analysis is disabled.": "تحليل الذكاء الاصطناعي متوقف حالياً.",
    "The analysis has no suggestion to approve. Correct or reject it instead.": (
        "لا يحتوي الاقتراح على تصنيف أو أولوية للموافقة عليها، صحّحه أو ارفضه."
    ),
    "Ticket access is not permitted.": "حسابك لا يملك صلاحية الوصول للتذاكر.",
    "Ticket updates require support or administrator access.": (
        "هذه العملية تحتاج صلاحية الدعم الفني أو المسؤول."
    ),
}

STATUS_CHANGE = re.compile(r"^Cannot change status from (.+) to (.+)\.$")

FALLBACK_BY_STATUS = {
    0: "تعذّر الاتصال بالخادم. تأكد من الاتصال وحاول مرة أخرى.",
    401: "انتهت الجلسة، سجّل الدخول من جديد.",
    403: "ليس لديك صلاحية لتنفيذ هذه العملية.",
    404: "العنصر المطلوب غير موجود.",
    409: "لا يمكن تنفيذ العملية في الحالة الحالية.",
    422: "البيانات المُدخلة غير صالحة.",
    503: "الخدمة غير متاحة حالياً، حاول بعد قليل.",
}


def describe_error(status: int, detail: object) -> str:
    if isinstance(detail, str):
        known = DETAIL_MESSAGES.get(detail)

        if known:
            return known

        change = STATUS_CHANGE.match(detail)

        if change:
            old, new = (status_label(part) for part in change.groups())

            return f"لا يمكن تغيير الحالة من «{old}» إلى «{new}»."

    if status in FALLBACK_BY_STATUS:
        return FALLBACK_BY_STATUS[status]

    if status >= 500:
        return "حدث خطأ في الخادم، حاول مرة أخرى."

    return "تعذّر تنفيذ الطلب، حاول مرة أخرى."