
import pytest

from pulseflow.agents.graph import create_agent_graph
from pulseflow.llm.client import OllamaClient


@pytest.mark.integration
def test_agent_workflow_with_real_ollama():
    llm_client = OllamaClient()
    agent = create_agent_graph(llm_client)

    result = agent.invoke(
        {
            "ticket_id": 9001,
            "description": (
                "The hospital network connection is unavailable "
                "in the administration department. "
                "Staff cannot access the internal IT system."
            ),
        }
    )

    assert result["ticket_id"] == 9001
    assert result.get("category") in {
        "Software Failure",
        "Facilities",
        "Medical Equipment Failure",
        "Network",
        "Access/Permissions",
        "Billing",
    }
    assert result.get("priority") in {
        "Low",
        "Medium",
        "High",
        "Critical",
    }

    assert result.get("needs_human_review") is True

    if result.get("safety_passed"):
        assert result.get("suggested_resolution")
        assert result.get("status") == "awaiting_human_review"
    else:
        assert not result.get("suggested_resolution")
        assert result.get("status") == "human_review_required"
