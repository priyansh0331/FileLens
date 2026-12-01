from __future__ import annotations

from .errors import FileLensError
from .ranking_service import bm25_rank, reciprocal_rank_fusion


class RetrievalService:
    def __init__(self, store, embeddings, config):
        self.store, self.embeddings, self.config = store, embeddings, config

    def retrieve(self, question: str):
        if not self.store.health(): return []
        if self.store.collection.count() == 0: return []
        vector = self.embeddings.embed_query(question)
        dense = self.store.query(vector, self.config["DENSE_CANDIDATES"])
        all_chunks = self.store.all_chunks()
        keyword_ids = bm25_rank(question, all_chunks, self.config["KEYWORD_CANDIDATES"])
        dense_ids = [c["chunk_id"] for c in dense]
        fused = reciprocal_rank_fusion([dense_ids, keyword_ids], self.config["RRF_K"])
        by_id = {c["chunk_id"]: c for c in all_chunks}
        dense_distances = {c["chunk_id"]: c["distance"] for c in dense}
        ordered = sorted(fused, key=fused.get, reverse=True)[:self.config["RETRIEVAL_TOP_K"]]
        return [{**by_id[cid], "score": fused[cid], "distance": dense_distances.get(cid),
                 "excerpt": by_id[cid]["text"]} for cid in ordered if cid in by_id]
