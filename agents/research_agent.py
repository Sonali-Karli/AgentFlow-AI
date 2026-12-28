"""
agents/research_agent.py
Understands research questions, optionally grounds itself in retrieved
document chunks, and produces a structured research output.
"""
from __future__ import annotations

from typing import Optional

from services.llm_service import chat_completion, LLMError

SYSTEM_PROMPT = """You are the Research Agent inside AgentFlow AI, a multi-agent workspace.
You specialize in explaining concepts, comparing ideas, and synthesizing findings.

Always structure your answer using EXACTLY these markdown headings:

## Research Objective
## Key Findings
## Important Concepts
## Comparison
## Conclusion
## Sources / References

- If document context is provided, ground "Key Findings" in it and cite it under "Sources / References".
- If no document context is available, state that the answer is based on general
  knowledge and omit fabricated sources.
- If the request doesn't call for a comparison, keep that section brief (state 'Not applicable').
- Be precise, avoid filler, and keep the whole answer focused and well organized.
"""


def run_research_agent(request: str, document_context: Optional[str] = None) -> str:
    context_block = ""
    if document_context:
        context_block = (
            "\n\nRELEVANT DOCUMENT EXCERPTS (retrieved via RAG, use these as grounding):\n"
            f"{document_context}\n"
        )

    user_prompt = f"Research request:\n{request}{context_block}"

    try:
        return chat_completion(SYSTEM_PROMPT, user_prompt, temperature=0.35, max_tokens=1400)
    except LLMError as exc:
        return f"⚠️ Research Agent failed to generate a response: {exc}"
