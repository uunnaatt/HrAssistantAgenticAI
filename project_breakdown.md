# Project Anatomy & File Breakdown

Certainly! Here is a simple, file-by-file breakdown of exactly what each piece of your project does, followed by how they all connect with each other.

### 1. The Core Application (The Brain)
* **`main.py`**: This is the most important file in the project. It acts as the "Brain" and the "Traffic Cop".
  * It creates the API server using FastAPI.
  * It connects to Mistral AI to power the agent.
  * It hosts all the tools (like `submit_leave` or `get_leave_balance`) that the AI is allowed to use.
  * It contains the "Guardrails" (checking for forbidden words like "salary" or "fire").
* **`requirements.txt`**: This is a simple list of ingredients. It tells Python exactly which external libraries (like fastapi, langchain-mistralai, chromadb) your project needs to function.
* **`.env`**: A secure, hidden file that stores your private keys (like your `MISTRAL_API_KEY`). You never share this file publicly.

### 2. The Frontend (`static/` folder)
This folder holds the "Face" of your application. It contains the files that run in a user's web browser.
* **`index.html` & `style.css`**: These create the dark-mode chat interface where employees type their messages and see their leave balances.
* **`script.js`**: The frontend logic that grabs the text the user types into `index.html` and sends it to `main.py` over the internet/local network using an API call.
* **`admin.html` & `admin.js`**: A separate dashboard just for HR Managers. It pulls pending leave requests from the backend so the manager can click "Approve" or "Reject".

### 3. The Data Storage (`data/` folder)
Instead of a massive external database like MySQL or PostgreSQL, we use simple JSON text files to act as our databases. This keeps the project lightweight.
* **`hrms.json`**: Acts as your company's Employee Directory. It holds employee IDs, names, departments, and their current live leave balances.
* **`requests_db.json`**: An inbox for HR workflows. When an employee asks for time off, `main.py` saves the "Pending" ticket here for the Admin to look at later.
* **`audit_log.json`**: The security camera. Every time a sensitive action happens (someone tries to break the rules, or a leave request is approved), it is permanently written here for compliance.
* **`hr_policies/` folder**: A folder full of basic text documents (like `leave_policy.md`). These are the rulebooks the AI will memorize.

### 4. The Knowledge Engine (`scripts/` and `chroma_db/`)
* **`scripts/ingest.py`**: A helper script you run manually once. It goes into your `hr_policies/` folder, reads all the Markdown rulebooks, chops them up into chunks, and converts them into numbers (Embeddings).
* **`chroma_db/` folder**: The output folder where `ingest.py` places those numbers. This is your "Vector Database". It allows `main.py` to quickly search the rulebooks based on the "meaning" of a question.

---

### 🔗 How They All Connect (The Workflow)
To understand how they connect, let's track a single message from an employee, step-by-step:

1. **The Trigger**: A user (EMP002) types "I want to take tomorrow off because I am sick" into `index.html` and hits "Send".
2. **The Delivery**: `script.js` packages that message and sends it via an HTTP POST request to the backend API (`/api/chat`) living in `main.py`.
3. **The Security Check**: `main.py` intercepts the message. It checks the text against its Guardrails list. If the user said "double my salary", the code denies it immediately and writes it down in `audit_log.json`. Since EMP002 just asked for a sick day, the system proceeds.
4. **Information Gathering**:
   * `main.py` quickly searches `chroma_db/` for the company's rules on sick leave so the AI knows the rules.
   * `main.py` also checks `hrms.json` to confirm exactly who EMP002 is.
5. **The AI Brain Takes Over**: `main.py` packages the user's message, the policy rules, and the employee's ID, and sends it to Mistral AI.
6. **Tool Execution**: Because this is an Agentic AI, Mistral realizes it needs to actually submit a form. It tells `main.py` to trigger the Python function `@tool submit_leave()`.
7. **The Write-Down**: The `submit_leave` python logic runs. It realizes EMP002 has enough sick days, so it writes a brand new ticket into `requests_db.json` and adds an entry to `audit_log.json`.
8. **The Response**: Mistral sends text back to `main.py` basically saying, "Okay, I've successfully drafted your request." Then `main.py` sends that exact text back to `script.js`, which finally pops the message container onto the screen in `index.html` for the user to read!
