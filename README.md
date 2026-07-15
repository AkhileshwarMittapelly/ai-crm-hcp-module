# AI-First CRM — HCP Module: Log Interaction Screen

A reference implementation of the "Log Interaction" screen for a Healthcare
Professional (HCP) CRM module, built for field representatives. The screen
lets a rep log a call/visit either through a **structured form** or by
**talking it through in natural language**, with a LangGraph agent (backed
by Groq) turning the conversation into the same structured CRM record in
real time.

## Why this design

Field reps lose time to admin work. The core bet of this screen is: typing
a form field-by-field and describing your visit in a sentence should both
be first-class ways to create the exact same CRM record — the AI's job is
to meet the rep wherever they are, not to replace the form. That's why both
paths write to the same `Interaction` schema and both feed the same
"Living record" panel on the right, which shows the rep — live — exactly
what will be saved, before they commit it.

A second bet: **field reps in life sciences operate under compliance
constraints the AI should actively help with**, not ignore. Every
interaction (whether logged via form or chat) passes through an LLM-backed
compliance pass that flags things like off-label discussion or missing
consent for a sample drop, and routes flagged records to `needs_review`
instead of silently accepting them.

## Architecture

```
┌─────────────────────────────┐        ┌──────────────────────────────────────┐
│           Frontend           │  HTTP  │                Backend                │
│  React 18 + Redux Toolkit    │◄──────►│  FastAPI                              │
│                               │        │                                        │
│  LogInteractionScreen         │        │  /api/v1/hcps          (search)       │
│   ├─ ModeToggle                │        │  /api/v1/interactions  (form CRUD)    │
│   ├─ StructuredForm             │        │  /api/v1/chat/sessions (chat CRUD)    │
│   ├─ ChatInterface               │        │        │                              │
│   └─ LiveDraftPanel               │        │        ▼                              │
│        (shared "what we'll        │        │  LangGraph agent (app/agents/graph.py)│
│         save" preview, driven      │        │   extract_entities                    │
│         by Redux state from        │        │      → check_completeness             │
│         either mode)                │        │      → compliance_check                │
│                                       │        │      → [ask_clarifying_question |     │
│                                       │        │          finalize_interaction]         │
│                                       │        │        │                                │
│                                       │        │        ▼                                │
│                                       │        │  Groq (gemma2-9b-it, │
│                                       │        │  fallback llama-3.3-70b-versatile)     │
│                                       │        │        │                                │
│                                       │        │        ▼                                │
│                                       │        │  Postgres/MySQL (SQLAlchemy models)     │
└─────────────────────────────┘        └──────────────────────────────────────┘
```

### The LangGraph agent, one turn at a time

The conversational path is a small, deterministic state machine — not a
free-roaming agent — because a CRM record needs predictable, auditable
behavior:

1. **`extract_entities`** — re-runs structured JSON extraction over the
   whole conversation each turn (Groq, JSON mode), merging newly-found
   fields into what was already known. Re-extracting from the full
   transcript (rather than diffing turn-by-turn) makes the agent robust to
   the rep correcting themselves mid-conversation.
2. **`check_completeness`** — checks required fields (HCP, interaction
   type, when, topics) against what's been extracted, and computes a rough
   confidence score.
3. **`compliance_check`** — a second, narrower LLM pass whose only job is
   to flag compliance risk (off-label promotion, pricing-for-prescribing,
   missing consent). Kept as a separate node/prompt so it can't be diluted
   by the extraction prompt's instructions.
4. **Router** — if required fields are missing, go to
   `ask_clarifying_question` (one short, natural question — not a
   checklist dump); if complete, go to `finalize_interaction`, which
   generates the audit-ready summary and a concrete next-best-action, and
   writes a **draft** `Interaction` row.
5. The rep reviews the draft in the Living Record panel and explicitly
   **confirms** it — the agent never auto-submits a record on the rep's
   behalf.

Groq's `gemma2-9b-it` is used for every call because these are short,
well-specified extraction/classification tasks where a fast 9B model is
sufficient; `llama-3.3-70b-versatile` is only invoked as an automatic
fallback (on API error or invalid JSON from the primary model), trading
latency for reliability rather than being on the hot path by default.

### Data model

`Interaction` is the central table, with `log_mode` (`structured_form` /
`conversational`) so both paths are queryable and reportable the same way.
`ChatSession` + `ChatMessage` store the raw conversation and the
LangGraph agent's running extracted-state snapshot, so a session can be
resumed or audited later. See `db/schema.sql` for the full reference
schema and `backend/app/models.py` for the SQLAlchemy source of truth.

## Project layout

```
backend/
  app/
    agents/        LangGraph state, nodes, prompts, graph wiring
    routers/        hcps, interactions, chat
    services/       Groq client (primary/fallback model logic)
    config.py, database.py, models.py, schemas.py, main.py
  scripts/seed_demo_data.py
  requirements.txt, .env.example
frontend/
  src/
    components/     LogInteractionScreen, ModeToggle, StructuredForm,
                     ChatInterface, LiveDraftPanel, HCPAutocomplete
    store/          Redux Toolkit slices (interactionSlice, chatSlice)
    api/            axios client + endpoint functions
    styles/index.css
db/schema.sql
docs/ARCHITECTURE.md
```

## Running it locally

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in GROQ_API_KEY and DATABASE_URL
python -m scripts.seed_demo_data   # creates demo user/HCPs/products
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev   # http://localhost:3000, proxies /api to :8000
```

Get a Groq API key at https://console.groq.com — the app expects it in
`backend/.env` as `GROQ_API_KEY`.

## Notes / what's out of scope for this reference build

- Auth is stubbed via an `X-User-Id` header rather than full OAuth/JWT —
  swap `get_current_rep_id` in the routers for a real auth dependency.
- HCP resolution from a chat mention (`"Dr. Smith"` → a specific `HCP.id`)
  is left as a TODO in `routers/chat.py`; in production this would be a
  fuzzy-match-and-confirm step, since two "Dr. Smith"s in one territory is
  a real scenario.
- Migrations use `Base.metadata.create_all()` for simplicity; a real
  deployment should use the included Alembic dependency for versioned
  migrations.
- Voice-note summarization (referenced in the structured form UI) is
  stubbed as a UI affordance only — wiring it to actual audio transcription
  is a natural next iteration, not built here.
