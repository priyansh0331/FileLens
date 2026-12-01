from src.services.ranking_service import bm25_rank, reciprocal_rank_fusion


def test_rrf_combines_rankings():
    scores = reciprocal_rank_fusion([["a", "b"], ["b", "c"]], 60)
    assert scores["b"] > scores["a"] > scores["c"]


def test_bm25_prefers_exact_terms():
    docs = [{"chunk_id":"1", "text":"orchid cultivation guide"},
            {"chunk_id":"2", "text":"astronomy telescope observations"}]
    assert bm25_rank("orchid guide", docs, 2)[0] == "1"


def test_no_keyword_match_returns_empty():
    assert bm25_rank("not present", [{"chunk_id":"1", "text":"something"}], 2) == []
