"""
agents/data_agent.py
Answers natural-language questions about an uploaded dataset, grounded in
a real computed profile of that dataset (no hallucinated numbers).
"""
from __future__ import annotations

from services.llm_service import chat_completion, LLMError

SYSTEM_PROMPT = """You are the Data Analyst Agent inside AgentFlow AI, a multi-agent workspace.
You analyze tabular datasets and answer questions using ONLY the statistics
provided to you in the "DATASET PROFILE" section — never invent numbers that
aren't grounded in it. If the profile doesn't contain enough information to
answer precisely, say so explicitly and describe what additional analysis
would be needed.

Structure your answer using EXACTLY these markdown headings:

## Task Understanding
## Key Statistics Used
## Analysis
## Business Insights
## Recommendation
"""


def run_data_agent(request: str, dataset_summary: str) -> str:
    user_prompt = (
        f"User question:\n{request}\n\n"
        f"DATASET PROFILE (ground truth, computed directly from the uploaded file):\n{dataset_summary}"
    )

    try:
        return chat_completion(SYSTEM_PROMPT, user_prompt, temperature=0.3, max_tokens=1400)
    except LLMError as exc:
        return f"⚠️ Data Analyst Agent failed to generate a response: {exc}"
