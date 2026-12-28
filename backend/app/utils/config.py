"""Application configuration loaded from environment variables."""

from functools import lru_cache
import os
from pathlib import Path
import shutil
from typing import List

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


def _detect_tesseract() -> str:
    env_cmd = os.getenv("TESSERACT_CMD", "").strip()
    if env_cmd and Path(env_cmd).exists():
        return env_cmd
    on_path = shutil.which("tesseract")
    if on_path:
        return on_path
    windows_candidates = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for candidate in windows_candidates:
        if Path(candidate).exists():
            return candidate
    return ""


class Settings:
    """Typed runtime settings with safe local defaults."""

    APP_NAME: str = os.getenv("APP_NAME", "MediAssist AI")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'mediassist.db').as_posix()}")
    UPLOAD_DIR: Path = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads"))).resolve()
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "15"))
    MAX_FILE_SIZE_BYTES: int = MAX_FILE_SIZE_MB * 1024 * 1024
    ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}

    CORS_ORIGINS: List[str] = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
        if origin.strip()
    ]

    TESSERACT_CMD: str = _detect_tesseract()

    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "none").strip().lower()
    AI_API_KEY: str = os.getenv("AI_API_KEY", "").strip()
    AI_MODEL: str = os.getenv("AI_MODEL", "").strip()
    AI_BASE_URL: str = os.getenv("AI_BASE_URL", "").strip()

    TRANSLATION_PROVIDER: str = os.getenv("TRANSLATION_PROVIDER", "auto").strip().lower()

    EMBEDDING_BACKEND: str = os.getenv("EMBEDDING_BACKEND", "tfidf_faiss").strip().lower()
    SENTENCE_TRANSFORMER_MODEL: str = os.getenv("SENTENCE_TRANSFORMER_MODEL", "all-MiniLM-L6-v2").strip()

    DISCLAIMER_TEXT: str = (
        "MediAssist AI provides educational information only and does not replace "
        "professional medical advice, diagnosis or treatment. Consult a qualified "
        "healthcare professional for medical decisions."
    )

    @property
    def is_ai_configured(self) -> bool:
        if self.AI_PROVIDER in ("", "none", "disabled"):
            return False
        if self.AI_PROVIDER == "ollama":
            return bool(self.AI_MODEL or self.AI_BASE_URL)
        return bool(self.AI_API_KEY)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return settings
