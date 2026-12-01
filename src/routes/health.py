from flask import Blueprint, jsonify

from .common import services

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    svc = services()
    ollama = svc["ollama"].status()
    try:
        chroma_ok = svc["store"].health()
    except Exception:
        chroma_ok = False
    return jsonify(status="ok", ollama=ollama, chroma={"available": chroma_ok})


@health_bp.get("/models")
def models():
    status = services()["ollama"].status()
    return jsonify(chat_model=status["chat_model"], embedding_model=status["embedding_model"],
                   reachable=status["reachable"], available_models=status["available_models"],
                   instructions=status["instructions"])
