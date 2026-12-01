from flask import Blueprint, jsonify, request

from .common import services
from src.services.errors import FileLensError

chat_bp = Blueprint("chat", __name__)


def _question():
    body = request.get_json(silent=True) or {}
    question = body.get("question", "")
    if not isinstance(question, str) or not question.strip():
        return None
    return question.strip()


@chat_bp.post("/retrieve")
def retrieve():
    question = _question()
    if question is None:
        return jsonify(error={"code": "invalid_question", "message": "Enter a question to search your documents."}), 400
    try:
        chunks = services()["retrieval"].retrieve(question)
        return jsonify(question=question, results=chunks, count=len(chunks))
    except FileLensError as exc:
        return jsonify(error={"code": exc.code, "message": exc.message}), exc.status


@chat_bp.post("/chat")
def chat():
    question = _question()
    if question is None:
        return jsonify(error={"code": "invalid_question", "message": "Enter a question to ask your documents."}), 400
    svc = services()
    try:
        chunks = svc["retrieval"].retrieve(question)
        if not chunks:
            return jsonify(answer="I couldn't find indexed document passages to answer that. Upload a document first.", sources=[], retrieval={"count": 0})
        answer = svc["generation"].answer(question, chunks)
        sources = [{"source_id": f"Source {i}", **{k: c.get(k) for k in ("chunk_id", "filename", "page", "excerpt", "score")}}
                   for i, c in enumerate(chunks, 1)]
        return jsonify(answer=answer, sources=sources, retrieval={"count": len(chunks), "method": "dense + BM25 with reciprocal rank fusion"})
    except FileLensError as exc:
        return jsonify(error={"code": exc.code, "message": exc.message}), exc.status
