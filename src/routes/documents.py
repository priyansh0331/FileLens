from flask import Blueprint, jsonify, request

from .common import services
from src.services.errors import FileLensError

documents_bp = Blueprint("documents", __name__)


@documents_bp.get("/documents")
def list_documents():
    return jsonify(documents=services()["documents"].list_documents())


@documents_bp.post("/documents/upload")
def upload_documents():
    files = request.files.getlist("files") or request.files.getlist("file")
    if not files:
        return jsonify(error={"code": "missing_file", "message": "Choose at least one file to upload."}), 400
    results = []
    for uploaded in files:
        try:
            results.append(services()["documents"].ingest(uploaded))
        except FileLensError as exc:
            results.append({"filename": uploaded.filename or "Unknown file", "status": "error", "error": exc.message})
    code = 200 if all(x["status"] == "indexed" or x["status"] == "duplicate" for x in results) else 207
    return jsonify(documents=results), code


@documents_bp.delete("/documents/<document_id>")
def delete_document(document_id):
    try:
        services()["documents"].delete(document_id)
        return jsonify(deleted=True, document_id=document_id)
    except FileLensError as exc:
        return jsonify(error={"code": exc.code, "message": exc.message}), exc.status
