
from typing import Any

from langgraph.graph import END, START, StateGraph

from pulseflow.agents.nodes import (
    classification_node,
    priority_node,
    resolution_node,
    retrieval_node,
    safety_node,
)
from pulseflow.agents.state import AgentState
from pulseflow.llm.client import OllamaClient


def create_agent_graph(llm_client: OllamaClient) -> Any:
    builder = StateGraph(AgentState)

    def run_classification(state: AgentState) -> dict[str, Any]:
        return classification_node(state, llm_client)

    def run_priority(state: AgentState) -> dict[str, Any]:
        return priority_node(state, llm_client)

    def run_resolution(state: AgentState) -> dict[str, Any]:
        return resolution_node(state, llm_client)

    def human_review_node(state: AgentState) -> dict[str, Any]:
        return {
            "needs_human_review": True,
            "status": state.get("status") or "human_review_required",
        }

    def route_after_safety(state: AgentState) -> str:
        if state.get("safety_passed", False):
            return "resolution"
        return "human_review"

    builder.add_node("classification", run_classification)
    builder.add_node("priority", run_priority)
    builder.add_node("retrieval", retrieval_node)
    builder.add_node("safety", safety_node)
    builder.add_node("resolution", run_resolution)
    builder.add_node("human_review", human_review_node)

    builder.add_edge(START, "classification")
    builder.add_edge("classification", "priority")
    builder.add_edge("priority", "retrieval")
    builder.add_edge("retrieval", "safety")

    builder.add_conditional_edges(
        "safety",
        route_after_safety,
        {
            "resolution": "resolution",
            "human_review": "human_review",
        },
    )

    builder.add_edge("resolution", "human_review")
    builder.add_edge("human_review", END)

    return builder.compile()
