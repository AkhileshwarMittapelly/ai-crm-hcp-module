import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Interaction, InteractionProduct, InteractionStatus, LogMode
from app.schemas import InteractionCreate, InteractionOut
from app.services.groq_client import extract_json
from app.agents.prompts import COMPLIANCE_SYSTEM_PROMPT

# For simplicity in this reference implementation, we resolve the
# "current user" via a header rather than full OAuth. Swap for real
# auth (JWT dependency) in production.
from fastapi import Header

router = APIRouter(prefix="/interactions", tags=["interactions"])


def get_current_rep_id(x_user_id: str = Header(...)) -> str:
    return x_user_id


@router.post("", response_model=InteractionOut, status_code=201)
def create_interaction(
    payload: InteractionCreate,
    rep_id: str = Depends(get_current_rep_id),
    db: Session = Depends(get_db),
):
    interaction = Interaction(
        hcp_id=payload.hcp_id,
        rep_id=rep_id,
        log_mode=LogMode.STRUCTURED_FORM,
        interaction_type=payload.interaction_type,
        status=InteractionStatus.SUBMITTED,
        occurred_at=payload.occurred_at,
        duration_minutes=payload.duration_minutes,
        location=payload.location,
        key_topics=payload.key_topics,
        discussion_summary=payload.discussion_summary,
        sentiment=payload.sentiment,
        samples_distributed=json.dumps(payload.samples_distributed or []),
        materials_shared=json.dumps(payload.materials_shared or []),
        follow_up_required=payload.follow_up_required,
        follow_up_notes=payload.follow_up_notes,
        consent_captured=payload.consent_captured,
    )
    db.add(interaction)
    db.flush()  # get interaction.id before adding children

    for p in payload.products:
        db.add(InteractionProduct(
            interaction_id=interaction.id,
            product_id=p.product_id,
            notes=p.notes,
            hcp_reaction=p.hcp_reaction,
        ))

    # Lightweight synchronous compliance pass even on the structured-form
    # path, so both logging modes get the same AI safety net.
    try:
        review = extract_json([
            {"role": "system", "content": COMPLIANCE_SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps({
                "key_topics": payload.key_topics,
                "discussion_summary": payload.discussion_summary,
            })},
        ])
        interaction.compliance_flag = bool(review.get("compliance_flag", False))
        interaction.compliance_notes = review.get("compliance_notes", "")
        if interaction.compliance_flag:
            interaction.status = InteractionStatus.NEEDS_REVIEW
    except Exception:
        pass  # compliance check is best-effort; never block a submission on LLM downtime

    db.commit()
    db.refresh(interaction)
    return interaction


@router.get("", response_model=list[InteractionOut])
def list_interactions(
    hcp_id: str | None = None,
    rep_id: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(Interaction)
    if hcp_id:
        query = query.filter(Interaction.hcp_id == hcp_id)
    if rep_id:
        query = query.filter(Interaction.rep_id == rep_id)
    return query.order_by(Interaction.occurred_at.desc()).limit(100).all()


@router.get("/{interaction_id}", response_model=InteractionOut)
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return interaction


@router.patch("/{interaction_id}/submit", response_model=InteractionOut)
def submit_interaction(interaction_id: str, db: Session = Depends(get_db)):
    """Move a draft (e.g. produced by the chat agent) to submitted status."""
    interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not interaction:
        raise HTTPException(status_code=404, detail="Interaction not found")
    if interaction.status == InteractionStatus.DRAFT:
        interaction.status = (
            InteractionStatus.NEEDS_REVIEW if interaction.compliance_flag else InteractionStatus.SUBMITTED
        )
    db.commit()
    db.refresh(interaction)
    return interaction
