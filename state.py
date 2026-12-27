"""
agents/state.py
Shared state object passed through the LangGraph orchestration graph.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class AgentState(TypedDict, total=False):
    # input
    user_request: str
    has_document: bool
    has_dataset: bool
    document_context: Optional[str]
    dataset_summary: Optional[str]

    # routing / planning
    selected_agents: List[str]
    subtasks: Dict[str, str]
    routing_reason: str

    # execution
    agent_results: Dict[str, Dict[str, Any]]
    activity_log: List[Dict[str, str]]

    # output
    final_response: str
    errors: List[str]


def new_state(
    user_request: str,
    has_document: bool = False,
    has_dataset: bool = False,
    document_context: Optional[str] = None,
    dataset_summary: Optional[str] = None,
) -> AgentState:
    return AgentState(
        user_request=user_request,
        has_document=has_document,
        has_dataset=has_dataset,
        document_context=document_context,
        dataset_summary=dataset_summary,
        selected_agents=[],
        subtasks={},
        routing_reason="",
        agent_results={},
        activity_log=[],
        final_response="",
        errors=[],
    )


def log_event(state: AgentState, message: str, status: str = "done") -> None:
    """status: pending | active | done"""
    state.setdefault("activity_log", []).append({"message": message, "status": status})
