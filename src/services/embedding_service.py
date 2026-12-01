from .errors import FileLensError


class EmbeddingService:
    def __init__(self, ollama, model):
        self.ollama, self.model = ollama, model

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for start in range(0, len(texts), 32):
            vectors.extend(self.ollama.embed(texts[start:start + 32]))
        if vectors and len({len(v) for v in vectors}) != 1:
            raise FileLensError("Embedding model returned inconsistent vector dimensions.", "embedding_dimension_error", 502)
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self.embed_many([text])[0]
