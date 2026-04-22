# Aria — Agentic HR Assistant

> A 4-week internship project demonstrating an evolution from a simple RAG chatbot to a fully autonomous, tool-using AI HR agent — built with FastAPI, LangChain, ChromaDB, and Ollama.

---

## 🚀 Quick Start

```bash
# 1. Clone & enter the project
cd hr2

# 2. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set your Ollama model (default: llama3)
echo "OLLAMA_MODEL=llama3" > .env

# 5. Pull the model (Ollama must be running)
ollama pull llama3

# 6. Ingest HR policy documents into ChromaDB
python scripts/ingest.py

# 7. Start the server
uvicorn main:app --reload

# Open http://localhost:8000
```

---

## 📁 Project Structure

```
hr2/
├── main.py                    # FastAPI app — all routes, tools, agent logic
├── requirements.txt
├── .env                       # OLLAMA_MODEL config
│
├── data/
│   ├── hrms.json              # Mock employee database (4 employees)
│   ├── requests_db.json       # Persisted leave requests
│   ├── audit_log.json         # Immutable audit trail
│   └── hr_policies/           # Source HR documents (Markdown)
│       ├── leave_policy.md
│       ├── benefits_summary.md
│       ├── conduct_guidelines.md
│       ├── performance_management.md
│       └── recruitment_onboarding.md
│
├── chroma_db/                 # ChromaDB vector store (auto-generated)
│
├── static/                    # Frontend (served by FastAPI)
│   ├── index.html             # Main chat UI
│   ├── admin.html             # Admin dashboard
│   ├── script.js              # Chat frontend logic
│   ├── admin.js               # Admin dashboard logic
│   └── style.css              # Premium dark UI styles
│
└── scripts/
    ├── ingest.py              # Document → ChromaDB ingestion script
    ├── test_rag.py            # Phase 1 RAG tests
    ├── test_agent.py          # Phase 4 agentic planning test
    ├── test_workflow.py       # Phase 3 workflow tests
    ├── test_day18.py          # Day 18 guardrail tests
    └── test_day19.py          # Day 19 comprehensive E2E test suite
```

---

## 🏗️ Architecture

```
Browser (User)
    │
    │  HTTP (REST)
    ▼
FastAPI Server  (main.py)
    │
    ├─── Static Files  →  /static/  (HTML + JS + CSS)
    │
    └─── /api/chat  ──────────────────────────────────────────────┐
              │                                                     │
              │ 1. Resolve user context (HRMS_DB)                  │
              │ 2. Pre-flight guardrail check (BLOCKED_PATTERNS)   │
              │ 3. ChromaDB similarity search (top-3 policy chunks) │
              │ 4. Invoke ReAct Agent                              │
              │         │                                           │
              │    LangChain AgentExecutor                          │
              │         │                                           │
              │    Ollama LLM (llama3)  ◄──► Tools:               │
              │                              ├ get_leave_balance    │
              │                              ├ submit_leave         │
              │                              ├ get_onboarding_checklist
              │                              └ complete_onboarding_step
              │                                                     │
              └─────────────────────────────────────────────────────┘
                                    │
                         reply JSON  {"reply": "..."}
                                    │
                                Browser renders
```

---

## 📋 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/user/{user_id}` | Get employee profile + leave balance |
| `GET`  | `/api/user/{user_id}/notifications` | Fetch unread notifications |
| `POST` | `/api/chat` | Send message to the HR agent |
| `GET`  | `/api/admin/requests` | List all leave requests |
| `POST` | `/api/admin/approve/{id}` | Admin approves a request |
| `POST` | `/api/admin/reject/{id}` | Admin rejects a request |

### POST `/api/chat` payload
```json
{
  "message": "How many sick days do I have left?",
  "user_id": "EMP002"
}
```

---

## 👤 Demo Employees

| ID | Name | Role | Dept |
|----|------|------|------|
| EMP001 | Aarati | HR Manager | Human Resources |
| EMP002 | Bikash | Software Engineer | Engineering |
| EMP003 | Kamala | Marketing Analyst | Marketing |
| EMP004 | Dipesh | Finance Intern | Finance |

---

## 🧪 Running Tests

```bash
# Phase 1 — RAG Q&A
python scripts/test_rag.py

# Phase 4 — Agentic planning (onboarding)
python scripts/test_agent.py

# Day 18 — Guardrail security tests
python scripts/test_day18.py

# Day 19 — Full end-to-end test suite (all phases)
python scripts/test_day19.py
```

---

## 🗓️ Development Journey (20 Days)

| Phase | Days | Feature |
|-------|------|---------|
| **Phase 1** | 1–5 | RAG pipeline: ChromaDB + Ollama policy Q&A |
| **Phase 2** | 6–10 | Tool use: HRMS data lookup + leave balance |
| **Phase 3** | 11–15 | Workflow engine: leave submission, admin approval, audit log |
| **Phase 4** | 16–20 | Agentic loop (ReAct), guardrails, E2E testing, final docs |

---

## 🔒 Security Features (Day 18)

The agent refuses sensitive requests **before** they reach the LLM:
- Salary / compensation changes
- Employee termination requests
- Legal or disciplinary actions
- Out-of-scope IT requests (build website, install software)
- Identity manipulation (change employee ID)

All blocked requests are recorded in `data/audit_log.json`.
