"""Upload file validation, magic-byte inspection, and path-safe storage helpers."""

import hashlib
from pathlib import Path
import re
from typing import Tuple
import uuid

from fastapi import HTTPException, status

from app.utils.config import Settings

MAGIC_SIGNATURES = {
    ".pdf": [b"%PDF-"],
    ".png": [b"\x89PNG\r\n\x1a\n"],
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
}

MIME_BY_EXT = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


def sanitize_filename(filename: str) -> str:
    """Keep a readable display name free of path separators or control chars."""
    base = Path(filename or "report").name
    cleaned = re.sub(r"[^A-Za-z0-9._ -]+", "_", base).strip(" ._")
    return cleaned[:120] or "medical_report"


def validate_and_inspect_upload(filename: str, content: bytes, settings: Settings) -> Tuple[str, str, str]:
    """
    Validate file extension, non-empty payload, size limit, and magic header bytes.

    Returns (sanitized_original_filename, extension, sha256_hex).
    """
    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing filename on uploaded file.",
        )

    ext = Path(filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Allowed formats: PDF, JPG, JPEG, PNG.",
        )

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(content) > settings.MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB} MB.",
        )

    signatures = MAGIC_SIGNATURES.get(ext, [])
    if signatures and not any(content.lstrip().startswith(sig) if ext == ".pdf" else content.startswith(sig) for sig in signatures):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File contents do not match the declared {ext.upper()} format. Please upload a valid file.",
        )

    sha256_hex = hashlib.sha256(content).hexdigest()
    return sanitize_filename(filename), ext, sha256_hex


def save_upload_safely(content: bytes, ext: str, settings: Settings) -> Tuple[str, Path]:
    """Store uploaded bytes under a randomized UUID filename within UPLOAD_DIR."""
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    target_path = (settings.UPLOAD_DIR / stored_filename).resolve()
    upload_root = settings.UPLOAD_DIR.resolve()
    try:
        target_path.relative_to(upload_root)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload path.") from exc

    target_path.write_bytes(content)
    return stored_filename, target_path


def resolve_stored_file(stored_filename: str, settings: Settings) -> Path:
    """Resolve a stored filename strictly inside UPLOAD_DIR without traversal."""
    if not stored_filename or "/" in stored_filename or "\\" in stored_filename:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.")
    upload_root = settings.UPLOAD_DIR.resolve()
    candidate = (upload_root / stored_filename).resolve()
    try:
        candidate.relative_to(upload_root)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid file path.") from exc
    if not candidate.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report file missing from protected storage.")
    return candidate
