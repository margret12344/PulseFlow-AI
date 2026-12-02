from unittest.mock import MagicMock

import pytest

from pulseflow.agents.nodes import resolution_node

ARABIC_TICKET = "الـ VPN لا يتصل من المنزل"
ENGLISH_TICKET = "The VPN does not connect from home"


def generate_kwargs(description):
    llm = MagicMock()
    llm.generate.return_value = "1. Check the cable."
    state = {
        "description": description,
        "category": "Network",
        "priority": "High",
        "retrieved_context": "VPN troubleshooting guide.",
    }

    resolution_node(state, llm)

    return llm.generate.call_args.kwargs


@pytest.mark.parametrize(
    ("ticket", "expected_tokens"),
    [(ARABIC_TICKET, 1024), (ENGLISH_TICKET, 512)],
)
def test_resolution_token_budget_depends_on_the_language(ticket, expected_tokens):
    assert generate_kwargs(ticket)["num_predict"] == expected_tokens


@pytest.mark.parametrize("ticket", [ARABIC_TICKET, ENGLISH_TICKET])
def test_resolution_prompt_asks_for_a_short_answer(ticket):
    assert "at most 6" in generate_kwargs(ticket)["prompt"]