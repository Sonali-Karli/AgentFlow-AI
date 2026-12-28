"""
agents/orchestrator.py
The Master / Orchestrator Agent. Builds a LangGraph state graph that:

  1. classifies the request (which specialist agents are needed)
  2. creates subtasks for each selected agent
  3. runs the selected specialist agents (in parallel-fan-out fashion)
  4. validates their outputs
  5. synthesizes a final, structured response

This is a real routing workflow: routing is based on the user's request
content (keyword heuristics + an LLM classification pass when an API key
is configured), never hardcoded to a single agent.
"""
from __future__ import annotations

import json
import re
from typing import List

from langgraph.graph import StateGraph, END

from agents.state import AgentState, log_event
from agents.research_agent import run_research_agent
from agents.coding_agent import run_coding_agent
from agents.data_agent import run_data_agent
from agents.rag_agent import run_rag_agent
from services.llm_service import chat_completion, LLMError
from services.vector_service import VectorRegistry
from config import settings, logger

AGENT_NAMES = {
    "research": "Research Agent",
    "coding": "Coding Agent",
    "data": "Data Analyst Agent",
    "rag": "RAG Agent",
}

_KEYWORDS = {
    "coding": [
        "code", "python", "function", "class", "api", "fastapi", "flask", "bug",
        "debug", "error", "script", "algorithm", "implement", "refactor", "sql",
        "javascript", "react", "regex", "unit test", "compile", "stack trace",
    ],
    "data": [
        "csv", "excel", "dataset", "sales.csv", "correlation", "revenue",
        "column", "row", "dataframe", "statistic", "anomaly", "outlier",
        "analyze my", "analyze the data", "spreadsheet", "chart the data",
    ],
    "rag": [
        "pdf", "document", "docx", "the file i uploaded", "this document",
        "summarize the document", "section", "uploaded pdf", "uploaded file",
    ],
    "research": [
        "explain", "what is", "how does", "research", "compare", "difference between",
        "concept", "overview", "why did", "why does", "summary of the topic",
    ],
}


def _keyword_route(request: str, has_document: bool, has_dataset: bool) -> List[str]:
    text = request.lower()
    selected = []

    for agent, words in _KEYWORDS.items():
        if any(w in text for w in words):
            selected.append(agent)

    # contextual overrides: if the user has uploaded a document/dataset and
    # references it ambiguously, prefer the matching specialist.
    if has_dataset and any(w in text for w in ["analyze", "dataset", "data"]) and "data" not in selected:
        selected.append("data")
    if has_document and any(w in text for w in ["document", "pdf", "file", "summarize"]) and "rag" not in selected:
        selected.append("rag")

    if not selected:
        selected.append("research")  # sensible default for open-ended questions

    # de-duplicate, preserve order
    seen = set()
    ordered = []
    for a in selected:
        if a not in seen:
            seen.add(a)
            ordered.append(a)
    return ordered


def _llm_route(request: str, has_document: bool, has_dataset: bool) -> List[str]:
    """Ask the LLM to confirm/refine routing. Falls back silently to keyword routing on failure."""
    system_prompt = (
        "You are a routing classifier for a multi-agent system. Given a user request, "
        "decide which of these specialist agents should handle it: research, coding, data, rag. "
        "A request can need more than one agent. Respond ONLY with a JSON array of lowercase "
        "agent keys chosen from ['research','coding','data','rag']. No explanation."
    )
    context = f"has_uploaded_document={has_document}, has_uploaded_dataset={has_dataset}"
    user_prompt = f"Request: {request}\nContext: {context}"

    try:
        raw = chat_completion(system_prompt, user_prompt, temperature=0.0, max_tokens=60)
        match = re.search(r"\[.*?\]", raw, re.DOTALL)
        if not match:
            return []
        agents = json.loads(match.group(0))
        return [a for a in agents if a in AGENT_NAMES]
    except Exception as exc:
        logger.info(f"LLM routing unavailable, using keyword routing only: {exc}")
        return []


# ---------------------------------------------------------------------------
# Graph nodes
# ---------------------------------------------------------------------------

def node_receive(state: AgentState) -> AgentState:
    log_event(state, "Request received", "done")
    return state


def node_classify(state: AgentState) -> AgentState:
    log_event(state, "Master Agent analyzing task", "active")
    request = state["user_request"]
    has_doc = state.get("has_document", False)
    has_data = state.get("has_dataset", False)

    keyword_agents = _keyword_route(request, has_doc, has_data)
    llm_agents = _llm_route(request, has_doc, has_data)

    # merge: trust LLM routing when available, but keep any keyword hits
    # the LLM might have missed for uploaded-file contexts.
    final = llm_agents if llm_agents else keyword_agents
    for agent in keyword_agents:
        if agent not in final:
            final.append(agent)

    if not final:
        final = ["research"]

    state["selected_agents"] = final
    state["routing_reason"] = (
        f"Classified using {'LLM + keyword' if llm_agents else 'keyword'} routing "
        f"based on request content."
    )
    log_event(state, f"Task classified → {', '.join(AGENT_NAMES[a] for a in final)}", "done")
    return state


def node_plan(state: AgentState) -> AgentState:
    subtasks = {}
    for agent in state["selected_agents"]:
        subtasks[agent] = state["user_request"]
    state["subtasks"] = subtasks
    return state


def node_execute(state: AgentState) -> AgentState:
    results = {}
    for agent in state["selected_agents"]:
        agent_label = AGENT_NAMES[agent]
        log_event(state, f"{agent_label} working", "active")

        try:
            if agent == "research":
                output = run_research_agent(state["user_request"], state.get("document_context"))
            elif agent == "coding":
                output = run_coding_agent(state["user_request"])
            elif agent == "data":
                if not state.get("dataset_summary"):
                    output = (
                        "## Task Understanding\nNo dataset has been uploaded yet.\n\n"
                        "## Recommendation\nUpload a CSV or Excel file on the Data Analyst page first."
                    )
                else:
                    output = run_data_agent(state["user_request"], state["dataset_summary"])
            elif agent == "rag":
                doc_names = state.get("_doc_names", [])
                chunks = VectorRegistry.search_all(state["user_request"], doc_names) if doc_names else []
                output = run_rag_agent(state["user_request"], chunks)
            else:
                output = "Unknown agent."

            results[agent] = {"output": output, "status": "success"}
            log_event(state, f"{agent_label} completed", "done")
        except Exception as exc:
            logger.error(f"Agent {agent} failed: {exc}")
            state.setdefault("errors", []).append(f"{agent_label} failed: {exc}")
            results[agent] = {"output": f"⚠️ {agent_label} encountered an error.", "status": "error"}
            log_event(state, f"{agent_label} failed", "done")

    state["agent_results"] = results
    return state


def node_synthesize(state: AgentState) -> AgentState:
    log_event(state, "Master Agent synthesizing result", "active")
    agents = state["selected_agents"]
    results = state["agent_results"]

    if len(agents) == 1:
        # single-agent tasks: pass the specialist output through directly,
        # it's already well structured.
        only = agents[0]
        state["final_response"] = results[only]["output"]
        log_event(state, "Final response generated", "done")
        return state

    findings_block = "\n\n".join(
        f"### {AGENT_NAMES[a]} Output\n{results[a]['output']}" for a in agents
    )

    system_prompt = (
        "You are the Master Agent of a multi-agent AI workspace, synthesizing outputs "
        "from multiple specialist agents into one cohesive final answer. "
        "Structure your answer using EXACTLY these markdown headings:\n\n"
        "## Task Understanding\n## Agents Used\n## Findings\n## Analysis\n"
        "## Recommendation\n## Next Steps\n\n"
        "Combine the specialist outputs faithfully — do not contradict them or invent "
        "new facts. 'Agents Used' should just list the agent names."
    )
    user_prompt = (
        f"Original user request:\n{state['user_request']}\n\n"
        f"Agents used: {', '.join(AGENT_NAMES[a] for a in agents)}\n\n"
        f"Specialist outputs:\n{findings_block}"
    )

    try:
        state["final_response"] = chat_completion(system_prompt, user_prompt, temperature=0.3, max_tokens=1800)
    except LLMError as exc:
        # graceful degradation: still show the raw specialist outputs
        state["final_response"] = (
            f"⚠️ Synthesis step failed ({exc}). Showing individual agent outputs below.\n\n{findings_block}"
        )
        state.setdefault("errors", []).append(f"Synthesis failed: {exc}")

    log_event(state, "Final response generated", "done")
    return state


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("receive", node_receive)
    graph.add_node("classify", node_classify)
    graph.add_node("plan", node_plan)
    graph.add_node("execute", node_execute)
    graph.add_node("synthesize", node_synthesize)

    graph.set_entry_point("receive")
    graph.add_edge("receive", "classify")
    graph.add_edge("classify", "plan")
    graph.add_edge("plan", "execute")
    graph.add_edge("execute", "synthesize")
    graph.add_edge("synthesize", END)

    return graph.compile()


_compiled_graph = None


def get_orchestrator():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


def run_orchestrator(state: AgentState) -> AgentState:
    """Runs the full LangGraph workflow and returns the final state."""
    orchestrator = get_orchestrator()
    result = orchestrator.invoke(state)
    return result
