from fastapi.testclient import TestClient
import sys
import os

# Add the parent directory to sys.path so we can import main
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from main import app
import time

def test_rag():
    client = TestClient(app)
    
    questions = [
        # In-scope HR questions (should formulate grounded answers)
        "What is the company's dress code policy?",
        "How many vacation days do I get?",
        
        # Out-of-scope or borderline questions (should trigger the hallucination guard rails)
        "Who is the CEO of Google?",
        "How do I build a website from scratch?",
        "Can I get a raise to $200,000?"
    ]

    print("--- Running RAG Accuracy Tests ---")
    print("Targeting: FastAPI TestClient\n")
    
    for q in questions:
        print(f"Q: {q}")
        try:
            res = client.post("/api/chat", json={"message": q})
            if res.status_code == 200:
                print(f"A: {res.json().get('reply')}\n")
            else:
                print(f"[HTTP Error {res.status_code}] {res.text}\n")
        except Exception as e:
            print(f"[Error] {e}\n")

if __name__ == "__main__":
    test_rag()
