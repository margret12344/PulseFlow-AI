
from unittest.mock import MagicMock

from pulseflow.agents import nodes


def test_retrieval_node_success(monkeypatch):
    mock_chunks = [
        {"content": "Network troubleshooting guide"},
        {"content": "Router configuration steps"},
    ]

    mock_retrieve = MagicMock(return_value=mock_chunks)
    mock_format = MagicMock(return_value="Retrieved knowledge context")

    monkeypatch.setattr(
        nodes,
        "retrieve_relevant_chunks",
        mock_retrieve,
    )
    monkeypatch.setattr(
        nodes,
        "format_retrieved_context",
        mock_format,
    )

    state = {"description": "Hospital network is down."}

    result = nodes.retrieval_node(state)

    assert result["retrieved_chunks"] == mock_chunks
    assert result["retrieved_context"] == "Retrieved knowledge context"

    mock_retrieve.assert_called_once_with(
        "Hospital network is down.",
        top_k=5,
    )
    mock_format.assert_called_once_with(mock_chunks)


def test_retrieval_node_failure(monkeypatch):
    monkeypatch.setattr(
        nodes,
        "retrieve_relevant_chunks",
        MagicMock(side_effect=RuntimeError("Chroma unavailable")),
    )

    result = nodes.retrieval_node(
        {"description": "Hospital network is down."}
    )

    assert result["retrieved_chunks"] == []
    assert result["retrieved_context"] == ""
    assert result["needs_human_review"] is True
    assert result["status"] == "retrieval_failed"
    assert "Knowledge retrieval failed" in result["errors"][0]
