
import json
from unittest.mock import MagicMock

import pytest

from pulseflow.agents.priority import (
    PRIORITIES,
    PriorityAssessmentError,
    assess_priority,
)


@pytest.fixture
def llm_client():
    return MagicMock()


def mock_response(
    priority="High",
    confidence=0.95,
    reasoning="Significant service impact",
):
    return json.dumps(
        {
            "priority": priority,
            "confidence": confidence,
            "reasoning": reasoning,
        }
    )


@pytest.mark.parametrize("priority", PRIORITIES)
def test_assess_priority_valid_response(llm_client, priority):
    llm_client.generate.return_value = mock_response(priority=priority)

    result = assess_priority(
        description="The hospital system is experiencing an issue.",
        llm_client=llm_client,
    )

    assert result["priority"] == priority
    assert result["confidence"] == 0.95
    assert result["reasoning"] == "Significant service impact"
    llm_client.generate.assert_called_once()


def test_assess_priority_empty_description(llm_client):
    with pytest.raises(ValueError):
        assess_priority("", llm_client)

    llm_client.generate.assert_not_called()


def test_assess_priority_invalid_priority(llm_client):
    llm_client.generate.return_value = mock_response(priority="Urgent")

    with pytest.raises(PriorityAssessmentError):
        assess_priority("System is not working.", llm_client)


@pytest.mark.parametrize("confidence", [-0.1, 1.1, True, "high"])
def test_assess_priority_invalid_confidence(llm_client, confidence):
    llm_client.generate.return_value = mock_response(
        confidence=confidence
    )

    with pytest.raises(PriorityAssessmentError):
        assess_priority("System is not working.", llm_client)


def test_assess_priority_invalid_json(llm_client):
    llm_client.generate.return_value = "This is not valid JSON"

    with pytest.raises(PriorityAssessmentError):
        assess_priority("System is not working.", llm_client)


def test_assess_priority_missing_reasoning(llm_client):
    llm_client.generate.return_value = json.dumps(
        {
            "priority": "High",
            "confidence": 0.9,
            "reasoning": "",
        }
    )

    with pytest.raises(PriorityAssessmentError):
        assess_priority("System is not working.", llm_client)
