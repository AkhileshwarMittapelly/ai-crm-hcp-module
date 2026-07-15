# Architecture Detail: The Conversational Logging Agent

## State machine diagram

```
                 ┌────────────────────┐
   user turn --> │  extract_entities   │  Groq (gemma2-9b-it, JSON mode)
                 │  re-extract fields   │  re-reads full transcript each turn,
                 │  from full transcript │  merges into running `extracted` dict
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌────────────────────┐
                 │  check_completeness  │  pure Python — no LLM call
                 │  required: hcp_name,  │  computes `missing_fields`,
                 │  interaction_type,     │  `is_complete`, `ai_confidence`
                 │  occurred_at, topics    │
                 └──────────┬──────────┘
                            │
                            ▼
                 ┌────────────────────┐
                 │   compliance_check   │  Groq — narrow, single-purpose
                 │   off-label / pricing  │  prompt (kept separate from
                 │   / consent flags        │  extraction so it can't be
                 └──────────┬──────────┘   diluted by other instructions)
                            │
                     is_complete?
                    ┌───────┴───────┐
                   no                yes
                    │                 │
                    ▼                 ▼
        ┌─────────────────┐  ┌──────────────────────┐
        │ ask_clarifying_   │  │  finalize_interaction  │
        │ question           │  │  generates audit-ready  │
        │ ONE short, natural  │  │  summary + next-best-     │
        │ question about the   │  │  action; writes a DRAFT     │
        │ single most important │  │  Interaction row (rep must    │
        │ missing field           │  │  still confirm before SUBMIT)  │
        └─────────┬───────┘  └──────────┬───────────┘
                   │                     │
                   └──────────┬──────────┘
                              ▼
                            END
                 (assistant_reply returned to
                  frontend for this turn)
```

## Why a bounded graph instead of a free-form agent loop

A CRM record is a compliance artifact. The graph is intentionally a small,
inspectable state machine rather than a ReAct-style agent with open-ended
tool use:

- **Every path through the graph is enumerable.** There are exactly two
  terminal states per turn (ask a question, or finalize), which makes the
  behavior testable and the compliance story auditable — you can point to
  the exact node that produced any given record.
- **Compliance review is structurally guaranteed, not optional.** It's a
  node on the only path to `finalize_interaction`, not something the model
  has to "remember" to do.
- **No node ever writes a SUBMITTED record.** `finalize_interaction` writes
  `status=draft` (or `needs_review` if flagged); only an explicit rep
  action (`PATCH /interactions/{id}/submit`) moves it to `submitted`. The
  AI drafts; the human commits.

## Model routing detail

| Call | Model | Why |
|---|---|---|
| `extract_entities` | `gemma2-9b-it` → fallback `llama-3.3-70b-versatile` | Structured extraction from a short transcript; small model is fast and cheap enough to re-run every turn |
| `compliance_check` | `gemma2-9b-it` → fallback `llama-3.3-70b-versatile` | Narrow classification task |
| `ask_clarifying_question` | `gemma2-9b-it` → fallback `llama-3.3-70b-versatile` | Short, low-temperature generation |
| `finalize_interaction` (summary + NBA) | `gemma2-9b-it` → fallback `llama-3.3-70b-versatile` | Still a short, well-scoped generation; fallback exists for reliability, not because the task needs the larger model by default |

All calls go through `app/services/groq_client.py`, which validates JSON
output for JSON-mode calls and transparently retries on the fallback model
if the primary model errors or returns malformed JSON — so a Groq rate
limit or hiccup degrades to higher latency, not a failed CRM submission.
