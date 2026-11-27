
from unittest.mock import MagicMock

from pulseflow.agents import graph
from pulseflow.agents.graph import create_agent_graph


def test_agent_graph_executes_all_nodes(monkeypatch):
    mock_classification = MagicMock(
        return_value={
            "category": "Network",
            "category_confidence": 0.95,
            "category_reasoning": "Network connectivity issue",
        }
    )

    mock_priority = MagicMock(
        return_value={
            "priority": "High",
            "priority_confidence": 0.90,
            "priority_reasoning": "Major service impact",
        }
    )

    mock_retrieval = MagicMock(
        return_value={
            "retrieved_chunks": [{"content": "Network guide"}],
            "retrieved_context": "Network troubleshooting guide",
        }
    )

    mock_safety = MagicMock(
        return_value={
            "safety_flags": [],
            "safety_passed": True,
            "needs_human_review": False,
        }
    )

    mock_resolution = MagicMock(
        return_value={
            "suggested_resolution": "Check network connectivity.",
            "needs_human_review": True,
            "status": "awaiting_human_review",
        }
    )

    monkeypatch.setattr(graph, "classification_node", mock_classification)
    monkeypatch.setattr(graph, "priority_node", mock_priority)
    monkeypatch.setattr(graph, "retrieval_node", mock_retrieval)
    monkeypatch.setattr(graph, "safety_node", mock_safety)
    monkeypatch.setattr(graph, "resolution_node", mock_resolution)

    agent = create_agent_graph(MagicMock())

    result = agent.invoke(
        {
            "ticket_id": 1,
            "description": "The hospital network is down.",
        }
    )

    assert result["category"] == "Network"
    assert result["priority"] == "High"
    assert result["retrieved_context"] == "Network troubleshooting guide"
    assert result["safety_passed"] is True
    assert result["suggested_resolution"] == "Check network connectivity."
    assert result["needs_human_review"] is True
    assert result["status"] == "awaiting_human_review"

    mock_classification.assert_called_once()
    mock_priority.assert_called_once()
    mock_retrieval.assert_called_once()
    mock_safety.assert_called_once()
    mock_resolution.assert_called_once()


def test_agent_graph_routes_unsafe_ticket_to_human_review(monkeypatch):
    mock_safety = MagicMock(
        return_value={
            "safety_flags": ["No relevant knowledge base context retrieved"],
            "safety_passed": False,
            "needs_human_review": True,
        }
    )

    mock_resolution = MagicMock()

    monkeypatch.setattr(graph, "classification_node", MagicMock(
        return_value={"category": "Network"}
    ))
    monkeypatch.setattr(graph, "priority_node", MagicMock(
        return_value={"priority": "High"}
    ))
    monkeypatch.setattr(graph, "retrieval_node", MagicMock(
        return_value={"retrieved_context": ""}
    ))
    monkeypatch.setattr(graph, "safety_node", mock_safety)
    monkeypatch.setattr(graph, "resolution_node", mock_resolution)

    agent = create_agent_graph(MagicMock())

    result = agent.invoke(
        {
            "ticket_id": 2,
            "description": "Network is unavailable.",
        }
    )

    assert result["safety_passed"] is False
    assert result["needs_human_review"] is True
    assert result["status"] == "human_review_required"

    mock_resolution.assert_not_called()


def test_agent_graph_preserves_ticket_information(monkeypatch):
    monkeypatch.setattr(
        graph,
        "classification_node",
        MagicMock(return_value={"category": "Software Failure"}),
    )
    monkeypatch.setattr(
        graph,
        "priority_node",
        MagicMock(return_value={"priority": "Medium"}),
    )
    monkeypatch.setattr(
        graph,
        "retrieval_node",
        MagicMock(return_value={"retrieved_context": "Software guide"}),
    )
    monkeypatch.setattr(
        graph,
        "safety_node",
        MagicMock(
            return_value={
                "safety_passed": True,
                "safety_flags": [],
            }
        ),
    )
    monkeypatch.setattr(
        graph,
        "resolution_node",
        MagicMock(
            return_value={
                "suggested_resolution": "Restart the application.",
                "needs_human_review": True,
                "status": "awaiting_human_review",
            }
        ),
    )

    agent = create_agent_graph(MagicMock())

    result = agent.invoke(
        {
            "ticket_id": 123,
            "description": "Application is not responding.",
        }
    )

    assert result["ticket_id"] == 123
    assert result["description"] == "Application is not responding."
    assert result["category"] == "Software Failure"
    assert result["suggested_resolution"] == "Restart the application."
