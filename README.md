# 🤖 AgentFlow AI — Multi-Agent AI Workspace

A production-quality, single-app **multi-agent Agentic AI system** built entirely in
Python + Streamlit, orchestrated with **LangGraph**. A Master Agent analyzes each
request and routes it — dynamically, based on content, not hardcoded rules — to one
or more specialist agents, then synthesizes their outputs into one final answer.

Deployable as-is on **Streamlit Community Cloud** — no separate backend, no Docker,
no external database.

---

## ✨ Features

- **Master / Orchestrator Agent** — a real [LangGraph](https://github.com/langchain-ai/langgraph)
  state graph (`receive → classify → plan → execute → synthesize`) that decides which
  specialists a request needs and merges their outputs into a structured final response.
- **Research Agent** — explains concepts, compares ideas, summarizes findings; grounds
  itself in retrieved document excerpts when available.
- **Coding Agent** — generates, explains, reviews, and debugs code. **Never executes**
  AI-generated code on the server.
- **Data Analyst Agent** — profiles uploaded CSV/Excel data (missing values, duplicates,
  outliers via IQR, descriptive statistics, correlations) and answers questions grounded
  in those real computed numbers — not hallucinated ones.
- **Document / RAG Agent** — a full retrieval pipeline (extract → clean → chunk → embed
  → retrieve → generate) over uploaded PDF / DOCX / TXT files, with source excerpts shown.
- **Multi-agent routing** — a single request like *"Analyze my sales.csv and research why
  revenue dropped"* is routed to **both** the Data Analyst Agent and Research Agent, and
  the Master Agent combines their findings into one coherent report.
- **Session memory** — conversation history and task history, kept in `st.session_state`.
- **Demo Mode** — the entire app (routing, parsing, chunking, profiling, charts) works
  without an API key; only the language-model generation step is stubbed with a clear
  "Demo Mode" notice until you add a key.
- **Dark, glassmorphism UI** — custom CSS, metric cards, agent activity timeline, and a
  clean sidebar — built to look like a real product, not a default Streamlit template.

---

## 🧠 Architecture

```mermaid
flowchart TD
    U[User Request] --> R[receive]
    R --> C[classify<br/>keyword + LLM routing]
    C --> P[plan<br/>create subtasks]
    P --> E[execute<br/>run selected specialist agents]
    E --> RA[Research Agent]
    E --> CA[Coding Agent]
    E --> DA[Data Analyst Agent]
    E --> GA[RAG Agent]
    RA --> S[synthesize]
    CA --> S
    DA --> S
    GA --> S
    S --> F[Final Structured Response]
```

### Agent workflow

1. **Receive** — the user's request enters the graph as an `AgentState`.
2. **Classify** — keyword heuristics (and, when an API key is set, an LLM
   classification pass) decide which of `research / coding / data / rag` agents
   are relevant. Multiple agents can be selected for one request.
3. **Plan** — a subtask is created per selected agent.
4. **Execute** — each selected specialist agent runs against the real uploaded
   document/dataset context where relevant, with per-step activity logging.
5. **Synthesize** — for single-agent tasks the specialist's structured output is
   returned directly; for multi-agent tasks the Master Agent combines all outputs
   into one `Task Understanding / Agents Used / Findings / Analysis /
   Recommendation / Next Steps` report.

### Retrieval (RAG) design note

The app uses a lightweight in-memory, NumPy-based cosine-similarity store instead of
FAISS, to avoid FAISS's native-wheel install issues on Streamlit Community Cloud. When
no API key is configured, it automatically falls back to keyword-overlap ranking so the
Documents page still works end-to-end in Demo Mode.

---

## 🛠️ Tech Stack

Python 3.11+ · Streamlit · OpenAI API · LangGraph · LangChain-core · Pandas · NumPy ·
Matplotlib · Plotly · scikit-learn · pypdf · python-docx · python-dotenv · Pydantic ·
OpenPyXL

---

## 📁 Project Structure

```
AgentFlow-AI/
├── app.py                     # Streamlit UI + page routing only
├── config.py                  # Settings, secrets loading, demo-mode flag
├── styles.py                  # Custom CSS (dark / glassmorphism theme)
├── requirements.txt
├── .env.example
├── .gitignore
├── .streamlit/config.toml     # Streamlit dark theme config
├── agents/
│   ├── state.py                # Shared AgentState (TypedDict) + activity log
│   ├── orchestrator.py         # LangGraph Master Agent graph
│   ├── research_agent.py
│   ├── coding_agent.py
│   ├── data_agent.py
│   └── rag_agent.py
├── services/
│   ├── llm_service.py          # OpenAI wrapper + demo-mode fallback
│   ├── memory_service.py       # st.session_state conversation/task memory
│   ├── document_service.py     # PDF/TXT/DOCX extraction, cleaning, chunking
│   ├── data_service.py         # CSV/Excel loading, profiling, Plotly charts
│   └── vector_service.py       # In-memory embedding store + retrieval
├── utils/
│   ├── helpers.py
│   └── validators.py
├── sample_data/sales.csv
└── sample_documents/sample.txt
```

---

## 🚀 Installation & Local Setup

```bash
git clone <your-repo-url>
cd AgentFlow-AI

python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# then edit .env and add your OPENAI_API_KEY

streamlit run app.py
```

The app will open at `http://localhost:8501`. Without an `OPENAI_API_KEY`, it still
runs fully in **Demo Mode**.

---

## 🔑 OpenAI API Setup

1. Create a key at https://platform.openai.com/api-keys
2. Local dev: put it in `.env` as `OPENAI_API_KEY=sk-...`
3. Streamlit Cloud: add it under **App settings → Secrets** (see below)

---

## ☁️ Deploying on Streamlit Community Cloud

1. Push this project to a GitHub repository.
2. Go to https://share.streamlit.io and click **New app**.
3. Select your repository and branch, and set **Main file path** to `app.py`.
4. Open **Advanced settings → Secrets** and add:
   ```toml
   OPENAI_API_KEY = "sk-your-key-here"
   ```
5. Click **Deploy**. Streamlit Cloud installs `requirements.txt` automatically.

No Docker, no separate backend, no external database required.

---

## 🧪 Example / Demo Prompts

Try these in the **AI Workspace**:

1. `Explain how RAG works.`
2. `Write a Python FastAPI authentication system.`
3. `Create a Python machine learning pipeline.`
4. `Analyze my sales.csv.` *(load the sample dataset on the Data Analyst page first)*
5. `Which product generated the highest revenue?`
6. `Find the most important insights from this PDF.` *(load the sample document first)*
7. `Research the difference between RAG and fine-tuning.`
8. `Analyze this dataset and create Python code for prediction.`
9. `Research customer churn and analyze my uploaded dataset.`
10. `Show me the correlation between variables in my dataset.`

---

## 🔒 Security Notes

- API keys are read only from `st.secrets` / environment variables — never hardcoded,
  never displayed in the UI.
- AI-generated code is **never executed** on the server.
- Uploaded file extensions and sizes are validated before processing.
- `.env` and `.streamlit/secrets.toml` are excluded via `.gitignore`.
- Errors are caught and shown as friendly messages; stack traces are logged
  server-side only, never shown to the user.

---

## 🗺️ Future Improvements

- Persistent storage (e.g. Supabase/Postgres) for task history across sessions
- Optional live web search tool for the Research Agent
- Streaming token-by-token responses
- Multi-document cross-referencing in the RAG Agent
- User authentication for multi-user deployments

---

## 👤 Author

Built as a portfolio project demonstrating Agentic AI, multi-agent orchestration with
LangGraph, RAG, and applied data analysis — fully deployable on Streamlit Community Cloud.
