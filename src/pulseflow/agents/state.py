
from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    """
    Shared state passed between PulseFlow AI agents.
    """

    # Ticket information
    ticket_id: int
    description: str

    # Classification results
    category: str
    category_confidence: float
    category_reasoning: str

    # Priority assessment results
    priority: str
    priority_confidence: float
    priority_reasoning: str

    # Knowledge base retrieval
    retrieved_chunks: list[dict[str, Any]]
    retrieved_context: str

    # Safety checks
    safety_flags: list[str]
    safety_passed: bool

    # Resolution suggestion
    suggested_resolution: str

    # Human review
    needs_human_review: bool

    # Workflow tracking
    errors: list[str]
    status: str
