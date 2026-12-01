from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "filelens-local-development")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", "40")) * 1024 * 1024
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "llama3.2:3b")
    OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
    CHROMA_PATH = Path(os.getenv("CHROMA_PATH", str(ROOT / "chroma_db")))
    UPLOAD_FOLDER = Path(os.getenv("UPLOAD_FOLDER", str(ROOT / "data" / "documents")))
    REGISTRY_PATH = Path(os.getenv("REGISTRY_PATH", str(ROOT / "data" / "registry.json")))
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
    RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))
    DENSE_CANDIDATES = int(os.getenv("DENSE_CANDIDATES", "20"))
    KEYWORD_CANDIDATES = int(os.getenv("KEYWORD_CANDIDATES", "20"))
    RRF_K = int(os.getenv("RRF_K", "60"))
    TEMPERATURE = float(os.getenv("OLLAMA_TEMPERATURE", "0.1"))
    REQUEST_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "120"))
    ALLOWED_EXTENSIONS = {"pdf", "txt", "docx"}
