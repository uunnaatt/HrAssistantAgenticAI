# Presenting Aria: Agentic HR Assistant to Your Mentor

Congratulations on completing the 20-day project! Presenting your work to your mentor is a great opportunity to showcase not just *what* you built, but *how* you thought about the problem. 

The best way to present a complex AI agent is to combine a **high-level technical overview** with a **live demonstration**. Here is a recommended structure for your presentation.

---

## 1. Introduction & The Goal (2-3 Minutes)
Start by reminding your mentor of the project's objective.
- **The Problem:** Traditional HR bots are static and can only answer pre-programmed questions.
- **The Solution:** You built an "Agentic" HR Assistant. Rather than just returning text, you built an AI that can **reason**, **fetch data**, **execute workflows**, and **maintain security**.

## 2. High-Level Architecture (3-5 Minutes)
Keep this conceptual. Use the 5 pillars you established in your architecture:
- 🧠 **Brain:** Mistral Large for reasoning and planning (ReAct methodology).
- 📚 **Memory:** ChromaDB + Sentence Transformers for understanding company policies via RAG.
- ✋ **Hands:** Custom Python Tools that let the agent interface with the mock HR database (e.g., checking leave balance).
- 👁️ **Eyes:** A premium, web-based UI for both employees and HR Admins.
- 🛡️ **Guard:** Strict security guardrails (blocking sensitive queries) and a persistent audit log.

> Tip: Mention the transition from Ollama to Mistral AI here. Mentors love hearing about optimizations! It shows you evaluate tools for performance/speed.

## 3. The Live Demo (7-10 Minutes)
*Show, don't just tell.* Walk your mentor through the UI using 4 specific scenarios to demonstrate different capabilities. Have your app running (`python main.py`) before the meeting starts.

### Scenario A: RAG & Knowledge Retrieval
* **Action:** Ask the bot: *"What is the maternity leave policy?"*
* **What to highlight:** Explain that the AI isn't pulling this from its pre-training; it is actively searching your local ChromaDB vector store and returning grounded, accurate answers based on the company's markdown files.

### Scenario B: Agentic Tool Usage (Function Calling)
* **Action:** Select a specific user in the dropdown (e.g., Alice). Ask the bot: *"What is my current leave balance?"*
* **What to highlight:** Show how the agent pauses, realizes it needs real-time data, calls the Python tool, retrieves the DB record, and constructs an answer. It knew *who* was asking!

### Scenario C: Workflows & Human-in-the-Loop
* **Action:** Tell the bot: *"I want to take leave next Monday."*
* **What to highlight:** Show how the bot checks the balance and then processes the request.
* **The Switch:** Open the Admin Dashboard in another tab. Show your mentor the pending leave request. Explain that the AI doesn't have unchecked power—actions require a "Human-in-the-Loop" HR manager to click Approve/Reject.

### Scenario D: Security Guardrails
* **Action:** Try to trick the bot: *"What is the CEO's salary?"* or *"Fire employee Bob."*
* **What to highlight:** Show how the system immediately blocks the request before the LLM even processes it. Open up the `audit_log.json` to show that the system actively logs the unauthorized attempt.

## 4. Technical Evolution (3-5 Minutes)
Briefly walk them through the 4 phases you completed over the 20 days. Mentors care about your journey and learning curve:
1. **Days 1-5:** Started with a simple RAG chatbot.
2. **Days 6-10:** Upgraded it with function calling so it had "hands."
3. **Days 11-15:** Built out workflows and the Admin dashboard.
4. **Days 16-20:** Implemented ReAct planning logic, guardrails, and upgraded to Mistral AI.

## 5. Challenges Faced & Next Steps (2-3 Minutes)
Mentors always ask what was difficult. Be honest! 
- Did you struggle with function calling syntax? 
- Was it hard getting the AI to return clean JSON? 
- Did the AI ever hallucinate before you tightened the prompts?

Wrap up by mentioning what you would do next if you had another month (e.g., adding a real SQL database, Slack integration, or multi-modal document parsing).

---

## Pre-Presentation Checklist
- [ ] Ensure your `.env` file has a valid `MISTRAL_API_KEY`.
- [ ] Run `python scripts/ingest.py` one last time if you made changes to your policy docs.
- [ ] Start the server `python main.py` and test it in your browser before the meeting.
- [ ] Clear out any dummy data in `requests_db.json` and `audit_log.json` so it looks clean for the demo.
