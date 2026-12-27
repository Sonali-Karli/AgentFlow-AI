"""
utils/validators.py
Validation helpers for uploads and user input, enforcing the security /
error-handling requirements (extension checks, size limits, empty input).
"""
from __future__ import annotations

from typing import Optional, Tuple

from config import settings


def validate_upload_size(file_bytes: bytes) -> Tuple[bool, Optional[str]]:
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_MB:
        return False, f"File is {size_mb:.1f} MB, which exceeds the {settings.MAX_UPLOAD_MB} MB limit."
    return True, None


def validate_document_extension(filename: str) -> Tuple[bool, Optional[str]]:
    ext = filename.lower().split(".")[-1] if "." in filename else ""
    if ext not in settings.ALLOWED_DOC_TYPES:
        allowed = ", ".join(settings.ALLOWED_DOC_TYPES)
        return False, f"Unsupported document type '.{ext}'. Allowed types: {allowed}."
    return True, None


def validate_dataset_extension(filename: str) -> Tuple[bool, Optional[str]]:
    ext = filename.lower().split(".")[-1] if "." in filename else ""
    if ext not in settings.ALLOWED_DATA_TYPES:
        allowed = ", ".join(settings.ALLOWED_DATA_TYPES)
        return False, f"Unsupported dataset type '.{ext}'. Allowed types: {allowed}."
    return True, None


def validate_non_empty_request(text: str) -> Tuple[bool, Optional[str]]:
    if not text or not text.strip():
        return False, "Please enter a task or question before submitting."
    if len(text.strip()) < 3:
        return False, "Please provide a bit more detail about your task."
    return True, None
