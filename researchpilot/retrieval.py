"""Hibrit getirme: Qdrant (bellek içi, vektör) + BM25 (anahtar kelime) + RRF birleştirme.

Uyarlama kaynağı: ders reposu week5/rag.py (MIT, Baha Kırbaşoğlu) — Türkçe küçültme, kaba kök
kırpma ve RRF (k=60). ResearchPilot farkları:
- Belge başına getirme: seçili HER makaleden ayrı top-k alınır; çok makaleli sorularda hiçbir makale
  global sıralamada dışarıda kalmaz.
- Her oturumun kendi indeksi vardır (Qdrant ":memory:"); oturumlar arası paylaşım yoktur (KK17).
- Vektörler yoksa (gömme hizmeti çökmüş) yalnızca BM25 ile çalışır.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
from qdrant_client import QdrantClient, models
from rank_bm25 import BM25Okapi

from researchpilot.chunking import Chunk

RRF_K = 60
_COLLECTION = "parcalar"
_TR_LOWER = str.maketrans("IİÇĞÖŞÜ", "ıiçğöşü")


def tr_lower(text: str) -> str:
    """Python'ın lower()'ı 'I'→'i' yapar; Türkçede 'I'→'ı', 'İ'→'i' olmalı."""
    return text.translate(_TR_LOWER).lower()


def tokenize(text: str, stem_len: int = 6) -> list[str]:
    """Kaba Türkçe/İngilizce tokenleme: küçült, kelimeleri al, uzun kelimeleri ilk 6 harfe kırp."""
    return [w[:stem_len] for w in re.findall(r"\w+", tr_lower(text))]


def rrf_fuse(rankings: list[list[int]], k: int = RRF_K) -> dict[int, float]:
    """Reciprocal Rank Fusion: her listede sıra r için 1/(k+r) toplanır."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking, start=1):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank)
    return scores


@dataclass(frozen=True)
class Retrieved:
    chunk: Chunk
    score: float
    methods: tuple[str, ...] = field(default_factory=tuple)


class HybridIndex:
    def __init__(self, chunks: list[Chunk], vectors: np.ndarray | None, embed_tag: str | None = None):
        if not chunks:
            raise ValueError("İndekslenecek parça yok.")
        if vectors is not None and len(vectors) != len(chunks):
            raise ValueError("Parça ve vektör sayısı eşleşmiyor.")
        self.chunks = chunks
        self.embed_tag = embed_tag
        self.doc_ids = sorted({c.doc_id for c in chunks})
        self._by_doc: dict[str, list[int]] = {d: [] for d in self.doc_ids}
        for i, c in enumerate(chunks):
            self._by_doc[c.doc_id].append(i)
        self._bm25 = BM25Okapi([tokenize(c.text) for c in chunks])
        self._qdrant: QdrantClient | None = None
        if vectors is not None:
            self._qdrant = QdrantClient(":memory:")
            self._qdrant.create_collection(
                _COLLECTION, vectors_config=models.VectorParams(size=vectors.shape[1], distance=models.Distance.COSINE)
            )
            self._qdrant.upsert(_COLLECTION, points=[
                models.PointStruct(id=i, vector=v.tolist(), payload={"doc_id": c.doc_id})
                for i, (c, v) in enumerate(zip(chunks, vectors))
            ])

    @property
    def has_vectors(self) -> bool:
        return self._qdrant is not None

    def _vector_rank(self, query_vector: np.ndarray, doc_id: str, limit: int) -> list[int]:
        flt = models.Filter(must=[models.FieldCondition(key="doc_id", match=models.MatchValue(value=doc_id))])
        hits = self._qdrant.query_points(_COLLECTION, query=query_vector.tolist(), query_filter=flt, limit=limit).points
        return [int(h.id) for h in hits]

    def _bm25_rank(self, scores: np.ndarray, doc_id: str, limit: int) -> list[int]:
        idx = [i for i in self._by_doc[doc_id] if scores[i] > 0]
        return sorted(idx, key=lambda i: scores[i], reverse=True)[:limit]

    def search(self, query: str, doc_ids: list[str], *, query_vector: np.ndarray | None = None,
               k_per_doc: int = 4) -> list[Retrieved]:
        """Seçili her belge için hibrit top-k; sonuçlar RRF puanına göre sıralı tek liste."""
        unknown = set(doc_ids) - set(self.doc_ids)
        if unknown:
            raise ValueError(f"İndekste olmayan belge: {sorted(unknown)}")
        bm25_scores = self._bm25.get_scores(tokenize(query))
        use_vectors = self.has_vectors and query_vector is not None
        results: list[Retrieved] = []
        for doc_id in doc_ids:
            candidate_k = 2 * k_per_doc
            rankings = {"bm25": self._bm25_rank(bm25_scores, doc_id, candidate_k)}
            if use_vectors:
                rankings["vektor"] = self._vector_rank(query_vector, doc_id, candidate_k)
            fused = rrf_fuse(list(rankings.values()))
            top = sorted(fused, key=fused.get, reverse=True)[:k_per_doc]
            for i in top:
                methods = tuple(name for name, ranking in rankings.items() if i in ranking)
                results.append(Retrieved(self.chunks[i], fused[i], methods))
        return sorted(results, key=lambda r: r.score, reverse=True)
