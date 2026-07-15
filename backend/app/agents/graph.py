"""
LangGraph workflow for the conversational "Log Interaction" path.

Every turn starts at classify_intent, which routes to one of five tools:
    - log_interaction      (extract -> complete -> compliance -> finalize pipeline)
    - fetch_context         (handle_fetch_context)
    - schedule_followup      (handle_schedule_followup)
    - edit_interaction        (handle_edit_interaction)
    - compliance_review         (handle_compliance_review)
"""
from langgraph.graph import StateGraph, END
from app.agents.nodes import (
    ask_clarifying_question,
    check_completeness,
    classify_intent,
    compliance_check,
    extract_entities,
    finalize_interaction,
    handle_compliance_review,
    handle_edit_interaction,
    handle_fetch_context,
    handle_schedule_followup,
)
from app.agents.state import AgentState


def _route_by_intent(state: AgentState) -> str:
    return state.get("intent", "log_interaction")


def _route_after_compliance(state: AgentState) -> str:
    return "finalize_interaction" if state.get("is_complete") else "ask_clarifying_question"


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("classify_intent", classify_intent)
    graph.add_node("extract_entities", extract_entities)
    graph.add_node("check_completeness", check_completeness)
    graph.add_node("compliance_check", compliance_check)
    graph.add_node("ask_clarifying_question", ask_clarifying_question)
    graph.add_node("finalize_interaction", finalize_interaction)
    graph.add_node("handle_fetch_context", handle_fetch_context)
    graph.add_node("handle_schedule_followup", handle_schedule_followup)
    graph.add_node("handle_edit_interaction", handle_edit_interaction)
    graph.add_node("handle_compliance_review", handle_compliance_review)

    graph.set_entry_point("classify_intent")
    graph.add_conditional_edges(
        "classify_intent",
        _route_by_intent,
        {
            "log_interaction": "extract_entities",
            "fetch_context": "handle_fetch_context",
            "schedule_followup": "handle_schedule_followup",
            "edit_interaction": "handle_edit_interaction",
            "compliance_review": "handle_compliance_review",
        },
    )
    graph.add_edge("extract_entities", "check_completeness")
    graph.add_edge("check_completeness", "compliance_check")
    graph.add_conditional_edges(
        "compliance_check",
        _route_after_compliance,
        {
            "ask_clarifying_question": "ask_clarifying_question",
            "finalize_interaction": "finalize_interaction",
        },
    )
    graph.add_edge("ask_clarifying_question", END)
    graph.add_edge("finalize_interaction", END)
    graph.add_edge("handle_fetch_context", END)
    graph.add_edge("handle_schedule_followup", END)
    graph.add_edge("handle_edit_interaction", END)
    graph.add_edge("handle_compliance_review", END)
    return graph.compile()


interaction_agent = build_graph()