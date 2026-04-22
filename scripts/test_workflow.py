import os
import sys

# Add the parent directory to sys.path so we can import main
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi.testclient import TestClient
from main import app, get_user, ACTIVE_WORKFLOWS

def test_conversational_workflow():
    client = TestClient(app)
    user_id = "EMP002"  # Ensure this user exists in your data/hrms.json
    
    print("--- Running Conversational Workflow Test ---\n")
    
    # Check current balance
    user = get_user(user_id)
    if not user:
        print(f"User {user_id} not found. Test aborted.")
        return
        
    print(f"Initial Sick Leave Balance: {user['leave_balance'].get('sick')}")
    
    # Chat 1: Start booking leave without dates
    req1 = {"message": "I want to apply for sick leave", "user_id": user_id}
    print(f"\nUser: {req1['message']}")
    res1 = client.post("/api/chat", json=req1)
    if res1.status_code == 200:
        print(f"Agent: {res1.json().get('reply')}")
    else:
        print(f"[HTTP Error] {res1.text}")
        
    # Check active workflow
    print(f"Internal State -> ACTIVE_WORKFLOWS: {ACTIVE_WORKFLOWS}")
    
    # Chat 2: Provide dates
    req2 = {"message": "From 2026-04-10 to 2026-04-12", "user_id": user_id}
    print(f"\nUser: {req2['message']}")
    res2 = client.post("/api/chat", json=req2)
    if res2.status_code == 200:
        print(f"Agent: {res2.json().get('reply')}")
    else:
        print(f"[HTTP Error] {res2.text}")
        
    # Check active workflow again
    print(f"Internal State -> ACTIVE_WORKFLOWS: {ACTIVE_WORKFLOWS}")
    
    # Check updated balance
    user = get_user(user_id)
    print(f"\nFinal Sick Leave Balance: {user['leave_balance'].get('sick')}")

if __name__ == "__main__":
    test_conversational_workflow()
