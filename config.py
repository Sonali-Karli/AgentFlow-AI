
"""
Centralized configuration for AgentFlow AI.
Loads secrets from Streamlit secrets or .env.
"""
from __future__ import annotations

import os
import logging
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("agentflow")


def _get_secret(key: str, default: str = "") -> str:
    try:
        import streamlit as st

        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.getenv(key, default)


@dataclass(frozen=True)
class Settings:
    GROQ_API_KEY: str = _get_secret("GROQ_API_KEY", "")
    DEFAULT_MODEL: str = _get_secret(
        "GROQ_MODEL", "openai/gpt-oss-20b"
    )

    # Groq is used for chat, not embeddings.
    EMBEDDING_MODEL: str = "text-embedding-3-small"

    APP_NAME: str = "AgentFlow AI"
    APP_TAGLINE: str = "Multi-Agent AI Workspace"

    MAX_UPLOAD_MB: int = 25
    ALLOWED_DOC_TYPES: tuple = ("pdf", "txt", "docx")
    ALLOWED_DATA_TYPES: tuple = ("csv", "xlsx")

    CHUNK_SIZE: int = 900
    CHUNK_OVERLAP: int = 150
    TOP_K_CHUNKS: int = 4

    @property
    def demo_mode(self) -> bool:
        return not bool(self.GROQ_API_KEY)


settings = Settings()
