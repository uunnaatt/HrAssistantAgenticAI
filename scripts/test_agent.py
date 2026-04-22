import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fastapi.testclient import TestClient
from main import app

def test_agent_planning():
    client = TestClient(app)
    user_id = "EMP001"
    
    print("--- Running Agentic Planning Test ---")
    print("Goal: The agent should decompose the onboarding process into sub-tasks and execute them iteratively.\n")
    
    req = {"message": "I need to onboard a new employee.", "user_id": user_id}
    print(f"User: {req['message']}")
    
    # Make the request to the chat API
    res = client.post("/api/chat", json=req)
    
    if res.status_code == 200:
        print(f"\nAgent Final Reply:\n{res.json().get('reply')}")
    else:
        print(f"[HTTP Error] {res.text}")

if __name__ == "__main__":
    test_agent_planning()
