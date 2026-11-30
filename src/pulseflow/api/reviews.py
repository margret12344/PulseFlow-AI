import uuid
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, aliased

import pulseflow.database.models  # noqa: F401
from pulseflow.agents.runner import analysis_enabled, run_ticket_analysis
from pulseflow.api.dependencies import get_db
from pulseflow.api.schemas import (
    AnalysisDetailRead,
    AnalysisQueued,
    AnalysisRead,
    ReviewCreate,
    ReviewRead,
)
from pulseflow.api.ticket_permissions import (
    TicketAccess,
    require_ticket_editor,
    ticket_read_condition,
)
from pulseflow.database.models.ai_processing import TicketAnalysis
from pulseflow.database.models.hospital import Category
from pulseflow.database.models.reviews import HumanReview
from pulseflow.database.models.tickets import Ticket, TicketEvent

router = APIRouter(tags=["AI Review"])

Database = Annotated[Session, Depends(get_db)]
Editor = Annotated[TicketAccess, Depends(require_ticket_editor)]


def _as_json_value(value: object) -> object:
    return str(value) if isinstance(value, UUID) else value


@router.get(
    "/tickets/{ticket_id}/analysis",
    response_model=AnalysisDetailRead,
)
def get_latest_analysis(
    ticket_id: UUID,
    db: Database,
    access: Editor,
) -> AnalysisDetailRead:
    try:
        visible_ticket_id = db.scalar(
            select(Ticket.id).where(
                Ticket.id == ticket_id,
                ticket_read_condition(access),
            )
        )

        if visible_ticket_id is None:
            raise HTTPException(status_code=404, detail="Ticket not found.")

        analysis = db.scalar(
            select(TicketAnalysis)
            .where(TicketAnalysis.ticket_id == ticket_id)
            .order_by(TicketAnalysis.created_at.desc(), TicketAnalysis.id.desc())
            .limit(1)
        )

        if analysis is None:
            raise HTTPException(
                status_code=404,
                detail="No AI analysis is available for this ticket yet.",
            )

        review = db.scalar(
            select(HumanReview)
            .where(HumanReview.analysis_id == analysis.id)
            .order_by(HumanReview.reviewed_at.desc())
            .limit(1)
        )

    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Could not retrieve the AI analysis.",
        ) from None

    result = AnalysisDetailRead.model_validate(analysis)

    if review is not None:
        result.review = ReviewRead.model_validate(review)

    return result


@router.post(
    "/tickets/{ticket_id}/analysis",
    response_model=AnalysisQueued,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_analysis(
    ticket_id: UUID,
    background_tasks: BackgroundTasks,
    db: Database,
    access: Editor,
) -> AnalysisQueued:
    if not analysis_enabled():
        raise HTTPException(
            status_code=503,
            detail="AI analysis is disabled.",
        )

    try:
        ticket = db.scalar(
            select(Ticket).where(
                Ticket.id == ticket_id,
                ticket_read_condition(access),
            )
        )
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Could not retrieve the ticket.",
        ) from None

    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")

    if ticket.status == "Closed":
        raise HTTPException(
            status_code=409,
            detail="Closed tickets cannot be analysed.",
        )

    background_tasks.add_task(run_ticket_analysis, ticket.id)

    return AnalysisQueued(ticket_id=ticket.id)


@router.get("/analyses/pending", response_model=list[AnalysisRead])
def list_pending_analyses(
    db: Database,
    access: Editor,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[TicketAnalysis]:
    """Latest analysis of each open ticket that nobody has reviewed yet."""

    newer = aliased(TicketAnalysis)

    statement = (
        select(TicketAnalysis)
        .join(Ticket, Ticket.id == TicketAnalysis.ticket_id)
        .where(
            ticket_read_condition(access),
            Ticket.status != "Closed",
            ~select(HumanReview.id)
            .where(HumanReview.analysis_id == TicketAnalysis.id)
            .exists(),
            ~select(newer.id)
            .where(
                newer.ticket_id == TicketAnalysis.ticket_id,
                newer.created_at > TicketAnalysis.created_at,
            )
            .exists(),
        )
        .order_by(TicketAnalysis.created_at.desc(), TicketAnalysis.id.desc())
        .offset(offset)
        .limit(limit)
    )

    try:
        return list(db.scalars(statement).all())
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="Could not retrieve pending analyses.",
        ) from None


@router.post(
    "/analyses/{analysis_id}/review",
    response_model=ReviewRead,
    status_code=status.HTTP_201_CREATED,
)
def review_analysis(
    analysis_id: UUID,
    payload: ReviewCreate,
    db: Database,
    access: Editor,
) -> HumanReview:
    """Record a human decision on an AI analysis.

    approved  -> the AI's category/priority are applied to the ticket.
    corrected -> the reviewer's values are applied (AI value for the other).
    rejected  -> nothing is applied; the decision is only recorded.
    """

    try:
        analysis = db.get(TicketAnalysis, analysis_id)

        if analysis is None:
            raise HTTPException(status_code=404, detail="Analysis not found.")

        # Locking the ticket serialises concurrent reviews of its analyses.
        ticket = db.scalar(
            select(Ticket)
            .where(
                Ticket.id == analysis.ticket_id,
                ticket_read_condition(access),
            )
            .with_for_update()
        )

        if ticket is None:
            raise HTTPException(status_code=404, detail="Analysis not found.")

        if ticket.status == "Closed":
            raise HTTPException(
                status_code=409,
                detail="Closed tickets cannot be reviewed.",
            )

        if (
            db.scalar(
                select(HumanReview.id)
                .where(HumanReview.analysis_id == analysis.id)
                .limit(1)
            )
            is not None
        ):
            raise HTTPException(
                status_code=409,
                detail="This analysis has already been reviewed.",
            )

        if (
            db.scalar(
                select(TicketAnalysis.id)
                .where(
                    TicketAnalysis.ticket_id == analysis.ticket_id,
                    TicketAnalysis.created_at > analysis.created_at,
                )
                .limit(1)
            )
            is not None
        ):
            raise HTTPException(
                status_code=409,
                detail="A newer analysis exists. Review the latest one.",
            )

        if payload.corrected_category_id is not None:
            if db.get(Category, payload.corrected_category_id) is None:
                raise HTTPException(
                    status_code=404,
                    detail="Category not found.",
                )

        if payload.decision == "approved":
            wanted = {
                "category_id": analysis.predicted_category_id,
                "priority": analysis.predicted_priority,
            }
        elif payload.decision == "corrected":
            wanted = {
                "category_id": (
                    payload.corrected_category_id or analysis.predicted_category_id
                ),
                "priority": payload.corrected_priority or analysis.predicted_priority,
            }
        else:
            wanted = {}

        wanted = {field: value for field, value in wanted.items() if value is not None}

        if payload.decision == "approved" and not wanted:
            raise HTTPException(
                status_code=422,
                detail=(
                    "The analysis has no suggestion to approve. "
                    "Correct or reject it instead."
                ),
            )

        old_values: dict[str, object] = {}
        new_values: dict[str, object] = {}

        for field, value in wanted.items():
            current = getattr(ticket, field)

            if current == value:
                continue

            old_values[field] = _as_json_value(current)
            new_values[field] = _as_json_value(value)
            setattr(ticket, field, value)

        review = HumanReview(
            id=uuid.uuid4(),
            analysis_id=analysis.id,
            reviewer_id=access.user.id,
            decision=payload.decision,
            corrected_category_id=payload.corrected_category_id,
            corrected_priority=payload.corrected_priority,
            review_notes=payload.review_notes,
            reviewed_at=datetime.now(UTC),
        )
        db.add(review)

        db.add(
            TicketEvent(
                id=uuid.uuid4(),
                ticket_id=ticket.id,
                actor_id=access.user.id,
                event_type="ai_analysis_reviewed",
                old_values=old_values,
                new_values={
                    **new_values,
                    "decision": payload.decision,
                    "analysis_id": str(analysis.id),
                },
            )
        )
        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Could not save the review.",
        ) from None

    return review