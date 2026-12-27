"""
utils/helpers.py
Small formatting / display helpers shared across pages.
"""
from __future__ import annotations

from datetime import datetime


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def status_badge_html(status: str) -> str:
    status = status.lower()
    mapping = {
        "success": ("badge-online", "Success"),
        "done": ("badge-online", "Done"),
        "error": ("badge-idle", "Error"),
        "failed": ("badge-idle", "Failed"),
        "pending": ("badge-idle", "Pending"),
        "running": ("badge-orange", "Running"),
    }
    css_class, label = mapping.get(status, ("badge-idle", status.title()))
    return f'<span class="badge {css_class}">{label}</span>'


def truncate(text: str, length: int = 80) -> str:
    text = text or ""
    return text if len(text) <= length else text[: length - 1] + "…"


def bytes_to_mb(n_bytes: int) -> float:
    return round(n_bytes / (1024 * 1024), 2)


def agent_icon(agent_key: str) -> str:
    return {
        "research": "🔎",
        "coding": "💻",
        "data": "📊",
        "rag": "📄",
    }.get(agent_key, "🤖")
