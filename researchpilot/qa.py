"""Belgeye dayalı soru-cevap (SPEC KK3, KK4, KK5, KK6, KK15).

Akış: soru kontrolü → hibrit getirme (seçili her makaleden) → kaynak etiketli istem (K1..Kn)
→ Instructor ile QADraft (V1, V4, V5 doğrulaması, 1 düzeltme denemesi) → atıfların sistem
tarafından belge/sayfaya çözülmesi (V2, V3) → QAAnswer.

Güvenlik: kaynak metinleri ayrı bir veri bloğunda, sınırlayıcı etiketleri etkisizleştirilerek verilir
(belge içi injection'a karşı); arayüzde gösterim temizliği `security.py`'dedir. Getirme hiçbir sonuç bulmazsa model
çağrılmaz ve "yetersiz" döner (maliyet + uydurma riski).
"""
from __future__ import annotations

import re
from pathlib import Path

from researchpilot.corpus import Corpus
from researchpilot.embeddings import EmbeddingError
from researchpilot.llm import LLMClient
from researchpilot.retrieval import Retrieved
from researchpilot.schemas import QAAnswer, QADraft

PROMPT_VERSION = "qa_v2"
SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.md").read_text(encoding="utf-8")
MAX_QUESTION_CHARS = 1000
MAX_SOURCES = 12
MAX_K_PER_DOC = 8
NO_EVIDENCE = "Seçili makalelerde bu soruyu cevaplayacak kanıt bulunamadı."
_TAG = re.compile(r"</?\s*(kaynak|kaynaklar|soru)\b[^>]*>", re.IGNORECASE)


class QAInputError(ValueError):
    """Kullanıcıya gösterilebilir girdi hatası."""


def check_question(question: str) -> str:
    q = (question or "").strip()
    if not q:
        raise QAInputError("Lütfen bir soru yazın.")
    if len(q) > MAX_QUESTION_CHARS:
        raise QAInputError(f"Soru çok uzun ({len(q)} karakter); en fazla {MAX_QUESTION_CHARS} karakter.")
    return q


def neutralize(text: str) -> str:
    """Kaynak metnindeki sınırlayıcı etiketleri etkisizleştir (veri bloğundan 'kaçış' olmasın)."""
    return _TAG.sub(lambda m: m.group(0).replace("<", "‹").replace(">", "›"), text)


def retrieve(corpus: Corpus, question: str, doc_ids: list[str]) -> tuple[list[Retrieved], list[str]]:
    """Seçili her makaleden eşit pay ile getir. Gömme yoksa yalnızca BM25 (uyarıyla)."""
    warnings: list[str] = []
    query_vector = None
    if corpus.embedder is not None and corpus.index.has_vectors:
        try:
            query_vector = corpus.embedder.embed([question])[0]
        except EmbeddingError:
            warnings.append("Anlamsal arama şu an kullanılamıyor; yalnızca anahtar kelime araması yapıldı.")
    elif not corpus.index.has_vectors:
        warnings.append("Anlamsal arama kapalı; yalnızca anahtar kelime araması yapıldı.")
    # Az makale seçiliyse makale başına daha çok parça (1→8, 2→6, 3→4, 6→2); toplam ≤ MAX_SOURCES.
    # Canlı denemede tek makalede k=4, cevabı içeren parçayı (5. sıra) dışarıda bıraktı. Faz 4'te eval ile ayarlanacak.
    k_per_doc = max(2, min(MAX_K_PER_DOC, MAX_SOURCES // len(doc_ids)))
    return corpus.index.search(question, doc_ids, query_vector=query_vector, k_per_doc=k_per_doc), warnings


def build_messages(question: str, sources: dict[str, Retrieved], titles: dict[str, str]) -> list[dict]:
    blocks = [
        f'<kaynak id="{sid}" makale="{neutralize(titles[r.chunk.doc_id])}" sayfa="{r.chunk.page}">\n'
        f"{neutralize(r.chunk.text)}\n</kaynak>"
        for sid, r in sources.items()
    ]
    user = ("<kaynaklar>\n" + "\n".join(blocks) + "\n</kaynaklar>\n\n"
            f"<soru>\n{neutralize(question)}\n</soru>\n\n"
            "Yalnızca yukarıdaki kaynaklara dayanarak cevap ver.")
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]


def answer_question(corpus: Corpus, llm: LLMClient, question: str, doc_ids: list[str]) -> QAAnswer:
    q = check_question(question)
    if not doc_ids:
        raise QAInputError("En az bir makale seçin.")
    unknown = [d for d in doc_ids if d not in corpus.documents]
    if unknown:
        raise QAInputError("Seçilen makalelerden biri artık mevcut değil; sayfayı yenileyin.")

    results, warnings = retrieve(corpus, q, doc_ids)
    if not results:
        return QAAnswer(question=q, answer=NO_EVIDENCE, evidence_status="yetersiz", citations=[],
                        warnings=warnings + ["Sorguyla eşleşen bir parça bulunamadı; model çağrılmadı."])

    sources = {f"K{i + 1}": r for i, r in enumerate(results)}
    titles = {d: corpus.documents[d].title for d in doc_ids}
    draft, usage = llm.structured(
        build_messages(q, sources, titles), QADraft,
        context={"passages": {sid: r.chunk.text for sid, r in sources.items()}},
    )

    ctx = {
        "selected_doc_ids": set(doc_ids),
        "page_counts": {d: corpus.documents[d].page_count for d in doc_ids},
        "chunk_pages": {r.chunk.chunk_id: r.chunk.page for r in results},
    }
    citations = [
        {"source_id": c.source_id, "doc_id": sources[c.source_id].chunk.doc_id,
         "doc_title": titles[sources[c.source_id].chunk.doc_id], "page": sources[c.source_id].chunk.page,
         "chunk_id": sources[c.source_id].chunk.chunk_id, "quote": c.quote}
        for c in draft.citations
    ]
    # Sonuç tek seferde ve bağlamla doğrulanır: V2 (sayfa) ve V3 (seçili belge) son çıktıda da garanti.
    return QAAnswer.model_validate({
        "question": q, "answer": draft.answer, "evidence_status": draft.evidence_status, "citations": citations,
        "interpretation": draft.interpretation, "warnings": warnings,
        "provider": usage.provider, "model": usage.model, "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens, "latency_ms": usage.latency_ms, "fallback_used": usage.fallback_used,
        "http_requests": usage.http_requests,
        "retrieved": [{"chunk_id": r.chunk.chunk_id, "doc_id": r.chunk.doc_id, "page": r.chunk.page}
                      for r in sources.values()],
    }, context=ctx)
