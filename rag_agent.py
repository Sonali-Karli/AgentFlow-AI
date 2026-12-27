"""
agents/rag_agent.py
Answers questions grounded in retrieved chunks from uploaded documents.
"""
from __future__ import annotations

from typing import List, Tuple

from services.llm_service import chat_completion, LLMError

SYSTEM_PROMPT = """You are the Document / RAG Agent inside AgentFlow AI, a multi-agent workspace.
You answer questions strictly using the retrieved document excerpts provided
to you. If the excerpts don't contain the answer, say so clearly instead of
guessing.

Structure your answer using EXACTLY these markdown headings:

## Answer
## Supporting Evidence
## Confidence

- "Supporting Evidence" should reference which excerpt(s) informed the answer.
- "Confidence" should be one of: High / Medium / Low, with a one-line reason.
"""


def run_rag_agent(request: str, retrieved_chunks: List[Tuple[str, str, float]]) -> str:
    if not retrieved_chunks:
        excerpt_block = "No relevant excerpts were retrieved from the uploaded document(s)."
    else:
        excerpt_block = "\n\n".join(
            f"[Excerpt {i+1} — from '{name}', relevance {score:.2f}]\n{chunk}"
            for i, (name, chunk, score) in enumerate(retrieved_chunks)
        )

    user_prompt = f"Question:\n{request}\n\nRetrieved excerpts:\n{excerpt_block}"

    try:
        return chat_completion(SYSTEM_PROMPT, user_prompt, temperature=0.2, max_tokens=1200)
    except LLMError as exc:
        return f"⚠️ RAG Agent failed to generate a response: {exc}"
