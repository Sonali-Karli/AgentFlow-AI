"""
services/memory_service.py
Conversation + task memory, backed entirely by st.session_state
(no external database — matches the Streamlit-Cloud-only constraint).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import streamlit as st


def init_memory() -> None:
    defaults = {
        "conversation": [],       # [{role, content, timestamp}]
        "task_history": [],       # [{id, request, agents, status, timestamp, result}]
        "documents": [],          # [{name, type, uploaded_at, chunks, text}]
        "dataset": None,          # {name, df, uploaded_at}
        "current_agent": None,
        "current_task": None,
        "active_page": "🏠 Dashboard",
        "prefill_request": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def add_message(role: str, content: str) -> None:
    st.session_state.conversation.append(
        {"role": role, "content": content, "timestamp": datetime.now().strftime("%H:%M:%S")}
    )


def get_recent_history(n: int = 6) -> List[Dict[str, str]]:
    """Return last n turns formatted for LLM chat history."""
    convo = st.session_state.get("conversation", [])[-n:]
    return [{"role": m["role"], "content": m["content"]} for m in convo if m["role"] in ("user", "assistant")]


def add_task(request: str, agents: List[str], status: str, result: str) -> str:
    task_id = str(uuid.uuid4())[:8]
    st.session_state.task_history.append(
        {
            "id": task_id,
            "request": request,
            "agents": agents,
            "status": status,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "result": result,
        }
    )
    return task_id


def task_counts() -> Dict[str, int]:
    counts = {"total": 0, "research": 0, "coding": 0, "data": 0}
    for task in st.session_state.get("task_history", []):
        counts["total"] += 1
        for agent in task["agents"]:
            if "Research" in agent:
                counts["research"] += 1
            elif "Coding" in agent:
                counts["coding"] += 1
            elif "Data" in agent:
                counts["data"] += 1
    return counts


def clear_conversation() -> None:
    st.session_state.conversation = []


def clear_task_history() -> None:
    st.session_state.task_history = []


def clear_documents() -> None:
    st.session_state.documents = []


def clear_dataset() -> None:
    st.session_state.dataset = None
