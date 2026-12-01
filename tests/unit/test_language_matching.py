import json
from unittest.mock import MagicMock

import pytest

from pulseflow.agents.classification import (
    ClassificationError,
    classify_ticket,
    normalize_category,
)
from pulseflow.agents.language import (
    detect_language,
    free_text_instruction,
    resolution_instruction,
)
from pulseflow.agents.nodes import resolution_node
from pulseflow.agents.priority import (
    PriorityAssessmentError,
    assess_priority,
    normalize_priority,
)

ARABIC_TICKET = "الإنترنت لا يعمل في قسم الأشعة منذ الصباح"
ENGLISH_TICKET = "The printer in the pharmacy is not working"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (ARABIC_TICKET, "ar"),
        (ENGLISH_TICKET, "en"),
        ("الـ VPN لا يتصل بالشبكة", "ar"),
        ("The الأشعة room has no network", "en"),
        ("1234 !!!", "en"),
        ("", "en"),
    ],
)
def test_detect_language(text, expected):
    assert detect_language(text) == expected


def test_instructions_name_the_requested_language():
    assert "Arabic" in free_text_instruction("ar", "the reasoning")
    assert "English" in free_text_instruction("en", "the reasoning")
    assert "Arabic" in resolution_instruction("ar")
    assert "English" in resolution_instruction("en")


def reply(**fields):
    return json.dumps(fields, ensure_ascii=False)


def test_arabic_ticket_asks_for_arabic_reasoning_but_english_category():
    llm = MagicMock()
    llm.generate.return_value = reply(
        category="Network", confidence=0.9, reasoning="مشكلة في الشبكة"
    )

    result = classify_ticket(ARABIC_TICKET, llm)

    prompt = llm.generate.call_args.kwargs["prompt"]
    assert "Modern Standard Arabic" in prompt
    assert "must stay in English" in prompt
    assert result["category"] == "Network"
    assert result["reasoning"] == "مشكلة في الشبكة"


def test_english_ticket_asks_for_english_reasoning():
    llm = MagicMock()
    llm.generate.return_value = reply(
        category="Facilities", confidence=0.8, reasoning="Printer problem"
    )

    classify_ticket(ENGLISH_TICKET, llm)

    prompt = llm.generate.call_args.kwargs["prompt"]
    assert "in English" in prompt
    assert "Arabic" not in prompt


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("الشبكات", "Network"),
        ("  الفواتير والحسابات المالية ", "Billing"),
        ("network", "Network"),
        ("MEDICAL EQUIPMENT FAILURE", "Medical Equipment Failure"),
        ("Network", "Network"),
    ],
)
def test_translated_or_miscased_categories_are_mapped_back(answer, expected):
    assert normalize_category(answer) == expected

    llm = MagicMock()
    llm.generate.return_value = reply(category=answer, confidence=0.9, reasoning="x")
    assert classify_ticket(ARABIC_TICKET, llm)["category"] == expected


def test_unknown_categories_are_still_rejected():
    llm = MagicMock()
    llm.generate.return_value = reply(
        category="Hardware", confidence=0.9, reasoning="x"
    )

    with pytest.raises(ClassificationError):
        classify_ticket(ARABIC_TICKET, llm)


def test_arabic_ticket_asks_for_arabic_priority_reasoning():
    llm = MagicMock()
    llm.generate.return_value = reply(
        priority="High", confidence=0.9, reasoning="يؤثر على عدة مستخدمين"
    )

    result = assess_priority(ARABIC_TICKET, llm)

    prompt = llm.generate.call_args.kwargs["prompt"]
    assert "Modern Standard Arabic" in prompt
    assert "must stay in English" in prompt
    assert result["priority"] == "High"


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("عالية", "High"),
        ("حرجة", "Critical"),
        ("منخفضة", "Low"),
        ("متوسطة", "Medium"),
        ("high", "High"),
    ],
)
def test_translated_or_miscased_priorities_are_mapped_back(answer, expected):
    assert normalize_priority(answer) == expected

    llm = MagicMock()
    llm.generate.return_value = reply(priority=answer, confidence=0.7, reasoning="x")
    assert assess_priority(ARABIC_TICKET, llm)["priority"] == expected


def test_unknown_priorities_are_still_rejected():
    llm = MagicMock()
    llm.generate.return_value = reply(priority="Urgent", confidence=0.9, reasoning="x")

    with pytest.raises(PriorityAssessmentError):
        assess_priority(ARABIC_TICKET, llm)


@pytest.mark.parametrize(
    ("description", "expected", "unexpected"),
    [
        (ARABIC_TICKET, "Modern Standard Arabic", "in English."),
        (ENGLISH_TICKET, "entire suggestion in English", "Arabic."),
    ],
)
def test_resolution_follows_the_ticket_language(description, expected, unexpected):
    llm = MagicMock()
    llm.generate.return_value = "1. Check the cable."
    state = {
        "description": description,
        "category": "Network",
        "priority": "High",
        "retrieved_context": "Network troubleshooting guide: check the cable.",
    }

    result = resolution_node(state, llm)

    prompt = llm.generate.call_args.kwargs["prompt"]
    assert expected in prompt
    assert unexpected not in prompt
    assert result["suggested_resolution"] == "1. Check the cable."