from datetime import datetime
from typing import Any, Optional, TypedDict


class AgentState(TypedDict, total=False):
    # Conversation so far, OpenAI-style role/content dicts
    messages: list[dict]

    # The single new user message that triggered this graph run
    user_input: str

    # Fields extracted/merged across turns
    extracted: dict[str, Any]

    # Required fields still missing
    missing_fields: list[str]

    # Whether the record has enough info to be finalized
    is_complete: bool

    # Compliance review outcome
    compliance_flag: bool
    compliance_notes: str

    # Final generated summary + suggested next action
    discussion_summary: Optional[str]
    next_best_action: Optional[str]

    # The message to send back to the rep this turn
    assistant_reply: str

    # Rough confidence score for how complete/clean the extraction is
    ai_confidence: float

    # Wall-clock time the turn started, used to resolve relative dates ("yesterday")
    now: str

    db: object
    rep_id: str
    session_hcp_id: object
    intent: str
    intent_hcp_name: object
