from __future__ import annotations

import re

from rank_bm25 import BM25Plus


def reciprocal_rank_fusion(rankings: list[list[str]], k: int = 60) -> dict[str, float]:
    scores = {}
    for ranking in rankings:
        for rank, item_id in enumerate(ranking, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)
    return scores


def tokenize(text: str) -> list[str]:
    return re.findall(r"[\w-]+", text.lower(), flags=re.UNICODE)


def bm25_rank(query: str, documents: list[dict], limit: int, k1: float = 1.5, b: float = 0.75) -> list[str]:
    if not documents or limit <= 0:
        return []
    tokens = [tokenize(d["text"]) for d in documents]
    query_tokens = tokenize(query)
    if not query_tokens or not any(tokens):
        return []
    model = BM25Plus(tokens, k1=k1, b=b)
    query_terms = set(query_tokens)
    scored = [(score, documents[i]["chunk_id"]) for i, score in enumerate(model.get_scores(query_tokens))
              if query_terms.intersection(tokens[i])]
    scored.sort(key=lambda item: item[0], reverse=True)
    return [doc_id for score, doc_id in scored[:limit] if score > 0]
