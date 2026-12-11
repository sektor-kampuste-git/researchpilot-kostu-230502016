"""Tek makale analizi (SPEC KK9, G3).

Akış:
1. 11 alanın her biri için sabit, iki dilli (TR + EN) bir hedef sorgu vardır. Sorguların gömmeleri tek
   çağrıda alınır (sorgular sabit olduğu için oturum önbelleğinde kalır; ikinci analizde gömme çağrısı yok).
2. Alanlar 3 gruba ayrılır (amaç / yöntem / sonuç). Her alan için yalnızca analiz edilen makalede ve
   kaynakça/teşekkür bölümü DIŞINDA hibrit getirme yapılır; grubun parçaları birleştirilir. Makalenin tamamı
   modele gönderilmez.
3. Her grup için 1 LLM çağrısı. Model çıktısı önce yalnızca yapı olarak okunur; ardından HER ALAN ayrı ayrı
   katı şemayla (V1 kaynak var, V4 alıntı birebir, V5a alan tutarlılığı) doğrulanır.
   Manuel testte bulundu: doğrulama grup düzeyindeyken tek alandaki tek hatalı alıntı, aynı gruptaki geçerli
   alanları da düşürüyordu. Artık yalnızca hatalı alan etkilenir; güvenlik gevşemez (doğrulanamayan değer
   asla gösterilmez).
4. Doğrulanamayan alanlar için TEK hedefli düzeltme çağrısı: yalnızca o alanlar ve yalnızca onların kendi
   getirilen parçaları, hata açıklamasıyla gönderilir. Yine geçmezse alan "doğrulanamadı" olur.
5. Atıflar sistem tarafından belge/sayfaya çözülür; sonuç PaperAnalysis olarak bağlamla doğrulanır (V2, V3, V5b).

Kullanım muhasebesi: başarısız çağrılar, düzeltme çağrıları, SDK yeniden denemeleri ve 429'lar dahil her
istek sayılır. Eksik analiz `previous` ile verilirse yalnızca eksik alanlar yeniden istenir.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from pydantic import ValidationError

from researchpilot.corpus import Corpus
from researchpilot.embeddings import EmbeddingError
from researchpilot.llm import CallUsage, LLMClient, LLMError, LLMResult
from researchpilot.qa import neutralize
from researchpilot.retrieval import Retrieved
from researchpilot.schemas import ANALYSIS_FIELDS, FieldDraft, PaperAnalysis, group_draft_model

# analysis_v3 (manuel test 5): sayıların birim/ölçek kuralı eklendi; V5c ile denetlenir.
PROMPT_VERSION = "analysis_v3"
SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.md").read_text(encoding="utf-8")
K_PER_FIELD = 3
MAX_GROUP_SOURCES = 10
LLM_CALLS_PER_ANALYSIS = 3       # düzeltme gerekmezse
MAX_LLM_CALLS_PER_ANALYSIS = 6   # her grup için en fazla 1 düzeltme (oturum sınırı ön kontrolü için)

# Her alan için getirme sorgusu: Türkçe ve İngilizce makalelerde aynı sorgu çalışsın diye iki dilli.
FIELD_QUERIES: dict[str, str] = {
    "objective": "çalışmanın amacı bu çalışmada amaçlanmaktadır aim objective purpose of this study we aim",
    "research_questions": "araştırma soruları hipotez araştırma sorusu sorusudur research questions hypothesis we investigate whether",
    "methodology": "yöntem önerilen model mimari yaklaşım method methodology proposed approach model architecture",
    "datasets": "veri seti veri kümesi veritabanı derlem örnek sayısı dataset database corpus data collection samples",
    "experimental_setup": "deney düzeni eğitim test bölme hiperparametre çapraz doğrulama experimental setup training split hyperparameters baseline",
    "metrics": "değerlendirme metrikleri doğruluk F1 kesinlik duyarlılık evaluation metrics accuracy F1 precision recall",
    "results": "deneysel sonuçlar tablo başarım elde edilen sonuçlar results table performance achieved score",
    "findings": "bulgular sonuçlar göstermektedir findings results show that we observe",
    "contributions": "katkılar bu çalışmanın katkısı literatüre katkı contributions we propose novel our contribution",
    "limitations": "sınırlılıklar kısıtlar dezavantajlar gelecek çalışmalar limitations threats to validity future work",
    "conclusion": "sonuç ve öneriler sonuç olarak conclusion in conclusion we conclude",
}
assert set(FIELD_QUERIES) == set(ANALYSIS_FIELDS)

GROUPS: tuple[tuple[str, list[str], str], ...] = (
    ("Amaç, sorular, katkılar ve sonuç", ["objective", "research_questions", "contributions", "conclusion"],
     "Makalenin amacını, araştırma sorularını, katkılarını ve sonucunu çıkar."),
    ("Yöntem, veri ve deney düzeni", ["methodology", "datasets", "experimental_setup"],
     "Makalenin yöntemini, veri setlerini ve deney düzenini çıkar."),
    ("Metrikler, sonuçlar, bulgular ve sınırlılıklar", ["metrics", "results", "findings", "limitations"],
     "Makalenin değerlendirme metriklerini, deneysel sonuçlarını, ana bulgularını ve sınırlılıklarını çıkar."),
)

# Kaynakça başlığı (makalenin ikinci yarısında ilk geçtiği yer); sonrası analiz aramasına alınmaz.
_BACKMATTER = re.compile(r"(?<![\w])(KAYNAKLAR|Kaynaklar|KAYNAKÇA|Kaynakça|REFERENCES|References|"
                         r"Bibliography|BIBLIOGRAPHY)(?![\w])")


class AnalysisError(Exception):
    """Kullanıcıya gösterilebilir analiz hatası (o ana kadarki kullanım `usage` içinde)."""

    def __init__(self, message: str, usage: CallUsage | None = None):
        super().__init__(message)
        self.usage = usage or CallUsage()


ProgressFn = Callable[[int, int, str], None]


@dataclass
class _Usage:
    requests: int = 0
    corrections: int = 0
    failed: int = 0
    rate_limited: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    providers: list[str] = field(default_factory=list)
    models: list[str] = field(default_factory=list)
    fallback_used: bool = False

    def ok(self, r: LLMResult, *, correction: bool = False) -> None:
        self.requests += r.http_requests
        self.rate_limited += r.rate_limited
        self.corrections += correction
        self.input_tokens += r.input_tokens
        self.output_tokens += r.output_tokens
        self.latency_ms += r.latency_ms
        self.fallback_used |= r.fallback_used
        if r.provider not in self.providers:
            self.providers.append(r.provider)
        if r.model not in self.models:
            self.models.append(r.model)

    def fail(self, u: CallUsage | None, *, correction: bool = False) -> None:
        u = u or CallUsage()
        self.requests += u.http_requests
        self.rate_limited += u.rate_limited
        self.corrections += correction
        self.failed += 1
        self.input_tokens += u.input_tokens
        self.output_tokens += u.output_tokens
        self.latency_ms += u.latency_ms

    def as_call_usage(self) -> CallUsage:
        return CallUsage(self.requests, self.rate_limited, self.input_tokens, self.output_tokens, self.latency_ms)


def backmatter_chunk_ids(corpus: Corpus, doc_id: str) -> set[str]:
    """Kaynakça başlığından sonraki parçalar (başlık parçanın başındaysa o parça da)."""
    doc = corpus.documents[doc_id]
    chunks = sorted((c for c in corpus.index.chunks if c.doc_id == doc_id), key=lambda c: c.order)
    for i, c in enumerate(chunks):
        if c.page < doc.page_count / 2:
            continue
        m = _BACKMATTER.search(c.text)
        if m:
            start = i if m.start() < 0.3 * len(c.text) else i + 1
            return {x.chunk_id for x in chunks[start:]}
    return set()


def _query_vectors(corpus: Corpus, warnings: list[str]) -> dict[str, np.ndarray | None]:
    if corpus.embedder is None or not corpus.index.has_vectors:
        warnings.append("Anlamsal arama kapalı; yalnızca anahtar kelime araması yapıldı.")
        return dict.fromkeys(FIELD_QUERIES)
    try:
        vectors = corpus.embedder.embed(list(FIELD_QUERIES.values()))
    except EmbeddingError:
        warnings.append("Anlamsal arama şu an kullanılamıyor; yalnızca anahtar kelime araması yapıldı.")
        return dict.fromkeys(FIELD_QUERIES)
    return dict(zip(FIELD_QUERIES, vectors))


def retrieve_field(corpus: Corpus, doc_id: str, name: str, vector: np.ndarray | None,
                   excluded: set[str]) -> list[Retrieved]:
    results = corpus.index.search(FIELD_QUERIES[name], [doc_id], query_vector=vector, k_per_doc=3 * K_PER_FIELD)
    return [r for r in results if r.chunk.chunk_id not in excluded][:K_PER_FIELD]


def merge_results(per_field: list[list[Retrieved]]) -> list[Retrieved]:
    """Alanların sonuçlarını dönüşümlü birleştir (her alan ilk parçalarını gönderebilsin), tekrarları at."""
    seen: set[str] = set()
    merged: list[Retrieved] = []
    for rank in range(K_PER_FIELD):
        for results in per_field:
            if rank < len(results) and results[rank].chunk.chunk_id not in seen:
                seen.add(results[rank].chunk.chunk_id)
                merged.append(results[rank])
    merged = merged[:MAX_GROUP_SOURCES]
    return sorted(merged, key=lambda r: (r.chunk.page, r.chunk.order))  # okuma sırası


def build_messages(title: str, instruction: str, sources: dict[str, Retrieved], note: str = "") -> list[dict]:
    blocks = [
        f'<kaynak id="{sid}" sayfa="{r.chunk.page}">\n{neutralize(r.chunk.text)}\n</kaynak>'
        for sid, r in sources.items()
    ]
    user = (f"<makale>{neutralize(title)}</makale>\n\n<kaynaklar>\n" + "\n".join(blocks) + "\n</kaynaklar>\n\n"
            f"{note}{instruction} Yalnızca yukarıdaki kaynaklara dayan; kaynaklarda olmayan alan için "
            "\"bulunamadı\" yaz.")
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]


def _short_error(err: ValidationError) -> str:
    return "; ".join(e["msg"].removeprefix("Value error, ") for e in err.errors())[:400]


def _verify_fields(raw, names: list[str], passages: dict[str, str]) -> tuple[dict[str, FieldDraft], dict[str, str]]:
    """Her alanı ayrı ayrı katı şemayla doğrula: geçenler ve (alan → hata) sözlüğü."""
    ok: dict[str, FieldDraft] = {}
    bad: dict[str, str] = {}
    for n in names:
        try:
            ok[n] = FieldDraft.model_validate(getattr(raw, n).model_dump(), context={"passages": passages})
        except ValidationError as err:
            bad[n] = _short_error(err)
    return ok, bad


def _call(llm: LLMClient, usage: _Usage, messages: list[dict], names: list[str], *, correction: bool):
    try:
        raw, result = llm.structured(messages, group_draft_model(names), context={})
    except LLMError as err:
        usage.fail(err.usage, correction=correction)
        raise
    usage.ok(result, correction=correction)
    return raw


def analyze_paper(corpus: Corpus, llm: LLMClient, doc_id: str, *, previous: PaperAnalysis | None = None,
                  on_progress: ProgressFn | None = None) -> PaperAnalysis:
    """Makaleyi analiz et. `previous` eksik bir analizse yalnızca eksik alanlar istenir ve birleştirilir."""
    if doc_id not in corpus.documents:
        raise AnalysisError("Seçilen makale artık mevcut değil; sayfayı yenileyin.")
    doc = corpus.documents[doc_id]
    warnings: list[str] = []
    usage = _Usage()
    fields: dict[str, dict] = {}
    chunk_pages: dict[str, int] = {}
    if previous is not None:  # tamamlanmış alanlar korunur (atıfları zaten doğrulanmış)
        for n, f in previous.fields.items():
            if n not in previous.incomplete_fields:
                fields[n] = f.model_dump()
                chunk_pages.update({c.chunk_id: c.page for c in f.citations})
    todo_groups = [(label, [n for n in names if n not in fields], instr) for label, names, instr in GROUPS]
    todo_groups = [g for g in todo_groups if g[1]]
    vectors = _query_vectors(corpus, warnings)
    excluded = backmatter_chunk_ids(corpus, doc_id)
    errors: list[str] = []

    for step, (label, names, instruction) in enumerate(todo_groups, start=1):
        if on_progress:
            on_progress(step, len(todo_groups), label)
        per_field = {n: retrieve_field(corpus, doc_id, n, vectors[n], excluded) for n in names}
        results = merge_results(list(per_field.values()))
        for n in names:
            fields[n] = {"status": "bulunamadı", "pages_examined": sorted({r.chunk.page for r in per_field[n]})}
        if not results:
            warnings.append(f"'{label}' için makalede eşleşen parça bulunamadı; model çağrılmadı.")
            continue
        sources = {f"K{i + 1}": r for i, r in enumerate(results)}
        passages = {sid: r.chunk.text for sid, r in sources.items()}
        try:
            raw = _call(llm, usage, build_messages(doc.title, instruction, sources), names, correction=False)
        except LLMError as err:
            errors.append(str(err))
            for n in names:
                fields[n] = {"status": "alınamadı", "pages_examined": fields[n]["pages_examined"]}
            continue
        ok, bad = _verify_fields(raw, names, passages)
        resolved = {n: (d, sources) for n, d in ok.items()}

        if bad:  # hedefli düzeltme: yalnızca hatalı alanlar ve yalnızca onların kendi parçaları
            fix_results = merge_results([per_field[n] for n in bad])
            fix_sources = {f"K{i + 1}": r for i, r in enumerate(fix_results)}
            fix_passages = {sid: r.chunk.text for sid, r in fix_sources.items()}
            problems = "\n".join(f"- {ANALYSIS_FIELDS[n]} ({n}): {e}" for n, e in bad.items())
            note = ("Önceki cevabında şu alanlar doğrulanamadı:\n" + problems + "\n"
                    "Alıntıları kaynaktan HARFİ HARFİNE kopyala (terim, kısaltma, noktalama değiştirme); "
                    "kanıt yoksa \"bulunamadı\" yaz. Yalnızca bu alanları yeniden ver.\n")
            fix_instr = "Şu alanları çıkar: " + ", ".join(ANALYSIS_FIELDS[n] for n in bad) + "."
            try:
                raw_fix = _call(llm, usage, build_messages(doc.title, fix_instr, fix_sources, note), list(bad),
                                correction=True)
                ok_fix, still_bad = _verify_fields(raw_fix, list(bad), fix_passages)
            except LLMError as err:
                ok_fix, still_bad = {}, bad
                errors.append(str(err))
            resolved.update({n: (d, fix_sources) for n, d in ok_fix.items()})
            for n in still_bad:
                fields[n] = {"status": "doğrulanamadı", "pages_examined": fields[n]["pages_examined"]}
            if still_bad:
                warnings.append("Şu alanlar için modelin verdiği alıntılar kaynakta birebir bulunamadı; uydurma "
                                "riskine karşı gösterilmiyor: " + ", ".join(ANALYSIS_FIELDS[n] for n in still_bad)
                                + ". \"Eksik alanları yeniden dene\" ile tekrar isteyebilirsiniz.")

        for n, (d, src) in resolved.items():
            used = {c.source_id for c in d.citations}
            fields[n] = {
                "status": d.status, "value": d.value,
                "pages_examined": sorted(set(fields[n]["pages_examined"]) | {src[s].chunk.page for s in used}),
                "citations": [
                    {"source_id": c.source_id, "doc_id": doc_id, "doc_title": doc.title,
                     "page": src[c.source_id].chunk.page, "chunk_id": src[c.source_id].chunk.chunk_id,
                     "quote": c.quote}
                    for c in d.citations
                ],
            }
            chunk_pages.update({src[s].chunk.chunk_id: src[s].chunk.page for s in used})

    todo_names = [n for _, names, _ in todo_groups for n in names]
    if errors and all(fields[n]["status"] in ("alınamadı", "doğrulanamadı") for n in todo_names):
        raise AnalysisError(errors[0], usage.as_call_usage())
    if errors:
        warnings.append(f"{len(errors)} model çağrısı başarısız oldu ({errors[0]}). Etkilenen alanlar \"alınamadı\" "
                        "olarak gösteriliyor; \"Eksik alanları yeniden dene\" ile yalnızca onları isteyebilirsiniz.")
    if excluded:
        warnings.append(f"Kaynakça bölümü ({len(excluded)} parça) analiz aramasına alınmadı.")
    if usage.rate_limited:
        warnings.append(f"Sağlayıcının hız sınırı nedeniyle {usage.rate_limited} kez beklenip yeniden denendi; "
                        "süre bu yüzden uzadı.")

    ctx = {"selected_doc_ids": {doc_id}, "page_counts": {doc_id: doc.page_count}, "chunk_pages": chunk_pages}
    prev = previous
    return PaperAnalysis.model_validate({
        "doc_id": doc_id, "doc_title": doc.title, "fields": fields, "warnings": warnings,
        "providers": sorted(set(usage.providers) | set(prev.providers if prev else [])),
        "models": sorted(set(usage.models) | set(prev.models if prev else [])),
        "llm_requests": usage.requests + (prev.llm_requests if prev else 0),
        "correction_calls": usage.corrections + (prev.correction_calls if prev else 0),
        "failed_calls": usage.failed + (prev.failed_calls if prev else 0),
        "rate_limited": usage.rate_limited + (prev.rate_limited if prev else 0),
        "input_tokens": usage.input_tokens + (prev.input_tokens if prev else 0),
        "output_tokens": usage.output_tokens + (prev.output_tokens if prev else 0),
        "latency_ms": usage.latency_ms + (prev.latency_ms if prev else 0),
        "fallback_used": usage.fallback_used or bool(prev and prev.fallback_used),
        "prompt_version": PROMPT_VERSION,
    }, context=ctx)
