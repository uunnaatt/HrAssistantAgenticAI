# 🚀 Project Walkthrough: Aria Agentic HR Assistant

Welcome to the complete documentation of the **Agentic HR Assistant** project. This document provides a detailed, day-by-day breakdown of the architectural evolution, the logic applied, and the specific files responsible for each task.

---

## 📅 Phase 1: RAG-Based HR Assistant (Days 1–5)
**Goal:** Build a chatbot that can answer HR policy questions using a local knowledge base.

### Day 1–2: Project Foundation
- **Tasks:** Fixed the backend repository structure and created the frontend templates.
- **Files:**
    - [main.py](file:///Users/unnatits/Desktop/my-internship-task/hr2/main.py): Initialized the FastAPI server and defined the basic `/api/chat` route.
    - `static/index.html` & `static/style.css`: Built a premium, glassmorphism-based chat interface.
- **Logic:** Served static files using FastAPI's `StaticFiles` mount to create a seamless web application.

### Day 3: Knowledge Base & Ingestion
- **Tasks:** Gathered HR documents and implemented the chunking/embedding logic.
- **Files:**
    - [scripts/ingest.py](file:///Users/unnatits/Desktop/my-internship-task/hr2/scripts/ingest.py): The core ingestion script.
    - `data/hr_policies/`: A collection of markdown files (`leave_policy.md`, `benefits_summary.md`, etc.).
- **Logic:** Used **Chunking Method** (`RecursiveCharacterTextSplitter`) to split documents into 500-character chunks with a 50-character overlap. This ensures the AI has enough context without being overwhelmed.

### Day 4–5: The RAG Pipeline
- **Tasks:** Integrated a vector database and the LLM for grounded Q&A.
- **Files:**
    - `chroma_db/`: Local persistent vector store.
    - [main.py](file:///Users/unnatits/Desktop/my-internship-task/hr2/main.py): Integrated **ChromaDB** for similarity search.
- **Logic:** **Retrieval-Augmented Generation (RAG)**. When a user asks a question, the system searches ChromaDB for the top-3 most relevant policy chunks and provides them as context to the Mistral AI model.

---

## 📅 Phase 2: Tool-Augmented Assistant (Days 6–10)
**Goal:** Give the assistant "hands" to interact with live employee data.

### Day 6–7: User Context & Mock HRMS
- **Tasks:** Created a mock database of employees and implemented user session logic.
- **Files:**
    - `data/hrms.json`: A JSON-based database containing employee IDs, names, and leave balances.
- **Logic:** Added a `user_id` selector to the frontend. The backend now looks up the employee in `hrms.json` before every chat, allowing the AI to know "who" it is talking to.

### Day 8–10: Tool Integration (Function Calling)
- **Tasks:** Introduced Python-based tools that the AI can call.
- **Files:**
    - [main.py](file:///Users/unnatits/Desktop/my-internship-task/hr2/main.py): Defined `@tool` functions: `get_leave_balance` and `submit_leave`.
- **Logic:** **Function Calling**. The LLM is instructed that if it needs live data (like leave balance), it must output a specific JSON "Action" instead of just answering.

---

## 📅 Phase 3: Workflow Automation (Days 11–15)
**Goal:** Automate complex HR processes like multi-step leave applications.

### Day 11–12: Workflow Engine
- **Tasks:** Handled partial data and stateful conversations.
- **Logic:** **State Management**. If a user says "I want leave" but forgets the date, the agent stores the request in an `ACTIVE_WORKFLOWS` dictionary and asks "For what dates?" rather than failing.

### Day 13–14: Human-in-the-Loop (Admin UI)
- **Tasks:** Built an interface for HR Managers to approve/reject requests.
- **Files:**
    - `static/admin.html` & `static/admin.js`: The dashboard for HR administrators.
    - `data/requests_db.json`: Persists all pending and processed requests.
- **Logic:** **Admin Override**. The bot doesn't deduct leave immediately; it creates a "Pending" record that a human must approve.

### Day 15: The Audit Trail
- **Tasks:** Ensured accountability for all sensitive actions.
- **Files:**
    - `data/audit_log.json`: An immutable log of every major action taken by the AI or Admins.
- **Logic:** Every `submit_leave` or `approve` action calls `log_audit()` to record the timestamp, user, and action details.

---

## 📅 Phase 4: Agentic AI Assistant (Days 16–20)
**Goal:** Shift from a reactive bot to an autonomous agent that reasons and plans.

### Day 16–17: ReAct Agentic Planning
- **Tasks:** Upgraded the AI to use the ReAct (Reason + Act) paradigm.
- **Logic:** The agent now thinks before it acts. If you say "Onboard a new hire," it doesn't just answer; it plans: 1. Get checklist -> 2. Execute Step 1 -> 3. Execute Step 2... autonomously.

### Day 18: Security Guardrails
- **Tasks:** Implemented strict barriers against unauthorized requests.
- **Logic:** **Pre-flight Guardrail Check**. Before the AI even sees the message, a list of `BLOCKED_PATTERNS` (salary, terminate, lawsuit) is checked. If a match is found, the request is immediately rejected and logged in the audit trail.

### Day 19: End-to-End Testing
- **Tasks:** Verified every feature from all 4 phases.
- **Files:**
    - `scripts/test_day19.py`: A comprehensive suite covering RAG, tools, and security.

### Day 20: Mistral AI Integration & Final Handover
- **Tasks:** Transitioned from local Ollama to **Mistral AI (Mistral Large)** for superior reasoning and speed.
- **Files:**
    - [main.py](file:///Users/unnatits/Desktop/my-internship-task/hr2/main.py): Updated to use `ChatMistralAI` with your API key.
    - [requirements.txt](file:///Users/unnatits/Desktop/my-internship-task/hr2/requirements.txt): Updated dependencies.

---

## 🛠️ Summary of Final Architecture

| Component | Responsibility | Tech Used |
| :--- | :--- | :--- |
| **Brain** | Reasoning & Planning | Mistral Large (Cloud API) |
| **Memory** | HR Policies | ChromaDB + Sentence Transformers |
| **Hands** | Executing Tasks | Custom Python Tools (leave, onboarding) |
| **Eyes** | Interfaces | HTML/JS/CSS (Responsive & Premium) |
| **Guard** | Security | Pre-flight Guardrails + Admin Audit Logs |

**The project is now fully complete and ready for deployment.**
