
from typing import Any

from pulseflow.agents.classification import classify_ticket
from pulseflow.agents.language import detect_language, resolution_instruction
from pulseflow.agents.priority import assess_priority
from pulseflow.agents.state import AgentState
from pulseflow.knowledge_base.retrieval import (
    format_retrieved_context,
    retrieve_relevant_chunks,
)
from pulseflow.llm.client import OllamaClient


def classification_node(
    state: AgentState,
    llm_client: OllamaClient,
) -> dict[str, Any]:
    """Classify a ticket and return the classification results."""

    description = state.get("description", "")

    try:
        result = classify_ticket(
            description=description,
            llm_client=llm_client,
        )

        return {
            "category": result["category"],
            "category_confidence": result["confidence"],
            "category_reasoning": result["reasoning"],
        }

    except Exception as exc:
        return {
            "errors": [f"Classification failed: {exc}"],
            "needs_human_review": True,
            "status": "classification_failed",
        }


def priority_node(
    state: AgentState,
    llm_client: OllamaClient,
) -> dict[str, Any]:
    """Assess ticket priority and return the assessment results."""

    description = state.get("description", "")

    try:
        result = assess_priority(
            description=description,
            llm_client=llm_client,
        )

        return {
            "priority": result["priority"],
            "priority_confidence": result["confidence"],
            "priority_reasoning": result["reasoning"],
        }

    except Exception as exc:
        return {
            "errors": [f"Priority assessment failed: {exc}"],
            "needs_human_review": True,
            "status": "priority_assessment_failed",
        }


def retrieval_node(state: AgentState) -> dict[str, Any]:
    """Retrieve relevant knowledge base chunks for a ticket."""

    description = state.get("description", "")

    try:
        retrieved_chunks = retrieve_relevant_chunks(
            description,
            top_k=5,
        )

        retrieved_context = format_retrieved_context(
            retrieved_chunks
        )

        return {
            "retrieved_chunks": retrieved_chunks,
            "retrieved_context": retrieved_context,
        }

    except Exception as exc:
        return {
            "retrieved_chunks": [],
            "retrieved_context": "",
            "errors": [f"Knowledge retrieval failed: {exc}"],
            "needs_human_review": True,
            "status": "retrieval_failed",
        }


def safety_node(state: AgentState) -> dict[str, Any]:
    """Check whether the retrieved context is sufficient."""

    safety_flags: list[str] = []

    description = state.get("description", "").strip()
    retrieved_context = state.get("retrieved_context", "").strip()

    if not description:
        safety_flags.append("Missing ticket description")

    if not retrieved_context:
        safety_flags.append(
            "No relevant knowledge base context retrieved"
        )

    if not state.get("category"):
        safety_flags.append("Ticket category is missing")

    if not state.get("priority"):
        safety_flags.append("Ticket priority is missing")

    needs_human_review = bool(safety_flags)

    return {
        "safety_flags": safety_flags,
        "safety_passed": not needs_human_review,
        "needs_human_review": needs_human_review,
    }


def resolution_node(
    state: AgentState,
    llm_client: OllamaClient,
) -> dict[str, Any]:
    """Generate a resolution suggestion grounded in retrieved knowledge."""

    description = state.get("description", "").strip()
    context = state.get("retrieved_context", "").strip()

    if not description or not context:
        return {
            "suggested_resolution": "",
            "needs_human_review": True,
            "status": "resolution_context_missing",
            "errors": [
                "Cannot generate a resolution without ticket details "
                "and knowledge context."
            ],
        }

    system_prompt = """
You are a hospital IT support resolution assistant.

Your task is to suggest technical solutions for IT support tickets.

Rules:
1. Use only the information provided in the knowledge base context.
2. Never invent procedures, commands, configurations, or policies.
3. Do not provide medical diagnosis or treatment instructions.
4. Do not recommend actions that could compromise security or patient safety.
5. If the context does not contain enough information, say so.
6. Keep the suggestion clear and actionable.
7. A human IT specialist must review the suggestion before execution.
8. Write in the language requested in the prompt.

Return a concise resolution suggestion in Markdown.
"""

    language = detect_language(description)

    prompt = f"""
Ticket description:
{description}

Category:
{state.get("category", "Unknown")}

Priority:
{state.get("priority", "Unknown")}

Knowledge base context:
{context}

Generate a resolution suggestion based strictly on the context.
{resolution_instruction(language)}
"""

    try:
        suggestion = llm_client.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            # Arabic needs many more tokens than English for the same text.
            num_predict=1024 if language == "ar" else 512,
        )

        suggestion = suggestion.strip()

        if not suggestion:
            raise ValueError(
                "The LLM returned an empty resolution suggestion."
            )

        return {
            "suggested_resolution": suggestion,
            "needs_human_review": True,
            "status": "awaiting_human_review",
        }

    except Exception as exc:
        return {
            "suggested_resolution": "",
            "needs_human_review": True,
            "status": "resolution_generation_failed",
            "errors": [f"Resolution generation failed: {exc}"],
        }