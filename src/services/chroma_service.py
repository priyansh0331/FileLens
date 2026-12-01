from __future__ import annotations

from .errors import FileLensError


class ChromaStore:
    COLLECTION = "filelens_chunks"

    def __init__(self, client, embedding_model: str):
        self.client = client
        self.collection = client.get_or_create_collection(
            name=self.COLLECTION, metadata={"hnsw:space": "cosine", "embedding_model": embedding_model})
        stored_model = (self.collection.metadata or {}).get("embedding_model")
        if stored_model and stored_model != embedding_model and self.collection.count():
            raise RuntimeError(f"Chroma contains vectors for {stored_model}; configure that model or clear/re-embed the collection.")

    def health(self):
        self.collection.count()
        return True

    def add(self, records: list[dict], embeddings: list[list[float]]):
        try:
            self.collection.add(ids=[r["chunk_id"] for r in records], embeddings=embeddings,
                                documents=[r["text"] for r in records], metadatas=[r["metadata"] for r in records])
        except Exception as exc:
            raise FileLensError("Could not save document vectors to ChromaDB.", "chroma_error", 500) from exc

    def delete_document(self, document_id: str):
        self.collection.delete(where={"document_id": document_id})

    def all_chunks(self):
        data = self.collection.get(include=["documents", "metadatas"])
        return [{"chunk_id": i, "text": t, **m} for i, t, m in zip(data["ids"], data["documents"], data["metadatas"])]

    def query(self, embedding: list[float], limit: int):
        count = self.collection.count()
        if not count:
            return []
        data = self.collection.query(query_embeddings=[embedding], n_results=min(limit, count),
                                     include=["documents", "metadatas", "distances"])
        results = []
        for i, cid in enumerate(data["ids"][0]):
            meta = data["metadatas"][0][i]
            results.append({"chunk_id": cid, "text": data["documents"][0][i], **meta,
                            "distance": float(data["distances"][0][i])})
        return results
