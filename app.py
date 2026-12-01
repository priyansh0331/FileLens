from __future__ import annotations

import logging
from pathlib import Path

import chromadb
from flask import Flask, jsonify, render_template

from config import Config
from src.routes import register_routes
from src.services.chroma_service import ChromaStore
from src.services.document_service import DocumentService
from src.services.embedding_service import EmbeddingService
from src.services.generation_service import GenerationService
from src.services.ollama_service import OllamaService
from src.services.retrieval_service import RetrievalService


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["CHROMA_PATH"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["REGISTRY_PATH"]).parent.mkdir(parents=True, exist_ok=True)

    ollama = OllamaService(app.config)
    embeddings = EmbeddingService(ollama, app.config["OLLAMA_EMBED_MODEL"])
    client = chromadb.PersistentClient(path=str(app.config["CHROMA_PATH"]))
    store = ChromaStore(client, app.config["OLLAMA_EMBED_MODEL"])
    documents = DocumentService(app.config, embeddings, store)
    retrieval = RetrievalService(store, embeddings, app.config)
    generation = GenerationService(ollama, app.config)
    app.extensions["filelens"] = {"ollama": ollama, "store": store, "documents": documents,
                                   "retrieval": retrieval, "generation": generation}
    register_routes(app)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.errorhandler(413)
    def too_large(_error):
        return jsonify(error={"code": "file_too_large", "message": f"Upload exceeds the {app.config['MAX_CONTENT_LENGTH'] // (1024 * 1024)} MB limit."}), 413

    @app.errorhandler(500)
    def internal_error(_error):
        logging.exception("Unhandled server error")
        return jsonify(error={"code": "server_error", "message": "FileLens hit an unexpected error. Check the server log."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
