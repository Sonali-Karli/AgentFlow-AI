"""
services/document_service.py
Handles document upload -> text extraction -> cleaning -> chunking.
Supports PDF, TXT, DOCX.
"""
from __future__ import annotations

import io
import re
from typing import List

from config import settings, logger


class DocumentError(Exception):
    pass


def extract_text(file_bytes: bytes, filename: str) -> str:
    ext = filename.lower().split(".")[-1]

    if ext not in settings.ALLOWED_DOC_TYPES:
        raise DocumentError(f"Unsupported file type: .{ext}")

    try:
        if ext == "pdf":
            return _extract_pdf(file_bytes)
        elif ext == "txt":
            return file_bytes.decode("utf-8", errors="ignore")
        elif ext == "docx":
            return _extract_docx(file_bytes)
    except DocumentError:
        raise
    except Exception as exc:
        logger.error(f"Document extraction failed for {filename}: {exc}")
        raise DocumentError(
            f"Could not read '{filename}'. The file may be corrupted or password-protected."
        ) from exc

    raise DocumentError(f"Unsupported file type: .{ext}")


def _extract_pdf(file_bytes: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(file_bytes))
    if reader.is_encrypted:
        try:
            reader.decrypt("")
        except Exception:
            raise DocumentError("This PDF is password-protected and cannot be read.")

    pages_text = []
    for page in reader.pages:
        try:
            pages_text.append(page.extract_text() or "")
        except Exception:
            continue

    text = "\n".join(pages_text).strip()
    if not text:
        raise DocumentError(
            "No extractable text found in this PDF (it may be a scanned image)."
        )
    return text


def _extract_docx(file_bytes: bytes) -> str:
    import docx

    document = docx.Document(io.BytesIO(file_bytes))
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    text = "\n".join(paragraphs).strip()
    if not text:
        raise DocumentError("No text found in this DOCX file.")
    return text


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(
    text: str,
    chunk_size: int = settings.CHUNK_SIZE,
    overlap: int = settings.CHUNK_OVERLAP,
) -> List[str]:
    """Simple sliding-window character chunking, splitting on sentence
    boundaries where possible so chunks stay coherent."""
    if not text:
        return []

    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks: List[str] = []
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) + 1 <= chunk_size:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
            # start new chunk, carry a small overlap from the end of the previous one
            overlap_text = current[-overlap:] if overlap and current else ""
            current = f"{overlap_text} {sentence}".strip()

    if current:
        chunks.append(current)

    return [c for c in chunks if c.strip()]
