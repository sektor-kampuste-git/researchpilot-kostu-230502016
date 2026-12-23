"""Çoklu makale karşılaştırması (SPEC KK10, KK11, G4).

Akış:
1. Seçilen 2–4 makalenin tek makale analizleri kullanılır (oturum önbelleğinden; eksikse önce üretilir).
2. Karşılaştırma tablosu MODELSİZ kurulur: her satır (amaç, yöntem, veri setleri, ...) her makalenin analiz
   alanından gelir; değerler zaten alan düzeyinde alıntıyla doğrulanmıştır (V6: her makale her satırda).
3. Kural tabanlı uyarılar (model yok): eksik veri seti/metrik/sonuç bilgisi, ortak metrik olmaması, gösterilen
   sayısal değerlerin farklı metriklerden olması.
4. 1 model çağrısı: karşılaştırılabilirlik uyarıları, makalelerin kendi sonuç parçalarından birebir alıntılı
   sayısal değerler ve tarafsız kısa özet. Her öğe ayrı ayrı doğrulanır (V6, V7, V8); hatalı öğe atılır ve
   kullanıcıya kaç öğenin atıldığı söylenir. Model çağrısı başarısız olsa da tablo ve kural uyarıları gösterilir.

Sistem hangi makalenin "daha iyi" olduğuna hüküm vermez (V8).
"""
from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

from pydantic import ValidationError

from researchpilot.analysis import AnalysisError, analyze_paper
from researchpilot.corpus import Corpus
from researchpilot.llm import CallUsage, LLMClient, LLMError
from researchpilot.qa import neutralize
from researchpilot.retrieval import tr_lower
from researchpilot.schemas import (COMPARISON_DIMENSIONS, MAX_COMPARE, MIN_COMPARE, ComparabilityWarning,
                                   METRIC_PATTERNS, Comparison, ComparisonDraftRaw, ComparisonRow, MetricValue,
                                   PaperAnalysis, WarningsOnlyRaw, check_no_superiority, check_percent_numbers,
                                   quote_in_passage)

# compare_v2 (manuel test 4, K1): Groq gpt-oss-120b 3 makalede çıktı token sınırında kesildi. Daha kısa istem
# (alan metni kırpılır, makale başına 2 kaynak parça) ve daha küçük çıktı (≤3 değer/makale, ≤160 karakter alıntı,
# birim alanı yok). Yine kesilirse tek küçültülmüş yeniden deneme: yalnızca uyarılar ve özet.
PROMPT_VERSION = "compare_v2"
SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / f"{PROMPT_VERSION}.md").read_text(encoding="utf-8")
MAX_PASSAGES_PER_PAPER = 2
MAX_FIELD_CHARS = 400
MAX_METRICS_PER_PAPER = 3
_PROMPT_FIELDS = ("objective", "datasets", "experimental_setup", "metrics", "results")
_ASPECTS = {"veri seti", "metrik", "deney düzeni", "görev/alan", "eksik bilgi", "diğer"}
MODEL_FAILED_NOTE = "Model uyarıları alınamadı"
_REDUCED_NOTE = ("\n\nÖNEMLİ: Önceki deneme çıktı sınırına sığmadı. Bu kez YALNIZCA 'warnings' (en fazla 4, kısa) ve "
                 "'overview' (en fazla 2 cümle) üret; sayısal sonuç çıkarma.")

ProgressFn = Callable[[int, int, str], None]


class CompareError(Exception):
    """Kullanıcıya gösterilebilir karşılaştırma hatası (o ana kadarki kullanım `usage` içinde)."""

    def __init__(self, message: str, usage: CallUsage | None = None,
                 analyses: dict[str, PaperAnalysis] | None = None):
        super().__init__(message)
        self.usage = usage or CallUsage()
        # Başarısızlıktan önce tamamlanan analizler: arayüz önbelleğe alır, yeniden denemede tekrar istenmez (K3).
        self.analyses = analyses or {}


def metric_names(analysis: PaperAnalysis) -> set[str]:
    text = tr_lower(" ".join(analysis.fields[f].value or "" for f in ("metrics", "results")))
    return {name for name, pat in METRIC_PATTERNS.items() if re.search(pat, text)}


def rule_warnings(analyses: dict[str, PaperAnalysis], labels: dict[str, str]) -> list[dict]:
    out: list[dict] = []
    for dim, aspect in (("datasets", "veri seti"), ("metrics", "metrik"), ("results", "eksik bilgi")):
        missing = [labels[d] for d, a in analyses.items() if a.fields[dim].status != "bulundu"]
        if missing:
            out.append({"aspect": "eksik bilgi", "papers": missing, "source": "kural",
                        "text": f"{', '.join(missing)} için '{COMPARISON_DIMENSIONS[dim]}' bilgisi analizde "
                                "bulunamadı veya doğrulanamadı; bu boyutta karşılaştırma eksik kalır."})
    found = {labels[d]: metric_names(a) for d, a in analyses.items() if a.fields["metrics"].status == "bulundu"}
    if len(found) >= 2 and all(found.values()) and not set.intersection(*found.values()):
        detail = "; ".join(f"{k}: {', '.join(sorted(v))}" for k, v in found.items())
        out.append({"aspect": "metrik", "papers": list(found), "source": "kural",
                    "text": f"Makaleler ortak bir değerlendirme metriği raporlamıyor ({detail}). Sayısal sonuçlar "
                            "doğrudan karşılaştırılamaz."})
    return out


def value_metrics(metric: str) -> set[str]:
    """Gösterilen bir değerin metrik adı → bilinen metrik(ler); tanınmıyorsa adın kendisi."""
    text = tr_lower(metric)
    ap = METRIC_PATTERNS["AP"]
    rest = re.sub(ap, " ", text)              # "average precision", Kesinlik (precision) sayılmasın
    names = {n for n, pat in METRIC_PATTERNS.items() if n != "AP" and re.search(pat, rest)}
    return names | ({"AP"} if re.search(ap, text) else set()) or {metric.strip()}


def shown_metric_warning(metrics: list[MetricValue]) -> dict | None:
    """Makalelerin ortak metriği olsa bile GÖSTERİLEN sayılar farklı metriklerden olabilir (ör. F1 ve doğruluk)."""
    found: dict[str, set[str]] = {}
    for m in metrics:
        found.setdefault(m.paper, set()).update(value_metrics(m.metric))
    if len(found) < 2 or len({frozenset(v) for v in found.values()}) == 1:
        return None
    detail = "; ".join(f"{k}: {', '.join(sorted(found[k]))}" for k in sorted(found))
    return {"aspect": "metrik", "papers": sorted(found), "source": "kural",
            "text": f"Gösterilen sayısal değerler aynı metriklerden oluşmuyor ({detail}). Farklı metriklerin sayıları "
                    "birbiriyle karşılaştırılamaz."}


def paper_passages(corpus: Corpus, analysis: PaperAnalysis) -> list[tuple[str, int]]:
    """Makalenin sonuç ve metrik alanlarında atıf yapılan parçalar (metin, sayfa)."""
    by_id = {c.chunk_id: c for c in corpus.index.chunks}
    seen: list[str] = []
    for f in ("results", "metrics"):
        for c in analysis.fields[f].citations:
            if c.chunk_id in by_id and c.chunk_id not in seen:
                seen.append(c.chunk_id)
    return [(by_id[i].text, by_id[i].page) for i in seen[:MAX_PASSAGES_PER_PAPER]]


def _clip(text: str, limit: int = MAX_FIELD_CHARS) -> str:
    return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + " …"


def build_messages(analyses: dict[str, PaperAnalysis], labels: dict[str, str],
                   passages: dict[str, list[tuple[str, int]]], *, reduced: bool = False) -> list[dict]:
    papers, sources = [], []
    for doc_id, a in analyses.items():
        lab = labels[doc_id]
        fields = "\n".join(
            f'  <alan ad="{COMPARISON_DIMENSIONS.get(f, f)}">{neutralize(_clip(a.fields[f].value or "BULUNAMADI"))}</alan>'
            for f in _PROMPT_FIELDS)
        papers.append(f'<makale etiket="{lab}" baslik="{neutralize(a.doc_title)}">\n{fields}\n</makale>')
        for text, page in ([] if reduced else passages[lab]):
            sources.append(f'<kaynak makale="{lab}" sayfa="{page}">\n{neutralize(text)}\n</kaynak>')
    user = ("<makaleler>\n" + "\n".join(papers) + "\n</makaleler>\n\n<kaynaklar>\n" + "\n".join(sources)
            + "\n</kaynaklar>\n\nBu makalelerin karşılaştırılabilirlik uyarılarını, kaynaklardaki sayısal sonuçları "
            "ve tarafsız kısa özeti çıkar. Hangi makalenin daha iyi olduğuna hüküm verme."
            + (_REDUCED_NOTE if reduced else ""))
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]


def _validated_items(raw: ComparisonDraftRaw | WarningsOnlyRaw, label_set: set[str], pp: dict[str, list[str]],
                     evidence: list[str] | None = None):
    """`evidence`: seçili makalelerin tüm parça metinleri; serbest metindeki yüzde sayıları burada yüzde olarak
    geçmeli (V5c: '.92' → '%92' gibi ölçek dönüşümü kabul edilmez)."""
    evidence = evidence or []
    ctx = {"labels": label_set, "paper_passages": pp}
    warnings, metrics, dropped = [], [], 0
    for w in raw.warnings:
        aspect = w.aspect.strip().lower()
        try:
            check_percent_numbers(w.text, evidence)
            warnings.append(ComparabilityWarning.model_validate(
                {"aspect": aspect if aspect in _ASPECTS else "diğer", "text": w.text, "papers": w.papers,
                 "source": "model"}, context=ctx))
        except (ValidationError, ValueError):
            dropped += 1
    per_paper: dict[str, int] = {}
    for m in getattr(raw, "metric_values", []):
        if per_paper.get(m.paper, 0) >= MAX_METRICS_PER_PAPER:
            continue  # istem sınırını aşan fazlalık gösterilmez (doğrulama hatası sayılmaz)
        try:
            # Birim modelden alınmaz, kaynaktaki yazımdan belirlenir (K6); doğrulayıcı tutarlılığı yeniden denetler.
            mv = MetricValue.model_validate(m.model_dump(), context=ctx)
        except ValidationError:
            dropped += 1
        else:
            metrics.append(mv)
            per_paper[m.paper] = per_paper.get(m.paper, 0) + 1
    overview = raw.overview
    if overview:
        try:
            check_no_superiority(overview)
            check_percent_numbers(overview, evidence)
        except ValueError:
            overview, dropped = None, dropped + 1
    return warnings, metrics, overview, dropped


def compare_papers(corpus: Corpus, llm: LLMClient, doc_ids: list[str], analyses: dict[str, PaperAnalysis],
                   *, on_progress: ProgressFn | None = None) -> tuple[Comparison, dict[str, PaperAnalysis]]:
    """Karşılaştırma + bu çağrıda yeni üretilen analizler (önbelleğe alınabilsin diye)."""
    if not MIN_COMPARE <= len(doc_ids) <= MAX_COMPARE:
        raise CompareError(f"Karşılaştırma için {MIN_COMPARE}–{MAX_COMPARE} makale seçin.")
    if len(set(doc_ids)) != len(doc_ids):
        raise CompareError("Aynı makale birden fazla kez seçilmiş.")
    if any(d not in corpus.documents for d in doc_ids):
        raise CompareError("Seçilen makalelerden biri artık mevcut değil; sayfayı yenileyin.")

    labels = {d: f"M{i + 1}" for i, d in enumerate(doc_ids)}
    missing = [d for d in doc_ids if d not in analyses]
    total = len(missing) + 1
    new: dict[str, PaperAnalysis] = {}
    req = fail = rl = tin = tout = ms = 0
    providers: list[str] = []
    models: list[str] = []
    fallback = False
    for step, d in enumerate(missing, start=1):
        if on_progress:
            on_progress(step, total, f"{labels[d]} analiz ediliyor: {corpus.documents[d].title[:60]}")
        try:
            a = analyze_paper(corpus, llm, d)
        except AnalysisError as err:
            u = err.usage
            raise CompareError(f"{labels[d]} analiz edilemedi: {err}",
                               CallUsage(req + u.http_requests, rl + u.rate_limited, tin + u.input_tokens,
                                         tout + u.output_tokens, ms + u.latency_ms), analyses=new) from None
        new[d] = a
        req, fail, rl = req + a.llm_requests, fail + a.failed_calls, rl + a.rate_limited
        tin, tout, ms = tin + a.input_tokens, tout + a.output_tokens, ms + a.latency_ms
        providers += [p for p in a.providers if p not in providers]
        models += [m for m in a.models if m not in models]
        fallback |= a.fallback_used
    all_an = {d: analyses.get(d) or new[d] for d in doc_ids}

    notes: list[str] = []
    incomplete = [labels[d] for d, a in all_an.items() if not a.complete]
    if incomplete:
        notes.append(f"{', '.join(incomplete)} analizinde doğrulanamayan/alınamayan alanlar var; tabloda öyle "
                     "gösteriliyor. Analiz sekmesinden eksik alanları yeniden deneyebilirsiniz.")
    warnings = [ComparabilityWarning.model_validate(w, context={"labels": set(labels.values())})
                for w in rule_warnings(all_an, labels)]

    if on_progress:
        on_progress(total, total, "Karşılaştırılabilirlik uyarıları hazırlanıyor")
    passages = {labels[d]: paper_passages(corpus, a) for d, a in all_an.items()}
    pp = {lab: [t for t, _ in ps] for lab, ps in passages.items()}
    metrics: list[MetricValue] = []
    overview = None
    def add_usage(u: CallUsage, failed: bool) -> None:
        nonlocal req, fail, rl, tin, tout, ms
        req, fail, rl = req + u.http_requests, fail + int(failed), rl + u.rate_limited
        tin, tout, ms = tin + u.input_tokens, tout + u.output_tokens, ms + u.latency_ms

    raw = result = None
    try:
        raw, result = llm.structured(build_messages(all_an, labels, passages), ComparisonDraftRaw, context={})
    except LLMError as err:
        add_usage(err.usage or CallUsage(), True)
        if err.kind == "length":
            # Kontrollü, tek yeniden deneme: kaynak parçalar ve sayısal sonuçlar olmadan (daha küçük girdi/çıktı).
            try:
                raw, result = llm.structured(build_messages(all_an, labels, passages, reduced=True),
                                             WarningsOnlyRaw, context={})
            except LLMError as err2:
                add_usage(err2.usage or CallUsage(), True)
                notes.append(f"{MODEL_FAILED_NOTE} ({err2}). Tablo ve kural tabanlı uyarılar gösteriliyor.")
            else:
                notes.append("İlk model cevabı çıktı token sınırına sığmadı; küçültülmüş tek bir yeniden denemeyle "
                             "yalnızca uyarılar ve özet alındı. Sayısal sonuçlar bu karşılaştırmada gösterilmiyor.")
        else:
            notes.append(f"{MODEL_FAILED_NOTE} ({err}). Tablo ve kural tabanlı uyarılar gösteriliyor.")
    if result is not None:
        add_usage(CallUsage(result.http_requests, result.rate_limited, result.input_tokens, result.output_tokens,
                            result.latency_ms), False)
        providers += [result.provider] if result.provider not in providers else []
        models += [result.model] if result.model not in models else []
        fallback |= result.fallback_used
        evidence = [c.text for c in corpus.index.chunks if c.doc_id in all_an]
        m_warn, metrics, overview, dropped = _validated_items(raw, set(labels.values()), pp, evidence)
        shown = shown_metric_warning(metrics)
        if shown and not any(w.aspect == "metrik" for w in warnings):   # "ortak metrik yok" uyarısı varsa yineleme
            warnings.append(ComparabilityWarning.model_validate(shown, context={"labels": set(labels.values())}))
        warnings += m_warn
        if dropped:
            notes.append(f"Modelin {dropped} öğesi doğrulamayı geçemediği için gösterilmiyor (makalede birebir "
                         "bulunamayan alıntı/sayı/metrik adı, kaynakla tutarsız yüzde ya da üstünlük ifadesi).")
    if rl:
        notes.append(f"Sağlayıcının hız sınırı nedeniyle {rl} kez beklenip yeniden denendi.")

    metric_pages = {}
    for i, mv in enumerate(metrics):
        metric_pages[i] = sorted({pg for t, pg in passages[mv.paper] if quote_in_passage(mv.quote, t)})
    rows = [ComparisonRow(dimension=dim, label=label, cells={d: all_an[d].fields[dim] for d in doc_ids})
            for dim, label in COMPARISON_DIMENSIONS.items()]
    comparison = Comparison.model_validate({
        "doc_ids": doc_ids, "labels": labels, "titles": {d: corpus.documents[d].title for d in doc_ids},
        "rows": rows, "warnings": warnings, "metric_values": metrics, "metric_pages": metric_pages,
        "overview": overview, "notes": notes, "providers": providers, "models": models, "llm_requests": req,
        "failed_calls": fail, "rate_limited": rl, "input_tokens": tin, "output_tokens": tout, "latency_ms": ms,
        "fallback_used": fallback, "prompt_version": PROMPT_VERSION,
    }, context={"labels": set(labels.values()), "paper_passages": pp})
    return comparison, new
