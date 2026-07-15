import enum
import uuid

from sqlalchemy import (
    Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer,
    String, Text, func
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class InteractionType(str, enum.Enum):
    IN_PERSON_VISIT = "in_person_visit"
    VIRTUAL_MEETING = "virtual_meeting"
    PHONE_CALL = "phone_call"
    EMAIL = "email"
    CONFERENCE_BOOTH = "conference_booth"
    SAMPLE_DROP = "sample_drop"


class InteractionStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    NEEDS_REVIEW = "needs_review"  # AI flagged missing/ambiguous data


class Sentiment(str, enum.Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    MIXED = "mixed"


class LogMode(str, enum.Enum):
    STRUCTURED_FORM = "structured_form"
    CONVERSATIONAL = "conversational"


class User(Base):
    """Field representative (or MSL) using the CRM."""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    full_name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, nullable=False)
    role = Column(String(60), default="field_rep")  # field_rep, MSL, manager
    territory = Column(String(120), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    interactions = relationship("Interaction", back_populates="rep")


class HCP(Base):
    """Healthcare Professional record."""
    __tablename__ = "hcps"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    full_name = Column(String(160), nullable=False)
    npi_number = Column(String(20), unique=True, nullable=True, index=True)
    specialty = Column(String(120), nullable=True)
    institution = Column(String(200), nullable=True)
    tier = Column(String(20), nullable=True)  # e.g. A/B/C KOL tiering
    email = Column(String(160), nullable=True)
    phone = Column(String(40), nullable=True)
    preferred_channel = Column(String(40), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    interactions = relationship("Interaction", back_populates="hcp")


class Product(Base):
    __tablename__ = "products"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    name = Column(String(160), nullable=False, unique=True)
    category = Column(String(80), nullable=True)
    indication = Column(String(160), nullable=True)


class Interaction(Base):
    """A single logged HCP interaction - the core object of this module."""
    __tablename__ = "interactions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    hcp_id = Column(UUID(as_uuid=False), ForeignKey("hcps.id"), nullable=True)
    rep_id = Column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=False)

    log_mode = Column(Enum(LogMode), nullable=False, default=LogMode.STRUCTURED_FORM)
    interaction_type = Column(Enum(InteractionType), nullable=False)
    status = Column(Enum(InteractionStatus), nullable=False, default=InteractionStatus.DRAFT)

    occurred_at = Column(DateTime(timezone=True), nullable=False)
    duration_minutes = Column(Integer, nullable=True)
    location = Column(String(200), nullable=True)

    key_topics = Column(Text, nullable=True)
    discussion_summary = Column(Text, nullable=True)
    sentiment = Column(Enum(Sentiment), nullable=True)
    samples_distributed = Column(Text, nullable=True)
    materials_shared = Column(Text, nullable=True)

    follow_up_required = Column(Boolean, default=False)
    follow_up_notes = Column(Text, nullable=True)
    next_best_action = Column(Text, nullable=True)

    consent_captured = Column(Boolean, default=False)
    compliance_flag = Column(Boolean, default=False)
    compliance_notes = Column(Text, nullable=True)

    raw_transcript = Column(Text, nullable=True)
    ai_confidence = Column(Float, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    hcp = relationship("HCP", back_populates="interactions")
    rep = relationship("User", back_populates="interactions")
    products = relationship("InteractionProduct", back_populates="interaction", cascade="all, delete-orphan")


class InteractionProduct(Base):
    """Join table: products discussed during an interaction."""
    __tablename__ = "interaction_products"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    interaction_id = Column(UUID(as_uuid=False), ForeignKey("interactions.id"), nullable=False)
    product_id = Column(UUID(as_uuid=False), ForeignKey("products.id"), nullable=False)
    notes = Column(Text, nullable=True)
    hcp_reaction = Column(Enum(Sentiment), nullable=True)

    interaction = relationship("Interaction", back_populates="products")
    product = relationship("Product")


class ChatSession(Base):
    """
    A conversational logging session. The LangGraph agent works against
    this session's messages, and produces a draft Interaction once it has
    gathered enough structured information.
    """
    __tablename__ = "chat_sessions"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    rep_id = Column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=False)
    hcp_id = Column(UUID(as_uuid=False), ForeignKey("hcps.id"), nullable=True)
    interaction_id = Column(UUID(as_uuid=False), ForeignKey("interactions.id"), nullable=True)

    is_complete = Column(Boolean, default=False)
    extracted_state = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    session_id = Column(UUID(as_uuid=False), ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("ChatSession", back_populates="messages")


class FollowUpTask(Base):
    """Created by the schedule_next_action tool."""
    __tablename__ = "follow_up_tasks"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    rep_id = Column(UUID(as_uuid=False), ForeignKey("users.id"), nullable=False)
    hcp_id = Column(UUID(as_uuid=False), ForeignKey("hcps.id"), nullable=True)
    description = Column(Text, nullable=False)
    due_date = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), default="open")
    created_at = Column(DateTime(timezone=True), server_default=func.now())