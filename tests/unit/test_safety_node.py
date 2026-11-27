
from pulseflow.agents.nodes import safety_node


def test_safety_node_passes_with_complete_data():
    state = {
        "description": "The hospital network is down.",
        "category": "Network",
        "priority": "High",
        "retrieved_context": "Network troubleshooting instructions.",
    }

    result = safety_node(state)

    assert result["safety_passed"] is True
    assert result["safety_flags"] == []
    assert result["needs_human_review"] is False


def test_safety_node_flags_missing_description():
    state = {
        "description": "",
        "category": "Network",
        "priority": "High",
        "retrieved_context": "Network troubleshooting instructions.",
    }

    result = safety_node(state)

    assert result["safety_passed"] is False
    assert "Missing ticket description" in result["safety_flags"]
    assert result["needs_human_review"] is True


def test_safety_node_flags_missing_context():
    state = {
        "description": "The hospital network is down.",
        "category": "Network",
        "priority": "High",
        "retrieved_context": "",
    }

    result = safety_node(state)

    assert result["safety_passed"] is False
    assert (
        "No relevant knowledge base context retrieved"
        in result["safety_flags"]
    )
    assert result["needs_human_review"] is True


def test_safety_node_flags_missing_category_and_priority():
    state = {
        "description": "The hospital network is down.",
        "retrieved_context": "Network troubleshooting instructions.",
    }

    result = safety_node(state)

    assert result["safety_passed"] is False
    assert "Ticket category is missing" in result["safety_flags"]
    assert "Ticket priority is missing" in result["safety_flags"]
    assert result["needs_human_review"] is True


def test_safety_node_flags_all_missing_data():
    result = safety_node({})

    assert result["safety_passed"] is False
    assert len(result["safety_flags"]) == 4
    assert result["needs_human_review"] is True
