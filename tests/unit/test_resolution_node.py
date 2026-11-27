
from unittest.mock import MagicMock

import pytest

from pulseflow.agents.nodes import resolution_node


@pytest.fixture
def llm_client():
    client = MagicMock()
    client.generate.return_value = (
        "1. Check the network connection.\n"
        "2. Follow the documented troubleshooting steps."
    )
    return client


@pytest.fixture
def valid_state():
    return {
        "description": "The hospital network is down.",
        "category": "Network",
        "priority": "High",
        "retrieved_context": (
            "Network troubleshooting guide: "
            "Check the network connection and router status."
        ),
    }


def test_resolution_node_success(llm_client, valid_state):
    result = resolution_node(valid_state, llm_client)

    assert result["suggested_resolution"] != ""
    assert result["needs_human_review"] is True
    assert result["status"] == "awaiting_human_review"

    llm_client.generate.assert_called_once()


@pytest.mark.parametrize(
    "field",
    ["description", "retrieved_context"],
)
def test_resolution_node_missing_context(
    llm_client,
    valid_state,
    field,
):
    valid_state[field] = ""

    result = resolution_node(valid_state, llm_client)

    assert result["suggested_resolution"] == ""
    assert result["needs_human_review"] is True
    assert result["status"] == "resolution_context_missing"
    assert result["errors"]

    llm_client.generate.assert_not_called()


def test_resolution_node_empty_llm_response(
    llm_client,
    valid_state,
):
    llm_client.generate.return_value = "   "

    result = resolution_node(valid_state, llm_client)

    assert result["suggested_resolution"] == ""
    assert result["needs_human_review"] is True
    assert result["status"] == "resolution_generation_failed"
    assert "Resolution generation failed" in result["errors"][0]


def test_resolution_node_llm_failure(
    llm_client,
    valid_state,
):
    llm_client.generate.side_effect = RuntimeError(
        "Ollama connection failed"
    )

    result = resolution_node(valid_state, llm_client)

    assert result["suggested_resolution"] == ""
    assert result["needs_human_review"] is True
    assert result["status"] == "resolution_generation_failed"
    assert "Resolution generation failed" in result["errors"][0]


def test_resolution_node_uses_knowledge_context(
    llm_client,
    valid_state,
):
    resolution_node(valid_state, llm_client)

    call_args = llm_client.generate.call_args

    assert valid_state["description"] in call_args.kwargs["prompt"]
    assert valid_state["retrieved_context"] in call_args.kwargs["prompt"]
    assert call_args.kwargs["num_predict"] == 512

