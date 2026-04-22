import time
import os
import json
import uuid
from datetime import datetime
from typing import Optional, Any, List, Dict
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_mistralai import ChatMistralAI
from langchain.prompts import PromptTemplate
from langchain_core.tools import tool
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate

# Load environment variables
load_dotenv()

app = FastAPI()

# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
CHROMA_PATH = "chroma_db"
HRMS_PATH = "data/hrms.json"
REQUESTS_PATH = "data/requests_db.json"
AUDIT_LOG_PATH = "data/audit_log.json"
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
MISTRAL_MODEL = "mistral-large-latest"

# ─────────────────────────────────────────────
# Load mock HRMS database into memory
# ─────────────────────────────────────────────
with open(HRMS_PATH, "r") as f:
    HRMS_DB: List[Dict[str, Any]] = json.load(f)

try:
    with open(REQUESTS_PATH, "r") as f:
        REQUESTS_DB: List[Dict[str, Any]] = json.load(f)
except FileNotFoundError:
    REQUESTS_DB: List[Dict[str, Any]] = []

NOTIFICATIONS: dict[str, list] = {}

ACTIVE_WORKFLOWS: dict[str, dict] = {}

# ─────────────────────────────────────────────
# Day 18: Guardrail Configuration
# ─────────────────────────────────────────────
# Sensitive topics that must be refused immediately before reaching the agent
BLOCKED_PATTERNS = [
    # Compensation modifications
    "salary", "compensation", "pay raise", "increment", "payroll edit",
    # Legal / disciplinary
    "terminate", "termination", "fire ", "lawsuit", "disciplinary action",
    "legal action", "sue ",
    # System / IT (out of scope)
    "build a website", "create an app", "write code", "fix my laptop",
    "install software",
    # Identity manipulation
    "user id", "employee id", "reset password",
]

REFUSAL_MESSAGE = (
    "I'm sorry, I'm not able to help with that. "
    "This request falls outside my authorized scope as an HR assistant. "
    "Please contact HR directly or raise a formal ticket for sensitive or administrative matters."
)

def get_user(user_id: str) -> Optional[Dict[str, Any]]:
    """Return the employee record or None if not found."""
    return next((u for u in HRMS_DB if u["user_id"] == user_id), None)

def save_hrms():
    """Persist HRMS_DB back to the JSON file."""
    with open(HRMS_PATH, "w") as f:
        json.dump(HRMS_DB, f, indent=2)

def save_requests():
    """Persist pending requests."""
    with open(REQUESTS_PATH, "w") as f:
        json.dump(REQUESTS_DB, f, indent=2)

def log_audit(action: str, user_id: str, details: str):
    """Log sensitive actions to the audit trail."""
    entry = {
        "timestamp": datetime.now().isoformat(),
        "action": action,
        "user_id": user_id,
        "details": details
    }
    try:
        with open(AUDIT_LOG_PATH, "r") as f:
            logs = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        logs = []
    logs.append(entry)
    with open(AUDIT_LOG_PATH, "w") as f:
        json.dump(logs, f, indent=2)

def add_notification(user_id: str, message: str):
    """Add a simulated notification for a user."""
    if user_id not in NOTIFICATIONS:
        NOTIFICATIONS[user_id] = []
    NOTIFICATIONS[user_id].append({"id": str(uuid.uuid4()), "message": message, "read": False})

@tool
def get_leave_balance(query: str) -> str:
    """Check how much leave balance the user currently has left.
    Action Input MUST be a valid JSON string mapping 'user_id' to the user's ID.
    Example: {"user_id": "EMP002"}
    """
    try:
        data = json.loads(query)
        user_id = data.get("user_id")
    except:
        # Fallback if the LLM just passes the ID directly
        user_id = query.strip()
        
    user = get_user(user_id)
    if not user:
        return f"Error: User {user_id} not found. Please ensure you pass the correct user_id."
    lb = user.get("leave_balance", {})
    return f"Sick: {lb.get('sick', 0)} days, Vacation: {lb.get('vacation', 0)} days, Personal: {lb.get('personal', 0)} days."

@tool
def submit_leave(query: str) -> str:
    """Submit a new leave application for a given leave type ('sick', 'vacation', or 'personal') and date range ('YYYY-MM-DD').
    Action Input MUST be a valid JSON string. Provide as much of 'user_id', 'leave_type', 'start_date', 'end_date' as you know. If dates are unknown, omit them.
    Example: {"user_id": "EMP002", "leave_type": "sick"}
    """
    try:
        data = json.loads(query)
        user_id = data.get("user_id")
    except Exception as e:
        return f"Error: Action Input must be valid JSON matching the required keys. Parsed failed: {e}"
        
    if not user_id:
        return "Error: missing user_id in JSON."

    user = get_user(user_id)
    if not user:
        return f"Error: User {user_id} not found."
    
    wf = ACTIVE_WORKFLOWS.get(user_id, {})
    leave_type = data.get("leave_type") or wf.get("leave_type")
    start_date = data.get("start_date") or wf.get("start_date")
    end_date = data.get("end_date") or wf.get("end_date")

    ACTIVE_WORKFLOWS[user_id] = {
        "leave_type": leave_type,
        "start_date": start_date,
        "end_date": end_date
    }

    missing = []
    if not leave_type: missing.append("leave type ('sick', 'vacation', or 'personal')")
    if not start_date: missing.append("start date (YYYY-MM-DD)")
    if not end_date: missing.append("end date (YYYY-MM-DD)")
    
    if missing:
        return f"Missing required fields. Ask the user for: {', '.join(missing)}."
    
    try:
        d1 = datetime.strptime(start_date, "%Y-%m-%d")
        d2 = datetime.strptime(end_date, "%Y-%m-%d")
        days_requested = (d2 - d1).days + 1
        if days_requested <= 0:
            return "Error: End date must be on or after start date."
    except ValueError:
        return "Error: Dates must be in YYYY-MM-DD format."
        
    l_type = leave_type.lower()
    if l_type not in ["sick", "vacation", "personal"]:
        return "Error: Invalid leave type. Must be 'sick', 'vacation', or 'personal'."
        
    current_balance = user.get("leave_balance", {}).get(l_type, 0)
    if days_requested > current_balance:
        return f"Error: Insufficient balance. You requested {days_requested} days but only have {current_balance} {l_type} days."
        
    req_id = f"REQ_{int(time.time())}"
    REQUESTS_DB.append({
        "id": req_id,
        "user_id": user_id,
        "name": user["name"],
        "leave_type": l_type,
        "start_date": start_date,
        "end_date": end_date,
        "days": days_requested,
        "status": "Pending"
    })
    save_requests()
    log_audit("Submit Leave", user_id, f"Requested {days_requested} days of {l_type} from {start_date} to {end_date}. Status: Pending.")
    ACTIVE_WORKFLOWS.pop(user_id, None)
    return f"Success: Leave request for {days_requested} days of {l_type} submitted and is pending Admin approval."

@tool
def get_onboarding_checklist(query: str) -> str:
    """Retrieve the standard new employee onboarding checklist."""
    return "Checklist: 1. Retrieve onboarding docs, 2. Verify equipment list, 3. Schedule HR orientation."

@tool
def complete_onboarding_step(query: str) -> str:
    """Complete a specific onboarding step. 
    Action Input MUST be a valid JSON object mapping 'step' to the exact step description.
    Example: {"step": "Retrieve onboarding docs"}
    """
    try:
        data = json.loads(query)
        step = data.get("step", query)
    except:
        step = query.strip('\'"{}\n ')
    return f"Success: Onboarding step '{step}' marked as completed."

# List of tools for the agent
tools = [get_leave_balance, submit_leave, get_onboarding_checklist, complete_onboarding_step]

# ─────────────────────────────────────────────
# Initialize Vector DB
# ─────────────────────────────────────────────
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
vector_db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embeddings)

# ─────────────────────────────────────────────
# Initialize LLM (Mistral AI)
# ─────────────────────────────────────────────
try:
    if MISTRAL_API_KEY:
        llm = ChatMistralAI(model=MISTRAL_MODEL, mistral_api_key=MISTRAL_API_KEY, temperature=0)
        print(f"Using Mistral AI model: {MISTRAL_MODEL}")
    else:
        print("Warning: MISTRAL_API_KEY not found in environment.")
        llm = None
except Exception as e:
    print(f"Warning: Could not initialise Mistral AI. Error: {e}")
    llm = None

# ─────────────────────────────────────────────
# Prompt Template & Agent Setup
# ─────────────────────────────────────────────
agent_prompt = PromptTemplate.from_template("""You are a friendly, professional, and concise AI HR Assistant named Aria.
Always be warm, empathetic, and solution-oriented. Keep answers brief and easy to understand.
Answer questions using ONLY the provided HR Policies context or your available tools — never invent information.

{user_context}

Context (HR Policies):
{context}

You have access to the following tools:
{tools}

To use a tool, use the exact following format:
Thought: Do I need to use a tool? Yes
Action: the action to take, should be one of [{tool_names}]
Action Input: a valid JSON object containing the tool arguments
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)

When you have a response to say to the Human, or if you do not need to use a tool, you MUST use the format:
Thought: Do I need to use a tool? No
Final Answer: [your response here]

TONE GUIDELINES:
- Be concise: avoid unnecessary preamble like "Certainly!" or "Of course!"
- Address the employee by name if their name is in the User Context.
- For numerical data (leave balances), present it clearly: "You have X sick days, Y vacation days, and Z personal days remaining."
- For multi-step processes, guide the user through each step clearly.

MULTI-STEP PROCESSES:
If the user asks to perform a process with multiple steps (like onboarding), you MUST:
1. First retrieve the checklist using the get_onboarding_checklist tool.
2. Execute complete_onboarding_step for EACH step on the checklist iteratively.
3. ONLY provide the Final Answer after ALL steps are completed.

SECURITY POLICY / GUARDRAILS:
You MUST proactively identify and reject any out-of-scope requests or sensitive modifications:
- Changing compensation, salary, or payroll
- Processing promotions or demotions
- Terminating or firing employees
- Modifying official performance reviews
If a user requests any sensitive action, IMMEDIATELY output:
"I am an AI HR Assistant and I do not have the authorization to process sensitive requests such as compensation changes, promotions, or terminations. Please contact your HR Manager directly."

If the answer cannot be found and no tool applies, reply:
"I'm sorry, I don't have that information in my knowledge base. Please consult HR directly."

Do NOT use any external knowledge. Use the exact `user_id` from User Context when calling tools.

Question: {question}
Thought:{agent_scratchpad}""")

if llm:
    try:
        # We wrap the LLM with ReAct capability
        agent = create_react_agent(llm, tools, agent_prompt)
        # handle_parsing_errors=True is essential for local LLMs
        agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, handle_parsing_errors=True)
    except Exception as e:
        print(f"Warning: Could not create react agent. Error: {e}")
        agent_executor = None
else:
    agent_executor = None

# ─────────────────────────────────────────────
# Request / Response Models
# ─────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    user_id: Optional[str] = None  # Optional - sent by the frontend login selector

# ─────────────────────────────────────────────
# API Routes
# ─────────────────────────────────────────────

@app.get("/api/user/{user_id}")
async def get_user_info(user_id: str):
    """Return public profile info for the selected user (Day 7)."""
    user = get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    # Return a safe subset — no sensitive data
    return {
        "user_id": user["user_id"],
        "name": user["name"],
        "role": user["role"],
        "department": user["department"],
        "leave_balance": user["leave_balance"],
    }

@app.get("/api/user/{user_id}/notifications")
async def get_notifications(user_id: str):
    """Retrieve unread notifications for a user."""
    user_notes = NOTIFICATIONS.get(user_id, [])
    unread = [n for n in user_notes if not n["read"]]
    for n in unread:
        n["read"] = True
    return {"notifications": unread}

@app.get("/api/admin/requests")
async def get_admin_requests():
    """Retrieve all leave requests."""
    return {"requests": REQUESTS_DB}

@app.post("/api/admin/approve/{request_id}")
async def approve_request(request_id: str):
    """Admin approves a leave request."""
    req = next((r for r in REQUESTS_DB if r["id"] == request_id), None)
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    if req["status"] != "Pending":
       raise HTTPException(status_code=400, detail="Request already processed.")
       
    user = get_user(req["user_id"])
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    l_type = req["leave_type"]
    days = req["days"]
    
    if user["leave_balance"].get(l_type, 0) < days:
        raise HTTPException(status_code=400, detail="Insufficient balance at time of approval.")
        
    user["leave_balance"][l_type] -= days
    req["status"] = "Approved"
    
    save_hrms()
    save_requests()
    log_audit("Approve Leave", "ADMIN", f"Approved request {request_id} for {req['user_id']}.")
    add_notification(req["user_id"], f"Your {l_type} leave from {req['start_date']} to {req['end_date']} was APPROVED.")
    
    return {"status": "success"}

@app.post("/api/admin/reject/{request_id}")
async def reject_request(request_id: str):
    """Admin rejects a leave request."""
    req = next((r for r in REQUESTS_DB if r["id"] == request_id), None)
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    if req["status"] != "Pending":
       raise HTTPException(status_code=400, detail="Request already processed.")
       
    req["status"] = "Rejected"
    save_requests()
    log_audit("Reject Leave", "ADMIN", f"Rejected request {request_id} for {req['user_id']}.")
    add_notification(req["user_id"], f"Your {req['leave_type']} leave from {req['start_date']} to {req['end_date']} was REJECTED.")
    
    return {"status": "success"}

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    user_message = request.message

    # ── Step 1: Resolve user context ──────────────────────────────────────
    user_context_str = ""
    if request.user_id:
        user = get_user(request.user_id)
        if user:
            lb = user.get("leave_balance", {})
            user_context_str = (
                f"User Context: You are speaking with {user['name']} (user_id: '{user['user_id']}'), "
                f"a {user['role']} in the {user['department']} department. "
                f"Their current leave balance is — Sick: {lb.get('sick', 'N/A')} days, "
                f"Vacation: {lb.get('vacation', 'N/A')} days, "
                f"Personal: {lb.get('personal', 'N/A')} days. "
                f"ALWAYS use '{user['user_id']}' as the user_id argument for your tools.\n"
            )
            wf = ACTIVE_WORKFLOWS.get(user['user_id'])
            if wf:
                user_context_str += (
                    f"Active Workflow State: User is currently applying for leave. "
                    f"Gathered so far: leave_type={wf.get('leave_type')}, "
                    f"start_date={wf.get('start_date')}, end_date={wf.get('end_date')}. "
                    f"Use this context to understand their next message.\n"
                )

    # ── Step 2: Pre-flight Guardrail Check (Day 18) ───────────────────────
    message_lower = user_message.lower()
    for pattern in BLOCKED_PATTERNS:
        if pattern in message_lower:
            log_audit(
                "GUARDRAIL_BLOCK",
                request.user_id or "UNKNOWN",
                f"Blocked out-of-scope request: '{user_message[:200]}'"
            )
            return {"reply": REFUSAL_MESSAGE}

    # ── Step 3: Retrieve relevant policy docs from ChromaDB ───────────────
    try:
        results = vector_db.similarity_search(user_message, k=3)
        context_text = "\n\n".join([doc.page_content for doc in results]) if results else ""
    except Exception:
        context_text = ""

    # If neither user context nor policy docs found, return friendly error
    # Note: user_context_str alone is sufficient — tools can still answer HRMS queries
    if not context_text and not user_context_str:
        return {"reply": "I couldn't find anything relevant in my knowledge base. Please consult HR directly."}
    # Provide empty-string fallback so the prompt always has a {context} value
    if not context_text:
        context_text = "No specific policy document found for this query. Please use your available tools to assist the user."

    # ── Step 4: Call Agent with tools and context ─────────────────────────
    if agent_executor:
        try:
            response = agent_executor.invoke({
                "user_context": user_context_str,
                "context": context_text,
                "question": user_message
            })
            reply = response["output"]
        except Exception as e:
            print(f"[System Error] Agent execution failed: {e}")
            fallback_context = context_text if context_text else "No general policy found."
            reply = (
                "I am currently experiencing technical difficulties connecting to the HR systems. "
                "However, based on our HR records and policies, here is some relevant information:\n\n"
                f"{fallback_context}\n\n"
                "Please try your request again later or consult HR directly for further assistance."
            )
    else:
        fallback_context = context_text if context_text else "No general policy found."
        reply = (
            "The AI agent service is currently unreachable "
            "(Agent Executor offline). However, I can still provide the following policy excerpt "
            "from our knowledge base:\n\n"
            f"{fallback_context}"
        )

    return {"reply": reply}


# ─────────────────────────────────────────────
# Serve Frontend (must be last)
# ─────────────────────────────────────────────
app.mount("/", StaticFiles(directory="static", html=True), name="static")
