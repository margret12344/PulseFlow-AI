from unittest.mock import Mock

import pytest

from pulseflow.agents.classification import (
    CATEGORIES,
    ClassificationError,
    classify_ticket,
)


@pytest.fixture
def llm_client():
    return Mock()


def test_classify_network_ticket(llm_client):
    llm_client.generate.return_value = """
    {
        "category": "Network",
        "confidence": 0.95,
        "reasoning": "The user cannot connect to the hospital network."
    }
    """

    result = classify_ticket(
        "The hospital network is not working.",
        llm_client,
    )

    assert result["category"] == "Network"
    assert result["confidence"] == 0.95
    assert result["reasoning"]


def test_classify_software_ticket(llm_client):
    llm_client.generate.return_value = """
    {
        "category": "Software Failure",
        "confidence": 0.91,
        "reasoning": "The application crashes."
    }
    """

    result = classify_ticket(
        "The hospital application crashes when opened.",
        llm_client,
    )

    assert result["category"] == "Software Failure"


def test_empty_description_raises_error(llm_client):
    with pytest.raises(ValueError):
        classify_ticket("", llm_client)

    llm_client.generate.assert_not_called()


def test_invalid_category_raises_error(llm_client):
    llm_client.generate.return_value = """
    {
        "category": "Hardware",
        "confidence": 0.9,
        "reasoning": "Hardware issue."
    }
    """

    with pytest.raises(ClassificationError):
        classify_ticket("Computer issue", llm_client)


def test_invalid_confidence_raises_error(llm_client):
    llm_client.generate.return_value = """
    {
        "category": "Network",
        "confidence": 1.5,
        "reasoning": "Network issue."
    }
    """

    with pytest.raises(ClassificationError):
        classify_ticket("Network issue", llm_client)


def test_invalid_json_raises_error(llm_client):
    llm_client.generate.return_value = "Invalid response"

    with pytest.raises(ClassificationError):
        classify_ticket("Network issue", llm_client)


def test_all_categories_are_defined():
    assert len(CATEGORIES) == 6
    assert "Network" in CATEGORIES