from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------- Products
class ProductOut(BaseModel):
    id: str
    name: str
    category: Optional[str] = None

    class Config:
        from_attributes = True


class InteractionProductIn(BaseModel):
    product_id: str
    notes: Optional[str] = None
    hcp_reaction: Optional[str] = None


# ------------------------------------------------------------- Structured form
class InteractionCreate(BaseModel):
    """Payload for the structured-form logging path."""
    hcp_id: str | None = None
    interaction_type: str
    occurred_at: datetime
    duration_minutes: Optional[int] = None
    location: Optional[str] = None
    key_topics: Optional[str] = None
    discussion_summary: Optional[str] = None
    sentiment: Optional[str] = None
    samples_distributed: Optional[list[dict]] = Field(default_factory=list)
    materials_shared: Optional[list[str]] = Field(default_factory=list)
    follow_up_required: bool = False
    follow_up_notes: Optional[str] = None
    consent_captured: bool = False
    products: list[InteractionProductIn] = Field(default_factory=list)


class InteractionOut(BaseModel):
    id: str
    hcp_id: str | None = None
    rep_id: str
    log_mode: str
    interaction_type: str
    status: str
    occurred_at: datetime
    duration_minutes: Optional[int]
    key_topics: Optional[str]
    discussion_summary: Optional[str]
    sentiment: Optional[str]
    follow_up_required: bool
    follow_up_notes: Optional[str]
    next_best_action: Optional[str]
    compliance_flag: bool
    compliance_notes: Optional[str]
    ai_confidence: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True


# ------------------------------------------------------------- Chat / conversational
class ChatSessionCreate(BaseModel):
    hcp_id: Optional[str] = None  # may be identified later, in-conversation


class ChatMessageIn(BaseModel):
    content: str


class ChatMessageOut(BaseModel):
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class ChatTurnResponse(BaseModel):
    """What the frontend gets back after each user chat message."""
    session_id: str
    assistant_message: str
    is_complete: bool
    extracted_fields: dict
    missing_fields: list[str]
    draft_interaction: Optional[InteractionOut] = None


# ------------------------------------------------------------- HCP
class HCPOut(BaseModel):
    id: str
    full_name: str
    specialty: Optional[str]
    institution: Optional[str]
    tier: Optional[str]

    class Config:
        from_attributes = True
