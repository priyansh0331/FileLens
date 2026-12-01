from __future__ import annotations

import requests

from .errors import FileLensError


class OllamaService:
    def __init__(self, config):
        self.base_url = config["OLLAMA_BASE_URL"]
        self.chat_model = config["OLLAMA_CHAT_MODEL"]
        self.embedding_model = config["OLLAMA_EMBED_MODEL"]
        self.timeout = config["REQUEST_TIMEOUT"]

    def _request(self, method, path, **kwargs):
        try:
            response = requests.request(method, f"{self.base_url}{path}", timeout=self.timeout, **kwargs)
            response.raise_for_status()
            return response.json()
        except requests.ConnectionError as exc:
            raise FileLensError("Ollama is not reachable. Start it with `ollama serve` and try again.", "ollama_unavailable", 503) from exc
        except requests.Timeout as exc:
            raise FileLensError("Ollama took too long to respond. Try again or use a smaller model.", "ollama_timeout", 504) from exc
        except requests.HTTPError as exc:
            detail = ""
            try:
                detail = exc.response.json().get("error", "")
            except Exception:
                pass
            if "not found" in detail.lower() or "pull" in detail.lower():
                model = kwargs.get("json", {}).get("model", "required model")
                raise FileLensError(f"Ollama model '{model}' is missing. Pull it with `ollama pull {model}`.", "model_missing", 503) from exc
            raise FileLensError("Ollama could not complete the request. Check the model and server logs.", "ollama_error", 502) from exc

    def embed(self, texts: list[str]) -> list[list[float]]:
        data = self._request("POST", "/api/embed", json={"model": self.embedding_model, "input": texts})
        vectors = data.get("embeddings")
        if not isinstance(vectors, list) or len(vectors) != len(texts):
            raise FileLensError("Ollama returned an unexpected embedding response.", "embedding_error", 502)
        return vectors

    def generate(self, prompt: str, system: str, temperature: float) -> str:
        data = self._request("POST", "/api/chat", json={"model": self.chat_model, "stream": False,
                            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                            "options": {"temperature": temperature}})
        return data.get("message", {}).get("content", "").strip()

    def status(self):
        try:
            data = self._request("GET", "/api/tags")
            names = [m.get("name", "") for m in data.get("models", [])]
            available = {"chat": self.chat_model in names or any(n.startswith(self.chat_model + ":") for n in names),
                         "embedding": self.embedding_model in names or any(n.startswith(self.embedding_model + ":") for n in names)}
            instructions = []
            if not available["chat"]: instructions.append(f"Run: ollama pull {self.chat_model}")
            if not available["embedding"]: instructions.append(f"Run: ollama pull {self.embedding_model}")
            return {"reachable": True, "chat_model": self.chat_model, "embedding_model": self.embedding_model,
                    "available_models": available, "model_names": names, "instructions": instructions}
        except FileLensError as exc:
            return {"reachable": False, "chat_model": self.chat_model, "embedding_model": self.embedding_model,
                    "available_models": {"chat": False, "embedding": False}, "instructions": [exc.message]}
