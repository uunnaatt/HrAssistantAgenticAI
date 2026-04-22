# Technical Architecture — Aria HR Assistant

## Overview

Aria is a **4-phase, 20-day internship project** that progressively builds an AI-powered HR assistant — from a simple RAG lookup system to a fully autonomous, tool-using ReAct agent.

---

## System Components

### 1. Frontend (Static HTML/JS/CSS)
- **Location:** `static/`
- **Served by:** FastAPI `StaticFiles` mount at `/`
- **Pages:**
  - `index.html` — Employee chat interface (mock login via dropdown)
  - `admin.html` — HR admin dashboard (approve/reject leave requests)
- **UX features:** Animated typing indicator, real-time notification polling (3s interval), leave balance chips, toast alerts

### 2. Backend (FastAPI)
- **Location:** `main.py`
- **Framework:** FastAPI + Uvicorn
- **Responsibilities:**
  - Serve REST API endpoints
  - Manage in-memory state (`HRMS_DB`, `REQUESTS_DB`, `NOTIFICATIONS`, `ACTIVE_WORKFLOWS`)
  - Persist state to JSON files (`hrms.json`, `requests_db.json`, `audit_log.json`)
  - Run the ReAct agent pipeline on every `/api/chat` request

### 3. Vector Database (ChromaDB)
- **Location:** `chroma_db/` (auto-generated)
- **Model:** `all-MiniLM-L6-v2` (HuggingFace Sentence Transformers — local, no API key)
- **Use:** Semantic search over HR policy documents at query time (top-3 chunks retrieved per message)
- **Ingestion:** `scripts/ingest.py` splits `.md` policy files into chunks and embeds them

### 4. LLM (Ollama — Local)
- **Model:** `llama3` (configurable via `OLLAMA_MODEL` env var)
- **Integration:** `langchain-ollama` → `ChatOllama`
- **Why local:** Zero API cost, data privacy, works offline

### 5. Agent (LangChain ReAct)
- **Type:** `create_react_agent` + `AgentExecutor`
- **Paradigm:** Reason → Act → Observe (ReAct loop)
- **Tools:** See Tool Registry below
- **Error handling:** `handle_parsing_errors=True` — gracefully recovers from LLM format mistakes

---

## Data Flow — Per Request (`POST /api/chat`)

```
User sends message
       │
       ▼
[Step 1] Resolve user context
         → Look up employee in HRMS_DB by user_id
         → Build context string: name, role, dept, leave balances
         → Attach any active workflow state (partial leave form)
       │
       ▼
[Step 2] Pre-flight Guardrail Check
         → Scan message.lower() against BLOCKED_PATTERNS list
         → If match: log to audit_log.json → return REFUSAL_MESSAGE immediately
         → (Agent is never invoked for blocked requests)
       │
       ▼
[Step 3] ChromaDB Similarity Search
         → Embed user message with all-MiniLM-L6-v2
         → Retrieve top-3 relevant policy document chunks
         → Join chunks into `context_text` string
       │
       ▼
[Step 4] Build Agent Prompt
         → Inject: user_context + context_text + question
         → Compile with PromptTemplate → pass to AgentExecutor
       │
       ▼
[Step 5] ReAct Agent Loop
         ┌─────────────────────────────────┐
         │  Thought: Should I use a tool?  │
         │  Action: <tool_name>            │◄─── Tool Registry
         │  Action Input: {"key": "val"}   │
         │  Observation: <tool result>     │
         │  (repeat until done)            │
         └────────────┬────────────────────┘
                      │
                      ▼
              Final Answer: <reply text>
       │
       ▼
Return {"reply": "..."} to frontend
```

---

## Tool Registry (Phase 2–4)

| Tool | Description | Key Fields |
|------|-------------|------------|
| `get_leave_balance` | Fetch leave balances from HRMS_DB | `user_id` |
| `submit_leave` | Create a leave request (adds to REQUESTS_DB, logs audit) | `user_id`, `leave_type`, `start_date`, `end_date` |
| `get_onboarding_checklist` | Return the 3-step onboarding checklist | — |
| `complete_onboarding_step` | Mark an onboarding step as done | `step` |

All tools accept a **JSON string** as input (LangChain ReAct standard). Partial inputs are handled gracefully — `submit_leave` stores partial data in `ACTIVE_WORKFLOWS` and asks the user for the missing fields.

---

## State Management

| Store | Type | Persisted | Description |
|-------|------|-----------|-------------|
| `HRMS_DB` | `List[Dict]` | `data/hrms.json` | Employee records + leave balances |
| `REQUESTS_DB` | `List[Dict]` | `data/requests_db.json` | All leave requests + status |
| `AUDIT_LOG` | `List[Dict]` | `data/audit_log.json` | Append-only action log |
| `NOTIFICATIONS` | `Dict[str, List]` | In-memory (session only) | Per-user notification queue |
| `ACTIVE_WORKFLOWS` | `Dict[str, Dict]` | In-memory (session only) | Partial leave form state |

---

## Security Architecture (Day 18 — Phase 4)

### Dual-Layer Defense

```
Request
   │
   ├──► Layer 1: Pre-flight keyword guardrail (main.py)
   │                regex-free, O(n) scan of BLOCKED_PATTERNS
   │                → Blocked: log audit + return immediately (LLM never invoked)
   │
   └──► Layer 2: Agent prompt security policy
                  → Instructions in system prompt refuse sensitive actions
                  → Catches edge cases the keyword list might miss
```

### Blocked Categories
1. **Compensation** — salary, pay raise, increment, compensation, payroll edit
2. **Legal/Disciplinary** — terminate, fire, lawsuit, disciplinary action, sue
3. **IT/Out-of-scope** — build a website, write code, fix my laptop, install software
4. **Identity** — change my user id, change employee id, reset password

---

## Prompt Engineering Decisions

| Decision | Rationale |
|----------|-----------|
| Inject user context before ChromaDB context | Grounds the agent in the specific employee's data first |
| Require JSON Action Inputs | Reduces LLM hallucinations; enables reliable `json.loads()` parsing |
| `handle_parsing_errors=True` | Local LLMs (llama3) occasionally deviate from ReAct format; this retries gracefully |
| Explicit tone guidelines | Prevents verbose "Certainly! Of course!" preamble common in smaller models |
| Fallback on agent failure | Returns ChromaDB policy excerpt instead of raw error — always useful to the user |

---

## Test Coverage Summary

| Test File | Phase | What It Covers |
|-----------|-------|----------------|
| `test_rag.py` | Phase 1 | Policy Q&A returns relevant content |
| `test_workflow.py` | Phase 3 | Leave submission → pending state |
| `test_agent.py` | Phase 4 | Onboarding multi-step decomposition |
| `test_day18.py` | Phase 4 | 5 guardrail groups + audit log |
| `test_day19.py` | All | 6 E2E test groups across all phases |
