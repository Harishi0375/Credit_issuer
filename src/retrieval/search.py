"""Hybrid search: filter by issuer, run keyword (BM25) and embedding search side by side,
merge the two rankings with reciprocal rank fusion (RRF)."""
import argparse
import re

import numpy as np
from rank_bm25 import BM25Okapi

from src import config
from src.ingest.embed import load_chunks
from src.llm import get_embeddings

RRF_K = 60
ISSUERS = {r["issuer"].lower(): r["issuer"] for r in config.REPORTS}   # "basf" -> "BASF"


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


def check_issuer(issuer: str | None) -> str | None:
    """Only known issuers are allowed, so a model can't invent a company."""
    if issuer is None:
        return None
    if issuer.lower() not in ISSUERS:
        raise ValueError(f"Unknown issuer '{issuer}'. Known: {sorted(ISSUERS.values())}")
    return ISSUERS[issuer.lower()]


class DocumentIndex:
    def __init__(self):
        self.chunks = load_chunks()
        vectors = np.array([c["embedding"] for c in self.chunks], dtype=np.float32)
        self.vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
        self.embedder = get_embeddings()
        self._query_cache = {}

    def candidates(self, issuer: str | None) -> list[int]:
        """Metadata filter: positions of the chunks we're allowed to rank."""
        return [i for i, c in enumerate(self.chunks) if issuer is None or c["issuer"] == issuer]

    def keyword_ranking(self, query: str, idx: list[int]) -> list[int]:
        bm25 = BM25Okapi([tokenize(self.chunks[i]["text"]) for i in idx])
        scores = bm25.get_scores(tokenize(query))
        order = np.argsort(-scores)
        return [idx[j] for j in order if scores[j] > 0]

    def embed_query(self, query: str) -> np.ndarray:
        """Embed a query once and reuse it (saves API calls and rate limit)."""
        if query not in self._query_cache:
            q = np.array(self.embedder.embed_query(query), dtype=np.float32)
            self._query_cache[query] = q / np.linalg.norm(q)
        return self._query_cache[query]

    def embedding_ranking(self, query: str, idx: list[int]) -> list[int]:
        sims = self.vectors[idx] @ self.embed_query(query)   # cosine similarity
        return [idx[j] for j in np.argsort(-sims)]

    def search(self, query: str, issuer: str | None = None, k: int = config.SEARCH_K,
               mode: str = "hybrid") -> list[dict]:
        idx = self.candidates(check_issuer(issuer))
        if not idx:
            return []
        rankings = []
        if mode in ("hybrid", "keyword"):
            rankings.append(self.keyword_ranking(query, idx))
        if mode in ("hybrid", "embedding"):
            rankings.append(self.embedding_ranking(query, idx))

        scores: dict[int, float] = {}
        for ranking in rankings:
            for rank, i in enumerate(ranking, start=1):
                scores[i] = scores.get(i, 0.0) + 1 / (RRF_K + rank)
        top = sorted(scores, key=scores.get, reverse=True)[:k]
        return [{**{key: v for key, v in self.chunks[i].items() if key != "embedding"},
                 "score": round(scores[i], 4)} for i in top]


_index = None


def get_index() -> DocumentIndex:
    """Load the index once and reuse it (loading reads the whole JSON store)."""
    global _index
    if _index is None:
        _index = DocumentIndex()
    return _index


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Try a search.")
    p.add_argument("query")
    p.add_argument("--issuer")
    p.add_argument("--mode", default="hybrid", choices=["hybrid", "keyword", "embedding"])
    args = p.parse_args()
    for r in get_index().search(args.query, issuer=args.issuer, mode=args.mode):
        print(f"\n{r['score']} | {r['issuer']} p.{r['page']} | {r['kind']} | {r.get('title', '')}")
        print(r["text"][:300])