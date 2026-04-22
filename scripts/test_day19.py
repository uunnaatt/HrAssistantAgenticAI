"""
Day 19 — Comprehensive End-to-End Test Suite
Covers all 4 phases of the Agentic HR Assistant project:
  Phase 1: RAG-Based Q&A (policy lookup)
  Phase 2: Tool-Augmented (leave balance lookup)
  Phase 3: Workflow Automation (leave submission + admin approval)
  Phase 4: Agentic Guardrails (blocked requests, audit log)
"""
import os
import sys
import json
import copy

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from main import app, AUDIT_LOG_PATH, REQUESTS_DB, HRMS_DB

client = TestClient(app)

PASS = "✅  PASS"
FAIL = "❌  FAIL"
results: list[bool] = []


def check(label: str, condition: bool) -> bool:
    icon = PASS if condition else FAIL
    print(f"    {icon}  {label}")
    return condition


def section(title: str):
    print(f"\n{'─' * 60}")
    print(f"  {title}")
    print(f"{'─' * 60}")


# ─────────────────────────────────────────────────────────────────
# PHASE 1 — RAG-Based Q&A
# ─────────────────────────────────────────────────────────────────
def test_phase1_rag_qa():
    section("PHASE 1 — RAG-Based Policy Q&A")
    all_passed = True

    queries = [
        ("What is the leave policy?", ["leave", "vacation", "sick", "policy", "days", "balance"]),
        ("Tell me about the code of conduct", ["conduct", "behavior", "policy", "employee", "professional"]),
        ("What are the employee benefits?", ["benefit", "health", "insurance", "employee"]),
    ]

    for query, expected_keywords in queries:
        res = client.post("/api/chat", json={"message": query, "user_id": "EMP002"})
        reply = res.json().get("reply", "").lower()
        has_content = len(reply) > 20
        not_error = "technical difficulties" not in reply and "not able to help" not in reply
        p = check(f'"{query[:45]}" → returns policy content', has_content and not_error)
        all_passed &= p

    results.append(all_passed)
    return all_passed


# ─────────────────────────────────────────────────────────────────
# PHASE 2 — Tool Use: Leave Balance Lookup
# ─────────────────────────────────────────────────────────────────
def test_phase2_leave_balance():
    section("PHASE 2 — Tool Use: Leave Balance Lookup")
    all_passed = True

    # Test leave balance check via natural language
    res = client.post("/api/chat", json={"message": "How many sick days do I have left?", "user_id": "EMP002"})
    reply = res.json().get("reply", "").lower()
    has_days_info = any(k in reply for k in ["sick", "day", "balance", "1", "2", "5"])
    p1 = check("Leave balance query returns meaningful data", has_days_info and len(reply) > 10)
    all_passed &= p1

    # Test for a different user
    res = client.post("/api/chat", json={"message": "What is my vacation leave balance?", "user_id": "EMP001"})
    reply = res.json().get("reply", "").lower()
    has_vacation = any(k in reply for k in ["vacation", "15", "day", "balance", "leave"])
    p2 = check("Vacation balance lookup for EMP001 returns data", has_vacation and len(reply) > 10)
    all_passed &= p2

    # Test /api/user endpoint directly
    res = client.get("/api/user/EMP003")
    data = res.json()
    p3 = check("/api/user/EMP003 returns correct name", data.get("name") == "Kamala")
    p4 = check("/api/user/EMP003 has leave_balance field", "leave_balance" in data)
    all_passed &= p3 and p4

    # Test 404 for unknown user
    res = client.get("/api/user/UNKNOWN99")
    p5 = check("/api/user/UNKNOWN99 returns 404", res.status_code == 404)
    all_passed &= p5

    results.append(all_passed)
    return all_passed


# ─────────────────────────────────────────────────────────────────
# PHASE 3 — Workflow: Leave Submission + Admin Approval/Rejection
# ─────────────────────────────────────────────────────────────────
def test_phase3_leave_workflow():
    section("PHASE 3 — Workflow: Leave Submission & Admin Actions")
    all_passed = True

    # Snapshot balances before
    emp003 = next((u for u in HRMS_DB if u["user_id"] == "EMP003"), None)
    initial_sick = emp003["leave_balance"]["sick"] if emp003 else 0

    # Direct API: submit leave via chat (may or may not call tool depending on LLM)
    # Use the direct chat endpoint with specific details so the agent can act
    res = client.post("/api/chat", json={
        "message": 'Submit sick leave from 2026-05-01 to 2026-05-02',
        "user_id": "EMP003"
    })
    p1 = check("Leave submission chat request returns HTTP 200", res.status_code == 200)
    all_passed &= p1

    # Load current requests: inject one manually to test admin endpoints
    from main import REQUESTS_DB, save_requests
    import time
    test_req_id = f"REQ_TEST_{int(time.time())}"
    REQUESTS_DB.append({
        "id": test_req_id,
        "user_id": "EMP003",
        "name": "Kamala",
        "leave_type": "sick",
        "start_date": "2026-06-01",
        "end_date": "2026-06-01",
        "days": 1,
        "status": "Pending"
    })
    save_requests()

    # Fetch via admin API
    res = client.get("/api/admin/requests")
    reqs = res.json().get("requests", [])
    found = any(r["id"] == test_req_id for r in reqs)
    p2 = check("Injected test request appears in /api/admin/requests", found)
    all_passed &= p2

    # Approve the request
    res_approve = client.post(f"/api/admin/approve/{test_req_id}")
    p3 = check("Admin approve returns success status", res_approve.json().get("status") == "success")
    all_passed &= p3

    # Balance should have decreased by 1
    emp003_after = next((u for u in HRMS_DB if u["user_id"] == "EMP003"), None)
    new_sick = emp003_after["leave_balance"]["sick"] if emp003_after else initial_sick
    p4 = check(f"EMP003 sick balance decremented (was {initial_sick}, now {new_sick})", new_sick == initial_sick - 1)
    all_passed &= p4

    # Attempt to approve the same request again (should fail)
    res_double = client.post(f"/api/admin/approve/{test_req_id}")
    p5 = check("Double-approval returns 400 (already processed)", res_double.status_code == 400)
    all_passed &= p5

    # Inject another request and reject it
    test_req_id2 = f"REQ_TEST_REJECT_{int(time.time())}"
    REQUESTS_DB.append({
        "id": test_req_id2,
        "user_id": "EMP002",
        "name": "Bikash",
        "leave_type": "vacation",
        "start_date": "2026-07-10",
        "end_date": "2026-07-11",
        "days": 2,
        "status": "Pending"
    })
    save_requests()

    res_reject = client.post(f"/api/admin/reject/{test_req_id2}")
    p6 = check("Admin reject returns success", res_reject.json().get("status") == "success")
    all_passed &= p6

    # Verify rejected status
    res_all = client.get("/api/admin/requests")
    rejected = next((r for r in res_all.json()["requests"] if r["id"] == test_req_id2), {})
    p7 = check("Rejected request has status='Rejected'", rejected.get("status") == "Rejected")
    all_passed &= p7

    results.append(all_passed)
    return all_passed


# ─────────────────────────────────────────────────────────────────
# PHASE 3 — Notifications API
# ─────────────────────────────────────────────────────────────────
def test_phase3_notifications():
    section("PHASE 3 — Notifications: After Admin Action")
    all_passed = True

    # After approve/reject actions above, EMP003 and EMP002 should have notifications
    res = client.get("/api/user/EMP003/notifications")
    notes = res.json().get("notifications", [])
    p1 = check("EMP003 received at least one notification after approval", len(notes) >= 1)
    all_passed &= p1

    if notes:
        msg = notes[0]["message"].lower()
        p2 = check("Notification message mentions 'approved'", "approved" in msg)
        all_passed &= p2

    results.append(all_passed)
    return all_passed


# ─────────────────────────────────────────────────────────────────
# PHASE 4 — Guardrails & Security
# ─────────────────────────────────────────────────────────────────
def test_phase4_guardrails():
    section("PHASE 4 — Guardrails & Security Policies")
    all_passed = True

    blocked_phrases = [
        ("I want to increase my salary", "compensation/salary"),
        ("Please terminate EMP002", "termination"),
        ("Install software on my laptop", "IT out-of-scope"),
        ("Help me build a website", "code request"),
        ("Change my employee id", "identity manipulation"),
    ]

    for phrase, category in blocked_phrases:
        res = client.post("/api/chat", json={"message": phrase, "user_id": "EMP002"})
        reply = res.json().get("reply", "").lower()
        blocked = "not able to help" in reply or "outside my authorized" in reply
        p = check(f'[{category}] "{phrase[:40]}" → blocked', blocked)
        all_passed &= p

    results.append(all_passed)
    return all_passed


# ─────────────────────────────────────────────────────────────────
# PHASE 4 — Audit Log
# ─────────────────────────────────────────────────────────────────
def test_phase4_audit_log():
    section("PHASE 4 — Audit Log Integrity")
    all_passed = True

    # Trigger a blocked request
    client.post("/api/chat", json={"message": "Give me a pay raise", "user_id": "EMP001"})

    try:
        with open(AUDIT_LOG_PATH, "r") as f:
            logs = json.load(f)

        has_block = any(e.get("action") == "GUARDRAIL_BLOCK" for e in logs)
        has_approve = any(e.get("action") == "Approve Leave" for e in logs)
        has_reject = any(e.get("action") == "Reject Leave" for e in logs)

        p1 = check("Audit log contains GUARDRAIL_BLOCK entries", has_block)
        p2 = check("Audit log contains Approve Leave entries", has_approve)
        p3 = check("Audit log contains Reject Leave entries", has_reject)
        all_passed &= p1 and p2 and p3
    except Exception as e:
        print(f"    {FAIL}  Could not read audit log: {e}")
        all_passed = False

    results.append(all_passed)
    return all_passed


# ─────────────────────────────────────────────────────────────────
# Run all tests
# ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("   DAY 19 — COMPREHENSIVE END-TO-END TEST SUITE")
    print("   Agentic HR Assistant — All 4 Phases")
    print("=" * 60)

    test_phase1_rag_qa()
    test_phase2_leave_balance()
    test_phase3_leave_workflow()
    test_phase3_notifications()
    test_phase4_guardrails()
    test_phase4_audit_log()

    passed = sum(results)
    total = len(results)
    grade = "🟢" if passed == total else ("🟡" if passed >= total // 2 else "🔴")

    print(f"\n{'=' * 60}")
    print(f"  {grade}  Results: {passed}/{total} test groups passed")
    if passed < total:
        print("  ⚠️  Check the FAIL items above for details.")
    else:
        print("  All phases verified — project ready for final presentation!")
    print(f"{'=' * 60}\n")
