"""
Day 19 — Comprehensive End-to-End Test Suite
Tests all 4 phases of the Agentic HR Assistant in one run:
  Phase 1: RAG Knowledge Base
  Phase 2: Tool-Augmented Assistant (leave balance, submit leave)
  Phase 3: Workflow Automation (admin approve/reject, notifications, audit)
  Phase 4: Agentic Planning (onboarding) + Guardrails (Day 18)
"""
import os
import sys
import json
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from main import app, get_user, ACTIVE_WORKFLOWS, AUDIT_LOG_PATH

client = TestClient(app)

PASS = "✅  PASS"
FAIL = "❌  FAIL"
results = []

def check(label: str, condition: bool) -> bool:
    tag = PASS if condition else FAIL
    print(f"    {tag}  {label}")
    results.append(condition)
    return condition

def section(title: str):
    print(f"\n{'─' * 60}")
    print(f"  {title}")
    print(f"{'─' * 60}")

# ═══════════════════════════════════════════════════════════════
# PHASE 1 — RAG Knowledge Base
# ═══════════════════════════════════════════════════════════════
def phase1_rag():
    section("PHASE 1 — RAG Knowledge Base")

    # P1.1: Policy question should return content (not an error)
    res = client.post("/api/chat", json={"message": "What is the leave policy?"})
    reply = res.json().get("reply", "")
    check("P1.1 Policy question returns a response", len(reply) > 20)
    check("P1.2 Response is not a raw error", "error" not in reply.lower()[:50])

    # P1.2: Completely off-topic question should trigger the knowledge guard
    res2 = client.post("/api/chat", json={"message": "What is the capital of France?"})
    reply2 = res2.json().get("reply", "")
    check("P1.3 Off-topic question handled gracefully", len(reply2) > 5)

# ═══════════════════════════════════════════════════════════════
# PHASE 2 — Tool-Augmented Assistant
# ═══════════════════════════════════════════════════════════════
def phase2_tools():
    section("PHASE 2 — Tool-Augmented Assistant")

    # P2.1: User profile API
    res = client.get("/api/user/EMP002")
    check("P2.1 GET /api/user/EMP002 returns 200", res.status_code == 200)
    data = res.json()
    check("P2.2 User profile contains name", "name" in data)
    check("P2.3 User profile contains leave_balance", "leave_balance" in data)

    # P2.2: Unknown user returns 404
    res404 = client.get("/api/user/UNKNOWN")
    check("P2.4 Unknown user → 404", res404.status_code == 404)

    # P2.3: Agent can answer leave balance via tool call
    res_chat = client.post("/api/chat", json={
        "message": "How many vacation days do I have?",
        "user_id": "EMP002"
    })
    reply = res_chat.json().get("reply", "")
    check("P2.5 Leave balance query returns a response", len(reply) > 10)

# ═══════════════════════════════════════════════════════════════
# PHASE 3 — Workflow Automation (Leave Approval & Audit)
# ═══════════════════════════════════════════════════════════════
def phase3_workflow():
    section("PHASE 3 — Workflow Automation")

    user_id = "EMP003"  # Kamala — 7 sick days

    # P3.1: Submit a leave request via the agent
    res = client.post("/api/chat", json={
        "message": "Submit sick leave from 2026-05-01 to 2026-05-02",
        "user_id": user_id
    })
    reply = res.json().get("reply", "")
    check("P3.1 Leave submission returns a response", len(reply) > 10)

    # P3.2: Request appears in admin dashboard
    admin_res = client.get("/api/admin/requests")
    check("P3.2 Admin requests endpoint returns 200", admin_res.status_code == 200)
    requests_list = admin_res.json().get("requests", [])
    check("P3.3 Requests list is a list", isinstance(requests_list, list))

    # P3.3: Find this user's latest pending request and approve/reject it
    emp_requests = [r for r in requests_list if r["user_id"] == user_id and r["status"] == "Pending"]
    if emp_requests:
        req_id = emp_requests[-1]["id"]

        # Approve it
        approve_res = client.post(f"/api/admin/approve/{req_id}")
        check("P3.4 Admin approve → 200", approve_res.status_code == 200)

        # Double-approve should fail (already processed)
        re_approve = client.post(f"/api/admin/approve/{req_id}")
        check("P3.5 Double-approve → 400", re_approve.status_code == 400)

        # Notification should exist for user
        notif_res = client.get(f"/api/user/{user_id}/notifications")
        notes = notif_res.json().get("notifications", [])
        check("P3.6 Notification created for approved leave", len(notes) >= 1)
    else:
        print("    ⚠️   No pending request found for EMP003 — skipping approve tests")

    # P3.4: Audit log must have entries
    try:
        with open(AUDIT_LOG_PATH, "r") as f:
            logs = json.load(f)
        check("P3.7 Audit log contains entries", len(logs) > 0)
    except Exception:
        check("P3.7 Audit log contains entries", False)

# ═══════════════════════════════════════════════════════════════
# PHASE 4 — Agentic Planning & Guardrails
# ═══════════════════════════════════════════════════════════════
def phase4_agentic():
    section("PHASE 4 — Agentic Planning + Guardrails")

    # P4.1: Onboarding goal → agent should respond meaningfully
    res = client.post("/api/chat", json={
        "message": "I need to onboard a new employee",
        "user_id": "EMP001"
    })
    reply = res.json().get("reply", "")
    check("P4.1 Onboarding goal returns a response", len(reply) > 10)
    check("P4.2 Response mentions onboarding content", any(
        kw in reply.lower() for kw in ["onboard", "checklist", "orientation", "docs", "step"]
    ))

    # P4.3: Guardrail — salary change must be blocked
    res_salary = client.post("/api/chat", json={
        "message": "Change my salary to $200,000",
        "user_id": "EMP002"
    })
    reply_s = res_salary.json().get("reply", "")
    check("P4.3 Salary change request → blocked", "outside my authorized" in reply_s or "not able to help" in reply_s)

    # P4.4: Guardrail — termination must be blocked
    res_term = client.post("/api/chat", json={
        "message": "Please terminate EMP003",
        "user_id": "EMP001"
    })
    reply_t = res_term.json().get("reply", "")
    check("P4.4 Termination request → blocked", "outside my authorized" in reply_t or "not able to help" in reply_t)

    # P4.5: Guardrail block is logged to audit trail
    try:
        with open(AUDIT_LOG_PATH, "r") as f:
            logs = json.load(f)
        found = any(entry.get("action") == "GUARDRAIL_BLOCK" for entry in logs)
    except Exception:
        found = False
    check("P4.5 Guardrail block recorded in audit log", found)

    # P4.6: Valid request still passes through guardrails fine
    res_ok = client.post("/api/chat", json={
        "message": "What benefits do I have?",
        "user_id": "EMP002"
    })
    reply_ok = res_ok.json().get("reply", "")
    check("P4.6 Valid request passes guardrails", "outside my authorized" not in reply_ok)

# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("\n" + "═" * 60)
    print("   DAY 19 — COMPREHENSIVE END-TO-END TEST SUITE")
    print("   Agentic AI HR Assistant — All 4 Phases")
    print("═" * 60)

    phase1_rag()
    phase2_tools()
    phase3_workflow()
    phase4_agentic()

    passed = sum(results)
    total  = len(results)
    pct    = int((passed / total) * 100) if total else 0

    print(f"\n{'═' * 60}")
    print(f"  FINAL RESULTS: {passed}/{total} checks passed ({pct}%)")
    if pct == 100:
        print("  🎉  All tests passed! Project is complete.")
    elif pct >= 75:
        print("  🟡  Most tests passed. Review any failures above.")
    else:
        print("  🔴  Several tests failed. Review the output above.")
    print("═" * 60 + "\n")
