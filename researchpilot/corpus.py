"""Derlem yükleme ve oturum indeksinin kurulması.

- Örnek derlem `data/corpus/manifest.json`'dan okunur; başlıklar künyeden gelir, SHA-256 doğrulanır
  (dosya değişmişse yüklenmez).
- `build_corpus`: belgeleri parçalar, gömmeleri hesaplar ve hibrit indeksi kurar. Gömme hizmeti
  çalışmazsa yalnızca BM25 ile devam eder ve bunu uyarı olarak döndürür.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from researchpilot.chunking import chunk_document
from researchpilot.embeddings import Embedder, EmbeddingError
from researchpilot.ingest import Document, load_pdf
from researchpilot.retrieval import HybridIndex

CORPUS_DIR = Path(__file__).resolve().parent.parent / "data" / "corpus"
MANIFEST = CORPUS_DIR / "manifest.json"
EMBED_CACHE = CORPUS_DIR / "gomme_onbellek.npz"
CHUNK_CHARS = 900
CHUNK_OVERLAP = 150


@dataclass(frozen=True)
class Corpus:
    """Bir oturumun seçilebilir belgeleri ve indeksi."""

    documents: dict[str, Document]
    index: HybridIndex
    embedder: Embedder | None = None
    warnings: tuple[str, ...] = field(default_factory=tuple)


def load_sample_documents(*, max_mb: int, max_pages: int, corpus_dir: Path = CORPUS_DIR) -> list[Document]:
    manifest = json.loads((corpus_dir / "manifest.json").read_text(encoding="utf-8"))
    docs = []
    for entry in manifest["belgeler"]:
        data = (corpus_dir / entry["dosya"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError(f"{entry['dosya']} künyedeki SHA-256 ile eşleşmiyor; dosya değişmiş.")
        docs.append(load_pdf(data, entry["dosya"], max_mb=max_mb, max_pages=max_pages,
                             title=entry["baslik"], source="örnek"))
    return docs


def build_corpus(documents: list[Document], embedder: Embedder | None) -> Corpus:
    if not documents:
        raise ValueError("Derlemde belge yok.")
    chunks = [c for d in documents for c in chunk_document(d, CHUNK_CHARS, CHUNK_OVERLAP)]
    vectors, warnings = None, []
    if embedder is not None:
        try:
            vectors = embedder.embed([c.text for c in chunks])
        except EmbeddingError as exc:
            warnings.append(f"{exc} Anlamsal arama kapalı; yalnızca anahtar kelime araması kullanılacak.")
            embedder = None
    index = HybridIndex(chunks, vectors, embedder.model_tag if embedder else None)
    return Corpus({d.doc_id: d for d in documents}, index, embedder, tuple(warnings))
