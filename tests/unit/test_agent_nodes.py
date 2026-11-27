
from unittest.mock import MagicMock

from pulseflow.agents import nodes


def test_classification_node_success(monkeypatch):
    mock_classify = MagicMock(
        return_value={
            "category": "Network",
            "confidence": 0.95,
            "reasoning": "Network connectivity issue",
        }
    )
    monkeypatch.setattr(nodes, "classify_ticket", mock_classify)

    state = {"description": "The hospital network is down."}
    llm_client = MagicMock()

    result = nodes.classification_node(state, llm_client)

    assert result["category"] == "Network"
    assert result["category_confidence"] == 0.95
    assert result["category_reasoning"] == "Network connectivity issue"

    mock_classify.assert_called_once_with(
        description=state["description"],
        llm_client=llm_client,
    )


def test_classification_node_failure(monkeypatch):
    monkeypatch.setattr(
        nodes,
        "classify_ticket",
        MagicMock(side_effect=ValueError("Invalid description")),
    )

    result = nodes.classification_node(
        {"description": "Test ticket"},
        MagicMock(),
    )

    assert result["needs_human_review"] is True
    assert result["status"] == "classification_failed"
    assert len(result["errors"]) == 1
    assert "Classification failed" in result["errors"][0]


def test_priority_node_success(monkeypatch):
    mock_assess = MagicMock(
        return_value={
            "priority": "Critical",
            "confidence": 0.98,
            "reasoning": "Major service outage",
        }
    )
    monkeypatch.setattr(nodes, "assess_priority", mock_assess)

    state = {"description": "The entire hospital network is down."}
    llm_client = MagicMock()

    result = nodes.priority_node(state, llm_client)

    assert result["priority"] == "Critical"
    assert result["priority_confidence"] == 0.98
    assert result["priority_reasoning"] == "Major service outage"

    mock_assess.assert_called_once_with(
        description=state["description"],
        llm_client=llm_client,
    )


def test_priority_node_failure(monkeypatch):
    monkeypatch.setattr(
        nodes,
        "assess_priority",
        MagicMock(side_effect=ValueError("Invalid description")),
    )

    result = nodes.priority_node(
        {"description": "Test ticket"},
        MagicMock(),
    )

    assert result["needs_human_review"] is True
    assert result["status"] == "priority_assessment_failed"
    assert len(result["errors"]) == 1
    assert "Priority assessment failed" in result["errors"][0]
