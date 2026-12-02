import json
from unittest.mock import MagicMock

import httpx
import pytest

from pulseflow.agents.classification import ClassificationError, classify_ticket
from pulseflow.agents.json_utils import parse_model_json, snippet
from pulseflow.agents.priority import PriorityAssessmentError, assess_priority
from pulseflow.llm.client import OllamaClient

ARABIC_TICKET = "الإنترنت لا يعمل في قسم الأشعة منذ الصباح"
ENGLISH_TICKET = "The printer in the pharmacy is not working"


def test_valid_json_is_parsed_as_is():
    text = '{"category": "Network", "confidence": 0.9, "reasoning": "r"}'

    assert parse_model_json(text, value_key="category") == {
        "category": "Network",
        "confidence": 0.9,
        "reasoning": "r",
    }


def test_json_inside_text_and_code_fences_is_found():
    text = (
        "Here you go:\n```json\n"
        '{"priority": "High", "confidence": 1, "reasoning": "r"}'
        "\n```"
    )

    assert parse_model_json(text, value_key="priority")["priority"] == "High"


def test_raw_line_breaks_inside_the_reasoning_are_accepted():
    text = '{"category": "Network", "confidence": 0.9, "reasoning": "سطر أول\nسطر ثان"}'

    result = parse_model_json(text, value_key="category")

    assert result["reasoning"] == "سطر أول\nسطر ثان"


def test_unescaped_quotes_inside_the_reasoning_are_recovered():
    text = (
        '{"category": "Network", "confidence": 0.9, '
        '"reasoning": "تم تصنيف التذكرة ضمن فئة "Network" لأنها تخص الإنترنت"}'
    )

    result = parse_model_json(text, value_key="category")

    assert result["category"] == "Network"
    assert result["confidence"] == 0.9
    assert (
        result["reasoning"] == 'تم تصنيف التذكرة ضمن فئة "Network" لأنها تخص الإنترنت'
    )


def test_reasoning_before_confidence_is_not_swallowing_the_next_field():
    text = (
        '{"priority": "High", "reasoning": "قال "عالية" لأن الأمر عاجل", '
        '"confidence": 0.8}'
    )

    result = parse_model_json(text, value_key="priority")

    assert result["confidence"] == 0.8
    assert result["reasoning"] == 'قال "عالية" لأن الأمر عاجل'


def test_arabic_comma_between_fields_is_tolerated():
    text = '{"category": "Network"، "confidence": 0.9، "reasoning": "سبب"}'

    result = parse_model_json(text, value_key="category")

    assert result == {"category": "Network", "confidence": 0.9, "reasoning": "سبب"}


def test_an_answer_cut_off_inside_the_reasoning_keeps_what_was_written():
    text = (
        '{"category": "Network", "confidence": 0.9, "reasoning": "انقطاع الإنترنت يؤثر'
    )

    result = parse_model_json(text, value_key="category")

    assert result["reasoning"] == "انقطاع الإنترنت يؤثر"


def test_confidence_written_as_text_is_read_when_the_json_is_broken():
    text = (
        '{"category": "Network", "confidence": "0.75", "reasoning": "قال "الشبكة" فقط"}'
    )

    result = parse_model_json(text, value_key="category")

    assert result["confidence"] == 0.75


@pytest.mark.parametrize(
    "text",
    ["", "I cannot help with that.", "[1, 2, 3]", '{"confidence": 0.9'],
)
def test_unusable_answers_return_none(text):
    assert parse_model_json(text, value_key="category") is None


@pytest.mark.parametrize("answer", ["{}", '{"confidence": 0.9}'])
def test_json_without_the_main_value_is_rejected_by_validation(answer):
    llm = MagicMock()
    llm.generate.return_value = answer

    with pytest.raises(ClassificationError):
        classify_ticket("The printer is down", llm)


def test_snippet_is_short_and_single_line():
    text = "line one\n" + "x" * 500

    assert "\n" not in snippet(text)
    assert len(snippet(text)) == 300


def llm_returning(text):
    llm = MagicMock()
    llm.generate.return_value = text
    return llm


def test_classification_survives_unescaped_quotes():
    llm = llm_returning(
        '{"category": "Network", "confidence": 0.9, '
        '"reasoning": "ضمن فئة "Network" بسبب الإنترنت"}'
    )

    result = classify_ticket(ARABIC_TICKET, llm)

    assert result["category"] == "Network"
    assert "Network" in result["reasoning"]


def test_priority_survives_unescaped_quotes():
    llm = llm_returning(
        '{"priority": "High", "confidence": 0.8, "reasoning": "تأثير "كبير" على القسم"}'
    )

    result = assess_priority(ARABIC_TICKET, llm)

    assert result["priority"] == "High"


@pytest.mark.parametrize(
    ("ticket", "expected_tokens"), [(ARABIC_TICKET, 512), (ENGLISH_TICKET, 256)]
)
def test_agents_use_json_mode_and_a_language_aware_token_budget(
    ticket, expected_tokens
):
    for agent, answer in (
        (classify_ticket, '{"category": "Network", "confidence": 1, "reasoning": "r"}'),
        (assess_priority, '{"priority": "High", "confidence": 1, "reasoning": "r"}'),
    ):
        llm = llm_returning(answer)

        agent(ticket, llm)

        kwargs = llm.generate.call_args.kwargs
        assert kwargs["json_mode"] is True
        assert kwargs["num_predict"] == expected_tokens


def test_unusable_classification_answer_is_reported_with_the_raw_text():
    llm = llm_returning("Sorry, I can't classify this ticket.")

    with pytest.raises(ClassificationError, match="can't classify this ticket"):
        classify_ticket(ARABIC_TICKET, llm)


def test_unusable_priority_answer_is_reported_with_the_raw_text():
    llm = llm_returning("Sorry, no.")

    with pytest.raises(PriorityAssessmentError, match="Sorry, no"):
        assess_priority(ARABIC_TICKET, llm)


def ollama_with(handler):
    client = OllamaClient()
    client.client = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def test_client_asks_ollama_for_json_only_when_requested():
    payloads = []

    def handler(request):
        payloads.append(json.loads(request.content))
        return httpx.Response(
            200, json={"message": {"content": "{}"}, "done_reason": "stop"}
        )

    client = ollama_with(handler)

    client.generate("p", json_mode=True)
    client.generate("p")

    assert payloads[0]["format"] == "json"
    assert "format" not in payloads[1]