"""Run the agent graph for a ticket and persist what it produced.

The graph only produces *suggestions* (category, priority, resolution).
Nothing in this module changes the ticket itself: the suggestions are stored
as a ``TicketAnalysis`` and applied to the ticket only after a human reviews
them (see ``pulseflow.api.reviews``).

``run_ticket_analysis`` is designed to be used as a FastAPI background task:
it never raises. Any failure is logged and, when possible, recorded as a
failed analysis so support staff can see that the AI did not help and triage
the ticket manually.
"""

import json
import os
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select

from pulseflow.core.logging import get_logger
from pulseflow.database.models.ai_processing import (
    AgentRun,
    AgentStep,
    TicketAnalysis,
)
from pulseflow.database.models.hospital import Category
from pulseflow.database.models.tickets import Ticket, TicketEvent

logger = get_logger(__name__)

GRAPH_AGENT_NAME = "ticket_triage_graph"
_FALSE_VALUES = {"0", "false", "no", "off"}


def analysis_enabled() -> bool:
    """AI analysis is on unless AI_ANALYSIS_ENABLED is set to a false value."""

    value = os.getenv("AI_ANALYSIS_ENABLED", "true")
    return value.strip().lower() not in _FALSE_VALUES


def _jsonable(value: Any) -> Any:
    return json.loads(json.dumps(value, default=str))


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _confidence(state: dict[str, Any]) -> float | None:
    """Overall confidence = the weakest of the confidences we have."""

    values = [
        state[key]
        for key in ("category_confidence", "priority_confidence")
        if _is_number(state.get(key))
    ]

    if not values:
        return None

    return max(0.0, min(1.0, float(min(values))))


def _reasoning(state: dict[str, Any]) -> str | None:
    parts = []

    if state.get("category_reasoning"):
        parts.append(f"Category: {state['category_reasoning']}")

    if state.get("priority_reasoning"):
        parts.append(f"Priority: {state['priority_reasoning']}")

    return "\n".join(parts) or None


def _summarize_update(node_name: str, update: dict[str, Any]) -> dict[str, Any]:
    """Keep agent steps small: no full chunk text or duplicated resolution."""

    if node_name == "retrieval":
        chunks = update.get("retrieved_chunks") or []
        return {
            "chunks": [
                {
                    "chunk_id": chunk.get("chunk_id"),
                    "similarity_score": chunk.get("similarity_score"),
                }
                for chunk in chunks
                if isinstance(chunk, dict)
            ],
            "errors": update.get("errors", []),
        }

    summary = dict(update)

    if node_name == "resolution":
        resolution = summary.pop("suggested_resolution", "") or ""
        summary["suggested_resolution_chars"] = len(resolution)

    return summary


def _build_default_graph() -> tuple[Any, Any, str | None]:
    # Imported lazily: these pull in sentence-transformers and ChromaDB,
    # which the rest of the API does not need at import time.
    from pulseflow.agents.graph import create_agent_graph
    from pulseflow.llm.client import OLLAMA_BASE_URL, OllamaClient

    client = OllamaClient(base_url=os.getenv("LLM_BASE_URL") or OLLAMA_BASE_URL)
    return create_agent_graph(client), client, client.settings.model


def _run_graph(
    graph: Any | None,
    ticket_id: uuid.UUID,
    description: str,
    model_name: str | None,
) -> tuple[dict[str, Any], list[tuple[str, dict[str, Any]]], list[str], str | None]:
    """Stream the graph so every node becomes a recorded agent step."""

    state: dict[str, Any] = {
        "ticket_id": str(ticket_id),
        "description": description,
    }
    steps: list[tuple[str, dict[str, Any]]] = []
    errors: list[str] = []
    client = None

    try:
        if graph is None:
            graph, client, model_name = _build_default_graph()

        for event in graph.stream(dict(state), stream_mode="updates"):
            for node_name, update in event.items():
                update = update or {}
                steps.append((node_name, update))
                errors.extend(update.get("errors") or [])
                state.update(
                    {key: value for key, value in update.items() if key != "errors"}
                )

    except Exception as exc:
        logger.exception("agent_graph_failed", ticket_id=str(ticket_id))
        errors.append(f"Agent graph failed: {exc}")

    finally:
        if client is not None:
            client.close()

    return state, steps, errors, model_name


def _default_persist_chunks(analysis_id: uuid.UUID, chunks: list[dict]) -> None:
    from pulseflow.knowledge_base.persistence import persist_retrieved_chunks

    persist_retrieved_chunks(analysis_id, chunks)


def run_ticket_analysis(
    ticket_id: uuid.UUID | str | None,
    *,
    session_factory: Callable[[], Any] | None = None,
    graph: Any | None = None,
    model_name: str | None = None,
    persist_chunks: Callable[[uuid.UUID, list[dict]], None] | None = None,
) -> uuid.UUID | None:
    """Analyse a ticket and store the result. Returns the analysis id.

    Never raises: returns None if nothing was stored.
    """

    if ticket_id is None:
        return None

    try:
        return _run_ticket_analysis(
            ticket_id,
            session_factory=session_factory,
            graph=graph,
            model_name=model_name,
            persist_chunks=persist_chunks,
        )
    except Exception:
        logger.exception("ticket_analysis_failed", ticket_id=str(ticket_id))
        return None


def _run_ticket_analysis(
    ticket_id: uuid.UUID | str,
    *,
    session_factory: Callable[[], Any] | None,
    graph: Any | None,
    model_name: str | None,
    persist_chunks: Callable[[uuid.UUID, list[dict]], None] | None,
) -> uuid.UUID | None:
    ticket_uuid = (
        ticket_id if isinstance(ticket_id, uuid.UUID) else uuid.UUID(str(ticket_id))
    )

    if session_factory is None:
        from pulseflow.api.dependencies import SessionLocal

        session_factory = SessionLocal

    # Read the ticket, then release the connection before the slow LLM calls.
    with session_factory() as session:
        ticket = session.get(Ticket, ticket_uuid)

        if ticket is None:
            logger.warning("analysis_ticket_not_found", ticket_id=str(ticket_uuid))
            return None

        if ticket.status == "Closed":
            logger.info("analysis_skipped_closed_ticket", ticket_id=str(ticket_uuid))
            return None

        description = ticket.description

    started_at = datetime.now(UTC)
    state, steps, errors, model_name = _run_graph(
        graph, ticket_uuid, description, model_name
    )
    finished_at = datetime.now(UTC)

    category_name = state.get("category")
    priority = state.get("priority")
    retrieved_chunks = state.get("retrieved_chunks") or []

    with session_factory() as session:
        with session.begin():
            category_id = None

            if category_name:
                category_id = session.scalar(
                    select(Category.id).where(Category.name == category_name)
                )

            analysis = TicketAnalysis(
                id=uuid.uuid4(),
                ticket_id=ticket_uuid,
                predicted_category_id=category_id,
                predicted_priority=priority,
                confidence_score=_confidence(state),
                reasoning=_reasoning(state),
                extracted_data=_jsonable(
                    {
                        "category": category_name,
                        "category_matched": category_id is not None,
                        "category_confidence": state.get("category_confidence"),
                        "priority_confidence": state.get("priority_confidence"),
                        "category_reasoning": state.get("category_reasoning"),
                        "priority_reasoning": state.get("priority_reasoning"),
                        "suggested_resolution": state.get("suggested_resolution"),
                        "safety_flags": state.get("safety_flags", []),
                        "safety_passed": state.get("safety_passed", False),
                        "needs_human_review": True,
                        "errors": errors,
                    }
                ),
                model_name=model_name,
            )
            session.add(analysis)
            session.flush()

            run = AgentRun(
                id=uuid.uuid4(),
                analysis_id=analysis.id,
                agent_name=GRAPH_AGENT_NAME,
                status="failed" if errors else "completed",
                input_data=_jsonable(
                    {"ticket_id": str(ticket_uuid), "description": description}
                ),
                output_data=_jsonable(
                    {
                        "category": category_name,
                        "priority": priority,
                        "safety_flags": state.get("safety_flags", []),
                        "status": state.get("status"),
                        "errors": errors,
                    }
                ),
                error_message="; ".join(errors) or None,
                started_at=started_at,
                finished_at=finished_at,
            )
            session.add(run)
            session.flush()

            for node_name, update in steps:
                session.add(
                    AgentStep(
                        id=uuid.uuid4(),
                        agent_run_id=run.id,
                        step_name=node_name,
                        status="failed" if update.get("errors") else "completed",
                        step_output=_jsonable(_summarize_update(node_name, update)),
                    )
                )

            session.add(
                TicketEvent(
                    id=uuid.uuid4(),
                    ticket_id=ticket_uuid,
                    actor_id=None,
                    event_type="ai_analysis_created",
                    old_values=None,
                    new_values=_jsonable(
                        {
                            "analysis_id": str(analysis.id),
                            "predicted_category": category_name,
                            "predicted_priority": priority,
                            "had_errors": bool(errors),
                        }
                    ),
                )
            )

            analysis_id = analysis.id

    if retrieved_chunks:
        try:
            (persist_chunks or _default_persist_chunks)(analysis_id, retrieved_chunks)
        except Exception:
            logger.exception(
                "retrieved_chunks_not_persisted", analysis_id=str(analysis_id)
            )

    logger.info(
        "ticket_analysis_completed",
        ticket_id=str(ticket_uuid),
        analysis_id=str(analysis_id),
        had_errors=bool(errors),
    )

    return analysis_id