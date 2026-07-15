import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.agents.graph import interaction_agent
from app.database import get_db
from app.models import (
    ChatMessage, ChatSession, Interaction, InteractionStatus, LogMode,
)
from app.schemas import ChatMessageIn, ChatSessionCreate, ChatTurnResponse, InteractionOut

router = APIRouter(prefix="/chat", tags=["chat"])


def get_current_rep_id(x_user_id: str = Header(...)) -> str:
    return x_user_id


@router.post("/sessions")
def create_session(
    payload: ChatSessionCreate,
    rep_id: str = Depends(get_current_rep_id),
    db: Session = Depends(get_db),
):
    session = ChatSession(rep_id=rep_id, hcp_id=payload.hcp_id)
    db.add(session)
    db.commit()
    db.refresh(session)
    greeting = (
        "Hi! Tell me about the interaction you'd like to log - who you saw, "
        "when, and what you discussed. I'll fill in the CRM record as we go."
    )
    db.add(ChatMessage(session_id=session.id, role="assistant", content=greeting))
    db.commit()
    return {"session_id": session.id, "assistant_message": greeting}


@router.post("/sessions/{session_id}/messages", response_model=ChatTurnResponse)
def send_message(
    session_id: str,
    payload: ChatMessageIn,
    rep_id: str = Depends(get_current_rep_id),
    db: Session = Depends(get_db),
):
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    if session.is_complete:
        raise HTTPException(status_code=400, detail="Session already finalized")

    db.add(ChatMessage(session_id=session_id, role="user", content=payload.content))
    db.commit()

    history = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
        .all()
    )
    messages = [{"role": m.role, "content": m.content} for m in history if m.role in ("user", "assistant")]

    prior_extracted = json.loads(session.extracted_state) if session.extracted_state else {}

    result = interaction_agent.invoke({
        "messages": messages,
        "extracted": prior_extracted,
        "now": datetime.now(timezone.utc).isoformat(),
        "db": db,
        "rep_id": rep_id,
        "session_hcp_id": session.hcp_id,
    })

    session.extracted_state = json.dumps(result.get("extracted", {}))
    db.add(ChatMessage(session_id=session_id, role="assistant", content=result["assistant_reply"]))

    draft_interaction_out = None
    if result.get("is_complete"):
        session.is_complete = True
        extracted = result["extracted"]
        interaction = Interaction(
            hcp_id=session.hcp_id,
            rep_id=rep_id,
            log_mode=LogMode.CONVERSATIONAL,
            interaction_type=extracted.get("interaction_type", "in_person_visit"),
            status=InteractionStatus.DRAFT,
            occurred_at=extracted.get("occurred_at") or datetime.now(timezone.utc),
            duration_minutes=extracted.get("duration_minutes"),
            location=extracted.get("location"),
            key_topics=extracted.get("key_topics"),
            discussion_summary=result.get("discussion_summary"),
            sentiment=extracted.get("sentiment"),
            samples_distributed=json.dumps(extracted.get("samples_distributed", [])),
            materials_shared=json.dumps(extracted.get("materials_shared", [])),
            follow_up_required=extracted.get("follow_up_required", False),
            follow_up_notes=extracted.get("follow_up_notes"),
            next_best_action=result.get("next_best_action"),
            consent_captured=extracted.get("consent_captured", False),
            compliance_flag=result.get("compliance_flag", False),
            compliance_notes=result.get("compliance_notes"),
            raw_transcript=json.dumps(messages),
            ai_confidence=result.get("ai_confidence"),
        )
        db.add(interaction)
        db.flush()
        session.interaction_id = interaction.id
        db.commit()
        db.refresh(interaction)
        draft_interaction_out = InteractionOut.model_validate(interaction)
    else:
        db.commit()

    return ChatTurnResponse(
        session_id=session_id,
        assistant_message=result["assistant_reply"],
        is_complete=result.get("is_complete", False),
        extracted_fields=result.get("extracted", {}),
        missing_fields=result.get("missing_fields", []),
        draft_interaction=draft_interaction_out,
    )