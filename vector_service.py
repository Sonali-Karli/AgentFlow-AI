"""
services/vector_service.py
Lightweight in-memory vector store for document retrieval (RAG).

Uses OpenAI embeddings + FAISS when an API key is configured. When running
in demo mode (no key), falls back to a simple TF-IDF-like keyword overlap
ranker so the RAG page still works end-to-end without any external API.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple
import re

import numpy as np

from config import settings, logger
from services.llm_service import get_embedding


@dataclass
class DocChunkStore:
    """One store per uploaded document (chunks + optional embeddings)."""

    doc_name: str
    chunks: List[str] = field(default_factory=list)
    embeddings: List[List[float]] = field(default_factory=list)

    def build(self, chunks: List[str]) -> None:
        self.chunks = chunks
        self.embeddings = []
        if settings.demo_mode:
            return
        for chunk in chunks:
            vector = get_embedding(chunk)
            self.embeddings.append(vector if vector else [])

    def search(self, query: str, top_k: int = settings.TOP_K_CHUNKS) -> List[Tuple[str, float]]:
        if not self.chunks:
            return []

        if not settings.demo_mode and self.embeddings and self.embeddings[0]:
            return self._semantic_search(query, top_k)
        return self._keyword_search(query, top_k)

    def _semantic_search(self, query: str, top_k: int) -> List[Tuple[str, float]]:
        query_vec = get_embedding(query)
        if not query_vec:
            return self._keyword_search(query, top_k)

        query_arr = np.array(query_vec)
        scored = []
        for chunk, emb in zip(self.chunks, self.embeddings):
            if not emb:
                continue
            emb_arr = np.array(emb)
            denom = (np.linalg.norm(query_arr) * np.linalg.norm(emb_arr)) or 1e-9
            score = float(np.dot(query_arr, emb_arr) / denom)
            scored.append((chunk, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def _keyword_search(self, query: str, top_k: int) -> List[Tuple[str, float]]:
        query_terms = set(re.findall(r"[a-zA-Z0-9]+", query.lower()))
        if not query_terms:
            return [(c, 0.0) for c in self.chunks[:top_k]]

        scored = []
        for chunk in self.chunks:
            chunk_terms = re.findall(r"[a-zA-Z0-9]+", chunk.lower())
            if not chunk_terms:
                continue
            overlap = sum(1 for t in chunk_terms if t in query_terms)
            score = overlap / (len(chunk_terms) ** 0.5)
            scored.append((chunk, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k] if scored else [(c, 0.0) for c in self.chunks[:top_k]]


class VectorRegistry:
    """Holds one DocChunkStore per document name, kept in st.session_state."""

    @staticmethod
    def get_or_create(doc_name: str, chunks: List[str]) -> DocChunkStore:
        import streamlit as st

        registry = st.session_state.setdefault("_vector_registry", {})
        if doc_name not in registry:
            store = DocChunkStore(doc_name=doc_name)
            store.build(chunks)
            registry[doc_name] = store
        return registry[doc_name]

    @staticmethod
    def search_all(query: str, doc_names: List[str], top_k: int = settings.TOP_K_CHUNKS) -> List[Tuple[str, str, float]]:
        """Search across multiple documents, returns (doc_name, chunk, score)."""
        import streamlit as st

        registry = st.session_state.get("_vector_registry", {})
        results: List[Tuple[str, str, float]] = []
        for name in doc_names:
            store = registry.get(name)
            if not store:
                continue
            for chunk, score in store.search(query, top_k):
                results.append((name, chunk, score))
        results.sort(key=lambda x: x[2], reverse=True)
        return results[:top_k]
