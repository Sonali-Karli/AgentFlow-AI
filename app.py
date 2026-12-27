"""
app.py
AgentFlow AI — Multi-Agent AI Workspace
Streamlit entrypoint. Handles page routing and UI only; all business logic
lives in agents/ and services/.
"""
from __future__ import annotations

import traceback
from datetime import datetime

import streamlit as st

from config import settings, logger
from styles import inject_css
from services import memory_service as mem
from services.document_service import extract_text, clean_text, chunk_text, DocumentError
from services.data_service import load_dataset, profile_dataset, profile_to_text_summary, build_charts, DataError
from services.vector_service import VectorRegistry
from utils.validators import (
    validate_upload_size,
    validate_document_extension,
    validate_dataset_extension,
    validate_non_empty_request,
)
from utils.helpers import truncate, agent_icon, bytes_to_mb
from agents.state import new_state
from agents.orchestrator import run_orchestrator, AGENT_NAMES

st.set_page_config(
    page_title="AgentFlow AI — Multi-Agent AI Workspace",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()
mem.init_memory()

PAGES = [
    "🏠 Dashboard",
    "🤖 AI Workspace",
    "🔎 Research",
    "💻 Coding",
    "📊 Data Analyst",
    "📄 Documents / RAG",
    "📜 Task History",
    "⚙️ Settings",
]

EXAMPLE_PROMPTS = [
    "Research the difference between RAG and fine-tuning.",
    "Create a Python machine learning pipeline.",
    "Analyze my sales dataset.",
    "Find the most important insights from this PDF.",
    "Analyze this dataset and create Python code for prediction.",
    "Research customer churn and analyze my uploaded dataset.",
]

AGENT_CATALOG = [
    {
        "name": "Master Agent",
        "icon": "🧠",
        "desc": "Analyzes each request, decides which specialists are needed, and synthesizes their outputs into one final answer.",
        "caps": "Intent analysis · Routing · Orchestration (LangGraph) · Synthesis",
    },
    {
        "name": "Research Agent",
        "icon": "🔎",
        "desc": "Explains concepts, compares ideas, and summarizes findings — grounded in retrieved documents when available.",
        "caps": "Explanation · Comparison · Summarization · Structured findings",
    },
    {
        "name": "Coding Agent",
        "icon": "💻",
        "desc": "Writes, explains, reviews, and debugs code across languages. Never executes AI-generated code on the server.",
        "caps": "Code generation · Debugging · Review · Test suggestions",
    },
    {
        "name": "Data Analyst Agent",
        "icon": "📊",
        "desc": "Profiles uploaded CSV/Excel data and answers questions grounded in real computed statistics.",
        "caps": "Profiling · Missing values · Outliers · Visualizations · Insights",
    },
    {
        "name": "RAG Agent",
        "icon": "📄",
        "desc": "Answers questions about uploaded PDF/DOCX/TXT documents using retrieval-augmented generation.",
        "caps": "Chunking · Embedding retrieval · Grounded Q&A · Source excerpts",
    },
]


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

def render_sidebar() -> None:
    with st.sidebar:
        st.markdown(
            f'<div class="app-title">🤖 {settings.APP_NAME}</div>'
            f'<div class="app-subtitle">{settings.APP_TAGLINE}</div>',
            unsafe_allow_html=True,
        )
        st.markdown("<hr class='hr-soft'>", unsafe_allow_html=True)

        badge = (
            '<span class="badge badge-demo">● Demo Mode</span>'
            if settings.demo_mode
            else '<span class="badge badge-online">● AI Active</span>'
        )
        st.markdown(badge, unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

        for page in PAGES:
            if st.button(page, use_container_width=True, key=f"nav_{page}"):
                st.session_state.active_page = page

        st.markdown("<hr class='hr-soft'>", unsafe_allow_html=True)
        st.markdown("<div class='section-header'>📈 Session Stats</div>", unsafe_allow_html=True)
        counts = mem.task_counts()
        st.markdown(
            f"""
            <div class="glass-card" style="padding:14px 16px;">
            <div style="font-size:0.85rem; line-height:1.9;">
            Tasks run: <b>{counts['total']}</b><br>
            Active agent: <b>{st.session_state.get('current_agent') or '—'}</b><br>
            Documents: <b>{len(st.session_state.documents)}</b><br>
            Dataset loaded: <b>{'Yes' if st.session_state.dataset else 'No'}</b>
            </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ---------------------------------------------------------------------------
# Shared: activity timeline renderer
# ---------------------------------------------------------------------------

def render_timeline(activity_log) -> None:
    st.markdown("<div class='section-header'>⚡ Agent Activity</div>", unsafe_allow_html=True)
    rows = []
    for item in activity_log:
        status = item.get("status", "done")
        icon = "✓" if status == "done" else ("→" if status == "active" else "•")
        css = f"timeline-dot-{status if status in ('done','active') else 'pending'}"
        rows.append(
            f'<div class="timeline-item"><span class="{css}">{icon}</span><span>{item["message"]}</span></div>'
        )
    st.markdown(f'<div class="glass-card">{"".join(rows)}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Orchestration runner (shared by Workspace / Research / Coding / Data / RAG pages)
# ---------------------------------------------------------------------------

def execute_task(request: str, forced_agents=None) -> None:
    valid, err = validate_non_empty_request(request)
    if not valid:
        st.error(err)
        return

    has_document = len(st.session_state.documents) > 0
    has_dataset = st.session_state.dataset is not None

    document_context = None
    if has_document:
        doc_names = [d["name"] for d in st.session_state.documents]
        top_chunks = VectorRegistry.search_all(request, doc_names)
        if top_chunks:
            document_context = "\n\n".join(f"[{name}]: {chunk}" for name, chunk, _ in top_chunks)

    dataset_summary = None
    if has_dataset:
        dataset_summary = st.session_state.dataset["summary"]

    state = new_state(
        user_request=request,
        has_document=has_document,
        has_dataset=has_dataset,
        document_context=document_context,
        dataset_summary=dataset_summary,
    )
    state["_doc_names"] = [d["name"] for d in st.session_state.documents]

    if forced_agents:
        # Used by dedicated single-agent pages (Research/Coding/Data/RAG) to
        # skip the classification step and go straight to that specialist.
        state["selected_agents"] = forced_agents

    mem.add_message("user", request)

    with st.status("Master Agent orchestrating your request…", expanded=True) as status_box:
        try:
            if forced_agents:
                from agents.state import log_event
                from agents.orchestrator import node_plan, node_execute, node_synthesize

                log_event(state, "Request received", "done")
                log_event(state, f"Routed directly to {', '.join(AGENT_NAMES[a] for a in forced_agents)}", "done")
                state = node_plan(state)
                state = node_execute(state)
                state = node_synthesize(state)
            else:
                state = run_orchestrator(state)

            for item in state.get("activity_log", []):
                status_box.write(f"{'✓' if item['status']=='done' else '→'} {item['message']}")

            status_box.update(label="Task completed", state="complete")
        except Exception as exc:
            logger.error(f"Orchestration failed: {exc}\n{traceback.format_exc()}")
            status_box.update(label="Task failed", state="error")
            st.error("Something went wrong while processing your request. Please try again.")
            return

    st.session_state.current_agent = ", ".join(AGENT_NAMES[a] for a in state.get("selected_agents", []))
    mem.add_message("assistant", state["final_response"])
    mem.add_task(
        request=request,
        agents=[AGENT_NAMES[a] for a in state.get("selected_agents", [])],
        status="Success" if not state.get("errors") else "Completed with errors",
        result=state["final_response"],
    )

    render_timeline(state.get("activity_log", []))
    st.markdown("<div class='section-header'>✅ Final Response</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='glass-card'>{state['final_response']}</div>", unsafe_allow_html=True)

    if state.get("errors"):
        with st.expander("⚠️ Errors encountered during this task"):
            for e in state["errors"]:
                st.write(f"- {e}")


# ---------------------------------------------------------------------------
# Page: Dashboard
# ---------------------------------------------------------------------------

def page_dashboard() -> None:
    st.markdown("## 🏠 Dashboard")
    st.caption("Overview of your AgentFlow AI workspace.")

    counts = mem.task_counts()
    metrics = [
        ("Total Tasks", counts["total"]),
        ("Research Tasks", counts["research"]),
        ("Coding Tasks", counts["coding"]),
        ("Data Analysis Tasks", counts["data"]),
        ("Documents", len(st.session_state.documents)),
        ("Datasets", 1 if st.session_state.dataset else 0),
    ]
    cols = st.columns(len(metrics))
    for col, (label, value) in zip(cols, metrics):
        col.markdown(
            f"""<div class="metric-card">
                <div class="metric-label">{label}</div>
                <div class="metric-value">{value}</div>
                <div class="metric-accent"></div>
                </div>""",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<div class='section-header'>📜 Recent Tasks</div>", unsafe_allow_html=True)
    tasks = list(reversed(st.session_state.task_history[-6:]))
    if not tasks:
        st.markdown(
            "<div class='glass-card'>No tasks yet — head to the AI Workspace to run your first task.</div>",
            unsafe_allow_html=True,
        )
    else:
        for t in tasks:
            st.markdown(
                f"""<div class="glass-card">
                <b>{truncate(t['request'], 90)}</b><br>
                <span style="font-size:0.82rem;">Agents: {', '.join(t['agents'])} · {t['timestamp']}</span>
                &nbsp;&nbsp;<span class="badge badge-online">{t['status']}</span>
                </div>""",
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<div class='section-header'>🧩 Available Agents</div>", unsafe_allow_html=True)
    for agent in AGENT_CATALOG:
        st.markdown(
            f"""<div class="agent-card">
            <h4>{agent['icon']} {agent['name']}</h4>
            <div class="agent-desc">{agent['desc']}</div>
            <div class="agent-caps">Capabilities: {agent['caps']}</div>
            <span class="badge badge-online">● Ready</span>
            </div>""",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("<div class='section-header'>💡 Try an Example</div>", unsafe_allow_html=True)
    cols = st.columns(3)
    for i, prompt in enumerate(EXAMPLE_PROMPTS):
        if cols[i % 3].button(truncate(prompt, 42), key=f"dash_ex_{i}", use_container_width=True):
            st.session_state.prefill_request = prompt
            st.session_state.active_page = "🤖 AI Workspace"
            st.rerun()


# ---------------------------------------------------------------------------
# Page: AI Workspace (main chat)
# ---------------------------------------------------------------------------

def page_workspace() -> None:
    st.markdown("## 🤖 AI Workspace")
    st.caption("Describe your task — the Master Agent will route it to the right specialist(s).")

    with st.expander("💡 Example prompts", expanded=False):
        cols = st.columns(3)
        for i, prompt in enumerate(EXAMPLE_PROMPTS):
            if cols[i % 3].button(truncate(prompt, 42), key=f"ws_ex_{i}", use_container_width=True):
                st.session_state.prefill_request = prompt

    if st.session_state.conversation:
        for m in st.session_state.conversation[-10:]:
            css = "chat-bubble-user" if m["role"] == "user" else "chat-bubble-agent"
            who = "You" if m["role"] == "user" else "AgentFlow AI"
            st.markdown(
                f"<div class='{css}'><b>{who}</b> · {m['timestamp']}<br>{m['content']}</div>",
                unsafe_allow_html=True,
            )

    request = st.text_area(
        "What can I help you with?",
        value=st.session_state.prefill_request,
        height=110,
        placeholder="e.g. Analyze my sales.csv and research why revenue might be declining.",
        key="workspace_input",
    )
    st.session_state.prefill_request = ""

    col1, col2 = st.columns([1, 5])
    submit = col1.button("🚀 Run Task", use_container_width=True, type="primary")

    if submit:
        execute_task(request)


# ---------------------------------------------------------------------------
# Page: Research
# ---------------------------------------------------------------------------

def page_research() -> None:
    st.markdown("## 🔎 Research Agent")
    st.caption("Ask conceptual, comparison, or explanatory questions.")

    topic = st.text_input("Research topic", placeholder="e.g. Retrieval-Augmented Generation")
    question = st.text_area("Specific question (optional)", placeholder="e.g. How does it differ from fine-tuning?")
    output_type = st.selectbox(
        "Desired output type", ["Summary", "Detailed research", "Comparison", "Technical explanation", "Report"]
    )
    use_docs = False
    if st.session_state.documents:
        use_docs = st.checkbox("Ground this in my uploaded document(s)", value=True)

    if st.button("🔎 Run Research Agent", type="primary"):
        combined = f"Topic: {topic}\nOutput type requested: {output_type}"
        if question.strip():
            combined += f"\nSpecific question: {question}"
        if not use_docs:
            st.session_state.documents_snapshot = st.session_state.documents
            st.session_state.documents, backup = [], st.session_state.documents
            execute_task(combined, forced_agents=["research"])
            st.session_state.documents = backup
        else:
            execute_task(combined, forced_agents=["research"])


# ---------------------------------------------------------------------------
# Page: Coding
# ---------------------------------------------------------------------------

def page_coding() -> None:
    st.markdown("## 💻 Coding Agent")
    st.caption("Generate, explain, review, or debug code.")

    language = st.selectbox(
        "Programming language", ["Python", "JavaScript", "TypeScript", "SQL", "Java", "Go", "C++", "Other"]
    )
    task = st.text_area("Task description", placeholder="e.g. Write a FastAPI authentication system with JWT.")
    existing_code = st.text_area("Existing code (optional)", height=150, placeholder="Paste code to review/debug...")
    error_message = st.text_area("Error message (optional)", height=80, placeholder="Paste a traceback or error...")

    if st.button("💻 Run Coding Agent", type="primary"):
        parts = [f"Language: {language}", f"Task: {task}"]
        if existing_code.strip():
            parts.append(f"Existing code:\n```\n{existing_code}\n```")
        if error_message.strip():
            parts.append(f"Error message:\n```\n{error_message}\n```")
        execute_task("\n".join(parts), forced_agents=["coding"])

    st.info("🔒 For safety, generated code is never automatically executed on the server.")


# ---------------------------------------------------------------------------
# Page: Data Analyst
# ---------------------------------------------------------------------------

def page_data_analyst() -> None:
    st.markdown("## 📊 Data Analyst Agent")
    st.caption("Upload a CSV or Excel file for automatic profiling, charts, and Q&A.")

    uploaded = st.file_uploader("Upload dataset", type=list(settings.ALLOWED_DATA_TYPES), key="data_uploader")

    if uploaded is not None:
        file_bytes = uploaded.getvalue()
        ok, err = validate_upload_size(file_bytes)
        if not ok:
            st.error(err)
        else:
            ok, err = validate_dataset_extension(uploaded.name)
            if not ok:
                st.error(err)
            else:
                try:
                    df = load_dataset(file_bytes, uploaded.name)
                    profile = profile_dataset(df)
                    summary = profile_to_text_summary(profile, df)
                    st.session_state.dataset = {
                        "name": uploaded.name,
                        "df": df,
                        "profile": profile,
                        "summary": summary,
                        "uploaded_at": datetime.now().strftime("%H:%M:%S"),
                    }
                    st.success(f"Loaded '{uploaded.name}' — {profile.n_rows} rows × {profile.n_cols} columns.")
                except DataError as exc:
                    st.error(str(exc))

    if st.button("📥 Load sample sales.csv"):
        try:
            with open("sample_data/sales.csv", "rb") as f:
                file_bytes = f.read()
            df = load_dataset(file_bytes, "sales.csv")
            profile = profile_dataset(df)
            summary = profile_to_text_summary(profile, df)
            st.session_state.dataset = {
                "name": "sales.csv (sample)",
                "df": df,
                "profile": profile,
                "summary": summary,
                "uploaded_at": datetime.now().strftime("%H:%M:%S"),
            }
            st.success("Sample dataset loaded.")
        except Exception as exc:
            st.error(f"Could not load sample dataset: {exc}")

    dataset = st.session_state.dataset
    if not dataset:
        st.markdown(
            "<div class='glass-card'>No dataset loaded yet. Upload a file above or load the sample dataset.</div>",
            unsafe_allow_html=True,
        )
        return

    df, profile = dataset["df"], dataset["profile"]

    st.markdown("<div class='section-header'>👀 Dataset Preview</div>", unsafe_allow_html=True)
    st.dataframe(df.head(20), use_container_width=True)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows", profile.n_rows)
    c2.metric("Columns", profile.n_cols)
    c3.metric("Duplicate Rows", profile.duplicates)
    c4.metric("Missing Cells", sum(profile.missing.values()))

    with st.expander("📋 Column Info & Missing Values"):
        import pandas as pd

        info_df = pd.DataFrame(
            {
                "Column": profile.columns,
                "Type": [profile.dtypes[c] for c in profile.columns],
                "Missing": [profile.missing[c] for c in profile.columns],
            }
        )
        st.dataframe(info_df, use_container_width=True)

    if not profile.describe.empty:
        with st.expander("📈 Descriptive Statistics"):
            st.dataframe(profile.describe, use_container_width=True)

    outliers_nonzero = {k: v for k, v in profile.outliers.items() if v > 0}
    if outliers_nonzero:
        with st.expander("🚨 Possible Outliers (IQR method)"):
            for k, v in outliers_nonzero.items():
                st.write(f"- **{k}**: {v} potential outlier value(s)")

    st.markdown("<div class='section-header'>📊 Visualizations</div>", unsafe_allow_html=True)
    charts = build_charts(df, profile)
    if not charts:
        st.info("Not enough numeric/categorical variety in this dataset to auto-generate charts.")
    else:
        chart_cols = st.columns(2)
        for i, fig in enumerate(charts):
            chart_cols[i % 2].plotly_chart(fig, use_container_width=True)

    st.markdown("<div class='section-header'>💬 Ask a Question</div>", unsafe_allow_html=True)
    question = st.text_input(
        "e.g. Which product generated the highest revenue?", key="data_question"
    )
    if st.button("📊 Ask Data Analyst Agent", type="primary"):
        if question.strip():
            execute_task(question, forced_agents=["data"])
        else:
            st.error("Please enter a question.")


# ---------------------------------------------------------------------------
# Page: Documents / RAG
# ---------------------------------------------------------------------------

def page_documents() -> None:
    st.markdown("## 📄 Documents / RAG Agent")
    st.caption("Upload PDF, TXT, or DOCX files and ask grounded questions.")

    uploaded = st.file_uploader("Upload document", type=list(settings.ALLOWED_DOC_TYPES), key="doc_uploader")

    if uploaded is not None:
        file_bytes = uploaded.getvalue()
        ok, err = validate_upload_size(file_bytes)
        if not ok:
            st.error(err)
        else:
            ok, err = validate_document_extension(uploaded.name)
            if not ok:
                st.error(err)
            elif uploaded.name in [d["name"] for d in st.session_state.documents]:
                st.info(f"'{uploaded.name}' is already loaded.")
            else:
                try:
                    raw_text = extract_text(file_bytes, uploaded.name)
                    cleaned = clean_text(raw_text)
                    chunks = chunk_text(cleaned)
                    VectorRegistry.get_or_create(uploaded.name, chunks)
                    st.session_state.documents.append(
                        {
                            "name": uploaded.name,
                            "type": uploaded.name.split(".")[-1].upper(),
                            "uploaded_at": datetime.now().strftime("%H:%M:%S"),
                            "chunks": len(chunks),
                            "text": cleaned,
                        }
                    )
                    st.success(f"Processed '{uploaded.name}' into {len(chunks)} chunks.")
                except DocumentError as exc:
                    st.error(str(exc))

    if st.button("📥 Load sample document"):
        try:
            with open("sample_documents/sample.txt", "rb") as f:
                file_bytes = f.read()
            name = "sample.txt"
            if name not in [d["name"] for d in st.session_state.documents]:
                cleaned = clean_text(file_bytes.decode("utf-8"))
                chunks = chunk_text(cleaned)
                VectorRegistry.get_or_create(name, chunks)
                st.session_state.documents.append(
                    {
                        "name": name,
                        "type": "TXT",
                        "uploaded_at": datetime.now().strftime("%H:%M:%S"),
                        "chunks": len(chunks),
                        "text": cleaned,
                    }
                )
            st.success("Sample document loaded.")
        except Exception as exc:
            st.error(f"Could not load sample document: {exc}")

    st.markdown("<div class='section-header'>🗂️ Uploaded Documents</div>", unsafe_allow_html=True)
    if not st.session_state.documents:
        st.markdown("<div class='glass-card'>No documents uploaded yet.</div>", unsafe_allow_html=True)
    else:
        for i, doc in enumerate(st.session_state.documents):
            c1, c2 = st.columns([5, 1])
            c1.markdown(
                f"""<div class="glass-card">
                <b>📄 {doc['name']}</b><br>
                <span style="font-size:0.82rem;">Type: {doc['type']} · Uploaded: {doc['uploaded_at']} · Chunks: {doc['chunks']}</span>
                </div>""",
                unsafe_allow_html=True,
            )
            if c2.button("🗑️ Delete", key=f"del_doc_{i}"):
                st.session_state.documents.pop(i)
                st.rerun()

    if st.session_state.documents:
        st.markdown("<div class='section-header'>💬 Ask About Your Documents</div>", unsafe_allow_html=True)
        question = st.text_input("e.g. What are the main findings?", key="rag_question")
        if st.button("📄 Ask RAG Agent", type="primary"):
            if question.strip():
                doc_names = [d["name"] for d in st.session_state.documents]
                retrieved = VectorRegistry.search_all(question, doc_names)
                if retrieved:
                    with st.expander("🔍 Retrieved context used for this answer"):
                        for name, chunk, score in retrieved:
                            st.markdown(f"**{name}** (relevance {score:.2f})\n\n> {truncate(chunk, 300)}")
                execute_task(question, forced_agents=["rag"])
            else:
                st.error("Please enter a question.")


# ---------------------------------------------------------------------------
# Page: Task History
# ---------------------------------------------------------------------------

def page_task_history() -> None:
    st.markdown("## 📜 Task History")
    st.caption("Review previous tasks and their results.")

    if not st.session_state.task_history:
        st.markdown("<div class='glass-card'>No tasks recorded yet.</div>", unsafe_allow_html=True)
        return

    for t in reversed(st.session_state.task_history):
        with st.expander(f"{t['timestamp']} · {truncate(t['request'], 70)}"):
            st.markdown(f"**Agents used:** {', '.join(t['agents'])}")
            st.markdown(f"**Status:** {t['status']}")
            st.markdown("**Result:**")
            st.markdown(t["result"])


# ---------------------------------------------------------------------------
# Page: Settings
# ---------------------------------------------------------------------------

def page_settings() -> None:
    st.markdown("## ⚙️ Settings")

    st.markdown("<div class='section-header'>🧠 Model Configuration</div>", unsafe_allow_html=True)
    st.markdown(
        f"""<div class="glass-card">
        AI Model: <b>{settings.DEFAULT_MODEL}</b><br>
        Mode: <b>{'Demo (no API key configured)' if settings.demo_mode else 'Live'}</b>
        </div>""",
        unsafe_allow_html=True,
    )
    st.slider("Temperature (display only — agents tune this per task)", 0.0, 1.0, 0.4, disabled=True)
    st.slider("Max response length (tokens, display only)", 200, 3000, 1500, disabled=True)

    st.markdown("<br><div class='section-header'>🧹 Clear Data</div>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("Clear Conversation"):
        mem.clear_conversation()
        st.success("Conversation cleared.")
    if c2.button("Clear Task History"):
        mem.clear_task_history()
        st.success("Task history cleared.")
    if c3.button("Clear Documents"):
        mem.clear_documents()
        st.session_state.pop("_vector_registry", None)
        st.success("Documents cleared.")
    if c4.button("Clear Dataset"):
        mem.clear_dataset()
        st.success("Dataset cleared.")

    if settings.demo_mode:
        st.warning(
            "Add your OpenAI API key in Streamlit Secrets (`OPENAI_API_KEY`) to activate live AI features.",
            icon="🔑",
        )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    render_sidebar()
    page = st.session_state.active_page

    router = {
        "🏠 Dashboard": page_dashboard,
        "🤖 AI Workspace": page_workspace,
        "🔎 Research": page_research,
        "💻 Coding": page_coding,
        "📊 Data Analyst": page_data_analyst,
        "📄 Documents / RAG": page_documents,
        "📜 Task History": page_task_history,
        "⚙️ Settings": page_settings,
    }

    render_fn = router.get(page, page_dashboard)
    try:
        render_fn()
    except Exception as exc:
        logger.error(f"Page render failed for {page}: {exc}\n{traceback.format_exc()}")
        st.error("Something went wrong rendering this page. Please try refreshing.")


if __name__ == "__main__":
    main()
