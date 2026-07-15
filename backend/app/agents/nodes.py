import json
import re
from datetime import datetime, timedelta, timezone
from sqlalchemy import desc
from app.agents.prompts import (
    CLARIFYING_QUESTION_SYSTEM_PROMPT,
    COMPLETENESS_REQUIRED_FIELDS,
    COMPLIANCE_QUERY_SYSTEM_PROMPT,
    COMPLIANCE_SYSTEM_PROMPT,
    EDIT_EXTRACTION_SYSTEM_PROMPT,
    EXTRACTION_SYSTEM_PROMPT,
    INTENT_CLASSIFIER_SYSTEM_PROMPT,
    SUMMARY_SYSTEM_PROMPT,
)
from app.agents.state import AgentState
from app.models import FollowUpTask, HCP, Interaction
from app.services.groq_client import chat_completion, extract_json
def extract_entities(state: AgentState) -> AgentState:
    convo = state["messages"]
    prompt_messages = [
        {"role": "system", "content": f"{EXTRACTION_SYSTEM_PROMPT}\n\nCurrent timestamp: {state['now']}"},
        *convo,
    ]
    try:
        newly_extracted = extract_json(prompt_messages)
    except Exception:
        newly_extracted = {}
    merged = {**state.get("extracted", {}), **{k: v for k, v in newly_extracted.items() if v}}
    state["extracted"] = merged
    return state
def check_completeness(state: AgentState) -> AgentState:
    extracted = state.get("extracted", {})
    missing = [f for f in COMPLETENESS_REQUIRED_FIELDS if not extracted.get(f)]
    state["missing_fields"] = missing
    state["is_complete"] = len(missing) == 0
    all_fields = COMPLETENESS_REQUIRED_FIELDS + [
        "duration_minutes", "products_discussed", "sentiment", "follow_up_required",
    ]
    present = sum(1 for f in all_fields if extracted.get(f) not in (None, "", []))
    state["ai_confidence"] = round(present / len(all_fields), 2)
    return state
def compliance_check(state: AgentState) -> AgentState:
    extracted = state.get("extracted", {})
    if not extracted.get("key_topics") and not extracted.get("products_discussed"):
        state["compliance_flag"] = False
        state["compliance_notes"] = ""
        return state
    prompt_messages = [
        {"role": "system", "content": COMPLIANCE_SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(extracted)},
    ]
    try:
        result = extract_json(prompt_messages)
    except Exception:
        result = {"compliance_flag": False, "compliance_notes": ""}
    state["compliance_flag"] = bool(result.get("compliance_flag", False))
    state["compliance_notes"] = result.get("compliance_notes", "")
    return state
def ask_clarifying_question(state: AgentState) -> AgentState:
    prompt_messages = [
        {"role": "system", "content": CLARIFYING_QUESTION_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Extracted so far: {json.dumps(state.get('extracted', {}))}\n"
                f"Missing required fields: {state.get('missing_fields', [])}\n"
                f"Conversation so far: {json.dumps(state['messages'][-6:])}"
            ),
        },
    ]
    reply = chat_completion(prompt_messages, temperature=0.4)
    state["assistant_reply"] = reply.strip()
    return state
def finalize_interaction(state: AgentState) -> AgentState:
    prompt_messages = [
        {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(state.get("extracted", {}))},
    ]
    try:
        result = extract_json(prompt_messages, temperature=0.3)
    except Exception:
        result = {
            "discussion_summary": "Summary unavailable - please review and edit manually.",
            "next_best_action": "Review this interaction manually before submitting.",
        }
    state["discussion_summary"] = result.get("discussion_summary")
    state["next_best_action"] = result.get("next_best_action")
    closing = (
        "Thanks - I've got everything I need. Here's a summary of what I logged:\n\n"
        f"{state['discussion_summary']}\n\n"
        f"Suggested next step: {state['next_best_action']}\n\n"
        "Review the draft on the right and hit Submit if it looks right, "
        "or tell me what to change."
    )
    if state.get("compliance_flag"):
        closing += f"\n\n[FLAG] compliance review: {state.get('compliance_notes')}"
    state["assistant_reply"] = closing
    return state
def _find_hcp_by_name(db, name_hint, session_hcp_id=None):
    if session_hcp_id:
        hcp = db.query(HCP).filter(HCP.id == session_hcp_id).first()
        if hcp:
            return hcp
    if name_hint:
        return db.query(HCP).filter(HCP.full_name.ilike(f"%{name_hint}%")).first()
    return None
def classify_intent(state: AgentState) -> AgentState:
    prompt_messages = [
        {"role": "system", "content": INTENT_CLASSIFIER_SYSTEM_PROMPT},
        *state["messages"][-4:],
    ]
    try:
        result = extract_json(prompt_messages, temperature=0.0)
    except Exception:
        result = {"intent": "log_interaction", "hcp_name": None}
    state["intent"] = result.get("intent", "log_interaction")
    state["intent_hcp_name"] = result.get("hcp_name")
    return state
def handle_fetch_context(state: AgentState) -> AgentState:
    db = state["db"]
    hcp = _find_hcp_by_name(db, state.get("intent_hcp_name"), state.get("session_hcp_id"))
    if not hcp:
        state["assistant_reply"] = "I could not find that HCP in our records yet - could you confirm the full name?"
        return state
    recent = (
        db.query(Interaction)
        .filter(Interaction.hcp_id == hcp.id)
        .order_by(desc(Interaction.occurred_at))
        .limit(3)
        .all()
    )
    if not recent:
        state["assistant_reply"] = f"I don't have any prior logged interactions with {hcp.full_name} yet."
        return state
    lines = []
    for i in recent:
        when = i.occurred_at.strftime("%b %d, %Y") if i.occurred_at else "unknown date"
        sentiment = i.sentiment.value if i.sentiment else "n/a"
        lines.append(f"- {when}: {i.discussion_summary or i.key_topics or 'No summary recorded'} (sentiment: {sentiment})")
    state["assistant_reply"] = f"Here's what I have on file for {hcp.full_name}:\n\n" + "\n".join(lines)
    return state
def handle_schedule_followup(state: AgentState) -> AgentState:
    db = state["db"]
    hcp = _find_hcp_by_name(db, state.get("intent_hcp_name"), state.get("session_hcp_id"))
    last_user_msg = next((m["content"] for m in reversed(state["messages"]) if m["role"] == "user"), "")
    days = 14
    match = re.search(r"(\d+)\s*week", last_user_msg, re.IGNORECASE)
    if match:
        days = int(match.group(1)) * 7
    else:
        match = re.search(r"(\d+)\s*day", last_user_msg, re.IGNORECASE)
        if match:
            days = int(match.group(1))
    task = FollowUpTask(
        rep_id=state["rep_id"],
        hcp_id=hcp.id if hcp else None,
        description=last_user_msg,
        due_date=datetime.now(timezone.utc) + timedelta(days=days),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    due_str = task.due_date.strftime("%b %d, %Y")
    hcp_name = hcp.full_name if hcp else "this HCP"
    state["assistant_reply"] = f"Done - I've scheduled a follow-up task for {hcp_name}, due {due_str}."
    return state
def handle_edit_interaction(state: AgentState) -> AgentState:
    db = state["db"]
    hcp = _find_hcp_by_name(db, state.get("intent_hcp_name"), state.get("session_hcp_id"))
    query = db.query(Interaction)
    if hcp:
        query = query.filter(Interaction.hcp_id == hcp.id)
    interaction = query.order_by(desc(Interaction.created_at)).first()
    if not interaction:
        state["assistant_reply"] = "I couldn't find a recent logged interaction to edit. Could you specify which one?"
        return state
    last_user_msg = next((m["content"] for m in reversed(state["messages"]) if m["role"] == "user"), "")
    prompt_messages = [
        {"role": "system", "content": EDIT_EXTRACTION_SYSTEM_PROMPT},
        {"role": "user", "content": last_user_msg},
    ]
    try:
        updates = extract_json(prompt_messages, temperature=0.1)
    except Exception:
        updates = {}
    applied = []
    for field, value in updates.items():
        if hasattr(interaction, field) and value not in (None, ""):
            setattr(interaction, field, value)
            applied.append(field)
    db.commit()
    hcp_label = hcp.full_name if hcp else "that HCP"
    if applied:
        state["assistant_reply"] = f"Updated the interaction with {hcp_label}: changed {', '.join(applied)}."
    else:
        state["assistant_reply"] = "I heard you wanted to make a change, but couldn't tell exactly what to update - could you be more specific (e.g. 'change the sentiment to neutral')?"
    return state
def handle_compliance_review(state: AgentState) -> AgentState:
    last_user_msg = next((m["content"] for m in reversed(state["messages"]) if m["role"] == "user"), "")
    prompt_messages = [
        {"role": "system", "content": COMPLIANCE_QUERY_SYSTEM_PROMPT},
        {"role": "user", "content": last_user_msg},
    ]
    try:
        result = extract_json(prompt_messages, temperature=0.1)
    except Exception:
        result = {
            "is_compliant": True,
            "explanation": "Could not complete an automated review - use your judgment or escalate to Medical/Legal.",
            "safer_alternative": None,
        }
    if result.get("is_compliant"):
        reply = f"[OK] That looks compliant. {result.get('explanation', '')}"
    else:
        reply = f"[FLAG] That could be a compliance risk. {result.get('explanation', '')}"
        if result.get("safer_alternative"):
            reply += f"\n\nSafer alternative: {result['safer_alternative']}"
    state["assistant_reply"] = reply
    return state
