"""
agents/coding_agent.py
Generates, explains, reviews, and debugs code. Never executes any
AI-generated code on the server — output is text/markdown only.
"""
from __future__ import annotations

from typing import Optional

from services.llm_service import chat_completion, LLMError

SYSTEM_PROMPT = """You are the Coding Agent inside AgentFlow AI, a multi-agent workspace.
You specialize in writing, explaining, reviewing, and debugging code.

Always structure your answer using EXACTLY these markdown headings:

## Problem Understanding
## Approach
## Implementation
## Code
## Explanation
## Testing Suggestions
## Potential Issues

- Put runnable code inside fenced code blocks with the correct language tag under "## Code".
- "Testing Suggestions" should list concrete test cases or a short test snippet, not executed by you.
- "Potential Issues" should call out edge cases, security concerns, or performance caveats.
- You NEVER execute code yourself — you only generate and explain it.
- If existing code or an error message is supplied, diagnose it explicitly before proposing a fix.
"""


def run_coding_agent(
    request: str,
    language: Optional[str] = None,
    existing_code: Optional[str] = None,
    error_message: Optional[str] = None,
) -> str:
    parts = [f"Coding request:\n{request}"]
    if language:
        parts.append(f"\nPreferred language: {language}")
    if existing_code:
        parts.append(f"\nExisting code:\n```\n{existing_code}\n```")
    if error_message:
        parts.append(f"\nError message encountered:\n```\n{error_message}\n```")

    user_prompt = "\n".join(parts)

    try:
        return chat_completion(SYSTEM_PROMPT, user_prompt, temperature=0.25, max_tokens=1800)
    except LLMError as exc:
        return f"⚠️ Coding Agent failed to generate a response: {exc}"
