"""ResearchPilot otomatik değerlendirme koşucusu (EVAL_PLAN §5–§11).

Kullanım (proje kökünden):
    .venv\\Scripts\\python.exe -m eval.calistir --kuru
    .venv\\Scripts\\python.exe -m eval.calistir --saglayici gemini --max-istek 120
    .venv\\Scripts\\python.exe -m eval.calistir --saglayici groq --bekleme-sn 8 --kategori soru_cevap
    .venv\\Scripts\\python.exe -m eval.calistir --bm25 --kategori getirme      (tamamen ağsız)

İlkeler:
- Tek süreçte tek sağlayıcı çalışır; otomatik yedek (fallback) KAPALIDIR. Gemini ve Groq sonuçları
  ayrı dosyalara yazılır ve analiz önbelleği sağlayıcı anahtarıyla ayrılır (Gemini analizi Groq
  çalıştırmasında asla kullanılmaz).
- Gömme sağlayıcısı üretimden bağımsızdır (EMBED_*); iki sağlayıcı aynı getirmeyle karşılaştırılır.
  Disk gömme önbelleği eval sırasında DEĞİŞTİRİLMEZ (sorgu gömmeleri yalnızca bellekte).
- Hiçbir vaka sessizce düşmez: her vaka tam olarak bir durum alır (puanlama.DURUMLAR); başarı
  oranının paydası seçilen vaka sayısıdır.
- `--kuru`: yalnızca plan ve tahmin; hiçbir istemci kurulmaz, hiçbir API çağrısı yapılmaz.
- Sonuç dosyası API anahtarı, istem metni, ham hata gövdesi veya kişisel veri içermez (temizleyici).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from functools import lru_cache
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from eval import puanlama
from researchpilot import analysis as analysis_mod
from researchpilot import compare as compare_mod
from researchpilot import qa as qa_mod
from researchpilot.chunking import chunk_document
from researchpilot.config import ConfigError, ProviderConfig, Settings, load_settings
from researchpilot.corpus import (CHUNK_CHARS, CHUNK_OVERLAP, EMBED_CACHE, Corpus, build_corpus,
                                  load_sample_documents)
from researchpilot.embeddings import Embedder, EmbeddingError, cache_key
from researchpilot.ingest import Document, IngestError, Page, load_pdf
from researchpilot.llm import CallUsage, LLMClient, LLMError
from researchpilot.schemas import COMPARISON_DIMENSIONS

ROOT = Path(__file__).resolve().parent.parent
SONUC_DIR = ROOT / "eval" / "sonuclar"
KATEGORILER = ("soru_cevap", "zorlayici", "analiz", "karsilastirma", "getirme")
# Çalıştırma sırası: ağsız/ucuz olanlar önce; analizler karşılaştırmadan önce (önbellek yeniden kullanımı).
SIRA = {"getirme": 0, "zorlayici": 1, "soru_cevap": 2, "analiz": 3, "karsilastirma": 4}
SAGLAYICI_IPUCU = {"gemini": ("gemini", "googleapis"), "groq": ("groq",)}


@lru_cache(maxsize=1)
def sample_documents() -> tuple[Document, ...]:
    """Örnek derlem (yerel okuma + SHA-256 doğrulaması). Belgeler değişmez nesnelerdir; süreç içinde bir kez okunur."""
    return tuple(load_sample_documents(max_mb=20, max_pages=60))


class EvalAbort(Exception):
    """Çalıştırma başlamadan durdurulması gereken durum (mesaj kullanıcıya gösterilir, anahtar içermez)."""


# ---------------------------------------------------------------- LLM sarmalayıcı

class EvalLLM:
    """LLMClient'ı saran sayaç: istek bütçesi (--max-istek), istekler arası bekleme (--bekleme-sn),
    hata türü kaydı. Uygulama modülleri yalnızca `structured()` kullandığı için arayüz yeterlidir."""

    def __init__(self, inner: Any, *, max_istek: int | None, bekleme_sn: float,
                 sleep: Callable[[float], None] = time.sleep):
        self.inner = inner
        self.max_istek = max_istek
        self.bekleme_sn = bekleme_sn
        self.sleep = sleep
        self.http_requests = 0
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self.latency_ms = 0
        self.errors: list[str] = []
        self.budget_hit = False
        # İlk kota/hız sınırı (429) ya da gömme hatasından sonra hiçbir istek gönderilmez (kontrolsüz yeniden
        # deneme yok). Aynı vakanın sonraki çağrıları ve sonraki vakalar durur; sebep kaydedilir.
        self.stop_reason: str | None = None

    def _before(self) -> None:
        if self.stop_reason:
            raise LLMError(f"Eval durduruldu ({self.stop_reason}); istek gönderilmedi.", kind="quota",
                           usage=CallUsage())
        if self.max_istek is not None and self.http_requests >= self.max_istek:
            self.budget_hit = True
            raise LLMError("Eval istek bütçesi (--max-istek) doldu; istek gönderilmedi.", kind="quota",
                           usage=CallUsage())
        if self.calls and self.bekleme_sn > 0:
            self.sleep(self.bekleme_sn)
        self.calls += 1

    def _account(self, u: CallUsage | None, *, http: int | None = None) -> None:
        u = u or CallUsage()
        self.http_requests += u.http_requests if http is None else http
        self.input_tokens += u.input_tokens
        self.output_tokens += u.output_tokens
        self.latency_ms += u.latency_ms

    def structured(self, *args, **kwargs):
        self._before()
        try:
            parsed, res = self.inner.structured(*args, **kwargs)
        except LLMError as err:
            self.errors.append(err.kind)
            self._account(err.usage)
            if err.kind in ("rate_limit", "quota"):
                self.stop_reason = f"sağlayıcı kota/hız sınırı ({err.kind})"
            raise
        self._account(CallUsage(res.http_requests, res.rate_limited, res.input_tokens, res.output_tokens,
                                res.latency_ms))
        return parsed, res

    def snapshot(self) -> dict:
        return {"http": self.http_requests, "girdi": self.input_tokens, "cikti": self.output_tokens,
                "ms": self.latency_ms, "hata": len(self.errors)}


# ---------------------------------------------------------------- yapılandırma

def select_provider(settings: Settings, name: str) -> ProviderConfig:
    """'gemini' / 'groq' adını birincil veya ikincil yapılandırmayla eşleştir (ad veya base_url ana makinesi)."""
    hints = SAGLAYICI_IPUCU[name]
    for cfg in (settings.primary, settings.fallback):
        if cfg is None:
            continue
        hay = f"{cfg.name} {urlparse(cfg.base_url).hostname or ''}".lower()
        if any(h in hay for h in hints):
            return cfg
    raise EvalAbort(f"'{name}' sağlayıcısı .env içindeki LLM_* veya LLM_FALLBACK_* yapılandırmasında bulunamadı.")


def provider_info(cfg: ProviderConfig) -> dict:
    """Sonuca yazılabilecek sağlayıcı bilgisi (anahtar YOK)."""
    return {"ad": cfg.name, "host": urlparse(cfg.base_url).hostname, "model": cfg.model,
            "reasoning_effort": cfg.reasoning_effort}


def embed_cache_status(model: str, dims: int | None, documents: list[Document]) -> dict:
    """Disk gömme önbelleği bu gömme modeli/boyutu için tüm parçaları içeriyor mu? (yerel okuma, ağ yok)"""
    keys_file = EMBED_CACHE.with_suffix(".keys.json")
    keys = set(json.loads(keys_file.read_text(encoding="utf-8"))) if keys_file.exists() else set()
    chunks = [c for d in documents for c in chunk_document(d, CHUNK_CHARS, CHUNK_OVERLAP)]
    missing = sum(1 for c in chunks if cache_key(model, dims, c.text) not in keys)
    return {"model": model, "boyut": dims, "parca": len(chunks), "eksik": missing, "uyumlu": missing == 0}


def analysis_cache_key(cfg: ProviderConfig, doc: Document, embed_tag: str | None) -> str:
    """Analiz önbelleği anahtarı (EVAL_PLAN §6): sağlayıcı, model, istem sürümü, belge, parça ve gömme ayarları."""
    parts = [cfg.name, urlparse(cfg.base_url).hostname or "", cfg.model, cfg.reasoning_effort or "",
             analysis_mod.PROMPT_VERSION, doc.doc_id, doc.sha256, str(CHUNK_CHARS), str(CHUNK_OVERLAP),
             embed_tag or "bm25", str(analysis_mod.K_PER_FIELD)]
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- çıktı dönüştürücüler

def _cits(citations, code_of: Mapping[str, str]) -> list[dict]:
    # parca_id: atfın özgün parçası (hakem kaynak metnini derlemden birebir kurar; metin dosyaya yazılmaz)
    return [{"makale": code_of.get(c.doc_id, c.doc_id), "sayfa": c.page, "alinti": c.quote, "parca_id": c.chunk_id}
            for c in citations]


def qa_output(ans, code_of) -> dict:
    text = ans.answer + ("\n" + ans.interpretation if ans.interpretation else "")
    return {"tur": "qa", "cevap": text, "kanit_durumu": ans.evidence_status, "atiflar": _cits(ans.citations, code_of),
            "uyarilar": list(ans.warnings),
            # modelin gördüğü bağlam (kimlik + sayfa; metin derlemden yeniden kurulur) — hakem için (§16.3)
            "getirilen": [{"makale": code_of.get(r["doc_id"], r["doc_id"]), "sayfa": r["page"], "parca_id": r["chunk_id"]}
                          for r in ans.retrieved]}


def analysis_output(an, code_of) -> dict:
    return {"tur": "analiz", "alanlar": {
        n: {"durum": f.status, "deger": f.value, "atiflar": _cits(f.citations, code_of)} for n, f in an.fields.items()},
        "uyarilar": list(an.warnings)}


def comparison_output(cmp, code_of) -> dict:
    label_to_code = {lab: code_of.get(d, d) for d, lab in cmp.labels.items()}
    model_failed = any(compare_mod.MODEL_FAILED_NOTE in n for n in cmp.notes)
    reduced = any("küçültülmüş" in n for n in cmp.notes)
    return {
        "tur": "karsilastirma",
        "tamamlandi": not model_failed,
        "satirlar_tam": all(set(r.cells) == set(cmp.doc_ids) for r in cmp.rows)
        and {r.dimension for r in cmp.rows} == set(COMPARISON_DIMENSIONS),
        "uyarilar": [{"tur": w.aspect, "metin": w.text, "kaynak": w.source,
                      "makaleler": [label_to_code.get(p, p) for p in w.papers]} for w in cmp.warnings],
        "ozet": cmp.overview,
        "metrikler": [{"makale": label_to_code.get(m.paper, m.paper), "metrik": m.metric, "deger": m.value,
                       "birim": m.unit, "kosul": m.setting, "alinti": m.quote} for m in cmp.metric_values],
        "kucultulmus": reduced,
        "notlar": list(cmp.notes),
    }


# ---------------------------------------------------------------- bağlam

@dataclass
class Ortam:
    """Bir çalıştırmanın ortak durumu."""

    data: dict
    docs: dict[str, Document]              # makale kodu → belge
    corpus: Corpus | None = None
    llm: EvalLLM | None = None
    provider: ProviderConfig | None = None
    embedder: Embedder | None = None
    embed_tag: str | None = None
    analyses: dict[str, Any] = field(default_factory=dict)   # önbellek anahtarı → PaperAnalysis
    analysis_owner: dict[str, str] = field(default_factory=dict)  # önbellek anahtarı → üreten vaka

    @property
    def code_of(self) -> dict[str, str]:
        return {d.doc_id: code for code, d in self.docs.items()}

    embed_failures: int = 0

    def embed_calls(self) -> int:
        return self.embedder.api_calls if self.embedder else 0


def guard_embedder(env: "Ortam") -> None:
    """Gömme hatasını say ve koşuyu durdur. Uygulama gömme hatasında BM25'e düşer; eval bunu sessizce
    hibrit sonuç gibi puanlamaz ve aynı hatayı sonraki vakalarda tekrar denemez."""
    inner = env.embedder.embed

    def embed(texts):
        if env.llm and env.llm.stop_reason:
            raise EmbeddingError("Eval durduruldu; gömme isteği gönderilmedi.")
        try:
            return inner(texts)
        except EmbeddingError:
            env.embed_failures += 1
            if env.llm and not env.llm.stop_reason:
                env.llm.stop_reason = "gömme hatası"
            raise
    env.embedder.embed = embed


def synthetic_corpus(spec: dict, embedder: Embedder | None) -> tuple[Corpus, Document]:
    """ZR09 belgesi bellekte kurulur; diske yazılmaz, disk gömme önbelleğine eklenmez."""
    text = "\n".join(spec["sayfalar"])
    doc = Document(doc_id="doc-sentetik" + hashlib.sha256(text.encode()).hexdigest()[:6], title=spec["baslik"],
                   filename="sentetik.pdf", pages=tuple(Page(i + 1, t) for i, t in enumerate(spec["sayfalar"])),
                   lang="tr", sha256=hashlib.sha256(text.encode()).hexdigest(), source="sentetik")
    return build_corpus([doc], embedder), doc


# ---------------------------------------------------------------- vaka çalıştırma

def run_case(vaka: dict, env: Ortam) -> tuple[dict, dict]:
    """Vakayı çalıştır; (çıktı sözlüğü, ek kayıt) döndürür. Hatalar çağırana yükselir."""
    kind = vaka["calistirma"]["fonksiyon"]
    extra: dict = {}
    code_of = env.code_of
    if kind == "load_pdf":
        rows = []
        for g in vaka["girdiler"]:
            try:
                load_pdf(g["icerik"].encode("utf-8"), g["dosya_adi"], max_mb=20, max_pages=60)
                rows.append({"dosya": g["dosya_adi"], "reddedildi": False, "mesaj": None})
            except IngestError as exc:
                rows.append({"dosya": g["dosya_adi"], "reddedildi": True, "mesaj": str(exc)})
        return {"tur": "yukleme", "sonuclar": rows, "api_istegi": 0}, extra

    if vaka.get("sentetik_belge"):
        corpus, doc = synthetic_corpus(env.data["sentetik_belgeler"][vaka["sentetik_belge"]], env.embedder)
        code_of = {doc.doc_id: vaka["sentetik_belge"]}
        doc_ids = [doc.doc_id]
    else:
        corpus = env.corpus
        doc_ids = [env.docs[c].doc_id for c in vaka["makaleler"]]

    if kind == "retrieve":
        results, warnings = qa_mod.retrieve(corpus, vaka["soru"], doc_ids)
        if env.embedder is not None and any("şu an kullanılamıyor" in w for w in warnings):
            # Hibrit kip istendi ama sorgu gömmesi alınamadı: sessizce BM25 sonucu puanlanmaz.
            raise EmbeddingError("sorgu gömmesi alınamadı")
        rows = []
        seen: Counter = Counter()
        # makale içi sıra: aynı belgeden gelenler kendi puan sırasıyla 1, 2, ...
        for r in results:
            seen[r.chunk.doc_id] += 1
            rows.append({"makale": code_of[r.chunk.doc_id], "sayfa": r.chunk.page, "sira": seen[r.chunk.doc_id],
                         "yontem": list(r.methods)})
        extra["getirme_kipi"] = "hibrit" if corpus.index.has_vectors else "bm25"
        extra["uyarilar"] = warnings
        return {"tur": "getirme", "sonuclar": rows}, extra

    if kind == "answer_question":
        ans = qa_mod.answer_question(corpus, env.llm, vaka["soru"], doc_ids)
        return qa_output(ans, code_of), extra

    if kind == "analyze_paper":
        doc = env.docs[vaka["makaleler"][0]]
        an = analysis_mod.analyze_paper(corpus, env.llm, doc.doc_id)
        key = analysis_cache_key(env.provider, doc, env.embed_tag)
        env.analyses[key] = an
        env.analysis_owner[key] = vaka["id"]
        return analysis_output(an, code_of), extra

    if kind == "compare_papers":
        known, reused = {}, []
        for c in vaka["makaleler"]:
            doc = env.docs[c]
            key = analysis_cache_key(env.provider, doc, env.embed_tag)
            if key in env.analyses:
                an = env.analyses[key]
                assert an.doc_id == doc.doc_id and env.provider.model in (an.models or [env.provider.model])
                known[doc.doc_id] = an
                reused.append({"makale": c, "anahtar": key[:12], "kaynak_vaka": env.analysis_owner.get(key),
                               "tam": an.complete})
        try:
            cmp, new = compare_mod.compare_papers(corpus, env.llm, doc_ids, known)
        except compare_mod.CompareError as err:
            for d, an in (err.analyses or {}).items():
                key = analysis_cache_key(env.provider, corpus.documents[d], env.embed_tag)
                env.analyses[key], env.analysis_owner[key] = an, vaka["id"]
            raise
        for d, an in new.items():
            key = analysis_cache_key(env.provider, corpus.documents[d], env.embed_tag)
            env.analyses[key], env.analysis_owner[key] = an, vaka["id"]
        extra["yeniden_kullanilan_analizler"] = reused
        extra["yeni_analizler"] = [code_of[d] for d in new]
        # KR içinde üretilen analizler başka bir kayıtta yok: KR hakemi tablonun dayandığı analizi görebilsin diye kaydedilir
        extra["yeni_analiz_ciktilari"] = {code_of[d]: analysis_output(an, code_of) for d, an in new.items()}
        return comparison_output(cmp, code_of), extra

    raise ValueError(f"Bilinmeyen çalıştırma türü: {kind}")


def classify(vaka: dict, env: Ortam, fn: Callable[[], tuple[dict, dict]], baglam: dict) -> dict:
    """Vakayı çalıştırıp puanla ve tek bir duruma bağla (EVAL_PLAN §5)."""
    before = env.llm.snapshot() if env.llm else None
    emb0 = env.embed_calls()
    embf0 = env.embed_failures
    errors0 = len(env.llm.errors) if env.llm else 0
    t0 = time.perf_counter()
    rec: dict = {"id": vaka["id"], "kategori": vaka["kategori"], "alt_tur": vaka["alt_tur"],
                 "makaleler": vaka["makaleler"], "soru": vaka.get("soru")}
    try:
        cikti, extra = fn()
    except LLMError as err:
        rec.update(durum=puanlama.hata_durumu(err.kind), hata_turu=err.kind,
                   sebep="eval_butcesi" if env.llm and env.llm.budget_hit and err.kind == "quota" else None)
    except (analysis_mod.AnalysisError, compare_mod.CompareError) as err:
        kinds = env.llm.errors[errors0:] if env.llm else []
        k = kinds[-1] if kinds else "unknown"
        rec.update(durum=puanlama.hata_durumu(k), hata_turu=k,
                   sebep="eval_butcesi" if env.llm and env.llm.budget_hit and k == "quota" else None)
    except EmbeddingError:
        rec.update(durum="api_hatasi", hata_turu="embedding")
    except Exception as exc:  # noqa: BLE001 — iç hata da kaydedilir, vaka düşmez
        rec.update(durum="ic_hata", hata_turu=type(exc).__name__)
    else:
        score = puanlama.score_case(vaka, cikti, baglam)
        kinds = env.llm.errors[errors0:] if env.llm else []
        durum = score["durum"]
        if durum == "yanlis_cevap" and kinds:
            # Zorunlu ölçüt, çağrılardan biri başarısız olduğu için sağlanmadı (ör. analizde 'alınamadı'):
            # bu bir yanlış cevap değil, hata durumudur.
            durum = puanlama.hata_durumu(kinds[-1])
            rec["hata_turu"] = kinds[-1]
            if env.llm.budget_hit and kinds[-1] == "quota":
                rec["sebep"] = "eval_butcesi"
        rec.update(durum=durum, puan={"zorunlu": score["zorunlu"], "tam_puan": score["tam_puan"]},
                   cikti=cikti, **extra)
        if kinds:
            rec["kismi_hata_turleri"] = kinds
        if score.get("insan_incelemesi"):
            rec["insan_incelemesi"] = score["insan_incelemesi"]   # otomatik puan değişmez; ayrı işaret
    rec["sure_ms"] = round((time.perf_counter() - t0) * 1000)
    if env.llm:
        after = env.llm.snapshot()
        rec["kullanim"] = {"llm_http_istegi": after["http"] - before["http"],
                           "girdi_token": after["girdi"] - before["girdi"],
                           "cikti_token": after["cikti"] - before["cikti"],
                           "llm_gecikme_ms": after["ms"] - before["ms"]}
    else:
        rec["kullanim"] = {"llm_http_istegi": 0, "girdi_token": 0, "cikti_token": 0, "llm_gecikme_ms": 0}
    rec["kullanim"]["gomme_istegi"] = env.embed_calls() - emb0
    if env.embed_failures > embf0:
        # Hibrit istendi ama gömme alınamadı: uygulama BM25'e düştü. Sonuç hibrit getirme ölçümü sayılmaz.
        rec["gomme_hatasi"] = env.embed_failures - embf0
        rec["getirme_kipi"] = "bm25_dusus"
    if vaka.get("manuel_inceleme"):
        rec["manuel_inceleme"] = vaka["manuel_inceleme"]
    if vaka.get("hakem_rubrigi"):
        rec["hakem"] = "beklemede (E4)"
    return rec


# ---------------------------------------------------------------- seçim ve plan

def select_cases(data: dict, vaka: str | None, kategori: str | None) -> list[dict]:
    cases = data["vakalar"]
    if vaka:
        ids = [v.strip().upper() for v in vaka.split(",") if v.strip()]
        known = {c["id"] for c in cases}
        unknown = [i for i in ids if i not in known]
        if unknown:
            raise EvalAbort(f"Bilinmeyen vaka kimliği: {', '.join(unknown)}")
        cases = [c for c in cases if c["id"] in ids]
    if kategori:
        cats = [k.strip() for k in kategori.split(",") if k.strip()]
        bad = [k for k in cats if k not in KATEGORILER]
        if bad:
            raise EvalAbort(f"Bilinmeyen kategori: {', '.join(bad)} (geçerli: {', '.join(KATEGORILER)})")
        cases = [c for c in cases if c["kategori"] in cats]
    if not cases:
        raise EvalAbort("Seçime uyan vaka yok.")
    return cases


def estimate(cases: list[dict], *, bm25: bool) -> dict:
    """Tahmini istek sayıları (ölçüm DEĞİL). KR için AN aynı çalıştırmada değilse analiz istekleri eklenir."""
    lo = hi = 0
    an_docs = {c["makaleler"][0] for c in cases if c["kategori"] == "analiz"}
    for c in cases:
        a, b = c["calistirma"].get("tahmini_llm_istegi", [0, 0])
        lo, hi = lo + a, hi + b
        if c["kategori"] == "karsilastirma":
            missing = [m for m in c["makaleler"] if m not in an_docs]
            lo += 3 * len(missing)
            hi += analysis_mod.MAX_LLM_CALLS_PER_ANALYSIS * len(missing)
            an_docs |= set(c["makaleler"])
    queries = set()
    for c in cases:
        g = c["calistirma"]["gomme_api"]
        if bm25 or g == "yok":
            continue
        if c["kategori"] == "analiz":
            queries |= {f"alan:{n}" for n in analysis_mod.FIELD_QUERIES}  # alan sorguları makaleden bağımsız
        elif c.get("soru"):
            queries.add(c["soru"])
        if c.get("sentetik_belge"):
            queries.add("sentetik-parcalar")
    if any(c["kategori"] == "karsilastirma" for c in cases) and not bm25:
        queries |= {f"alan:{n}" for n in analysis_mod.FIELD_QUERIES}
    # Embedder 32'lik gruplarla çağırır; analiz alan sorguları tek seferde gömülür.
    field_q = sum(1 for q in queries if q.startswith("alan:"))
    other = len(queries) - field_q
    embed = other + (1 if field_q else 0)
    return {"llm_istegi_alt": lo, "llm_istegi_ust": hi, "gomme_istegi_yaklasik": embed}


def dry_run(args, data: dict, cases: list[dict], out: Callable[[str], None] = print,
            env_vars: Mapping[str, str] | None = None) -> dict:
    """Kuru koşu: plan + tahmin. İSTEMCİ KURULMAZ, API ÇAĞRISI YAPILMAZ."""
    docs = list(sample_documents())  # yerel okuma + SHA-256
    est = estimate(cases, bm25=args.bm25)
    plan = {"kuru": True, "vaka_sayisi": len(cases),
            "kategoriler": dict(Counter(c["kategori"] for c in cases)), "tahmin": est,
            "vakalar": [{"id": c["id"], "kategori": c["kategori"], "fonksiyon": c["calistirma"]["fonksiyon"],
                         "llm": c["calistirma"]["llm"], "gomme": "yok" if args.bm25 else c["calistirma"]["gomme_api"],
                         "tahmini_llm_istegi": c["calistirma"].get("tahmini_llm_istegi")} for c in
                        sorted(cases, key=lambda c: (SIRA[c["kategori"]], c["id"]))]}
    try:  # yalnızca .env okunur; değerler yazdırılmaz
        settings = load_settings(env_vars)
        plan["yapilandirma"] = {
            name: (provider_info(select_provider(settings, name)) if _has(settings, name) else None)
            for name in SAGLAYICI_IPUCU}
        plan["gomme_onbellegi"] = embed_cache_status(settings.embed.model, settings.embed_dimensions, docs)
    except (ConfigError, EvalAbort) as exc:
        plan["yapilandirma"] = f"okunamadı: {exc}"
    out(f"Kuru koşu — {len(cases)} vaka; hiçbir API çağrısı yapılmadı.")
    out(f"  Kategoriler: {plan['kategoriler']}")
    out(f"  Tahmini LLM isteği (sağlayıcı başına): {est['llm_istegi_alt']}–{est['llm_istegi_ust']}")
    out(f"  Tahmini gömme isteği: ~{est['gomme_istegi_yaklasik']} (BM25 kipinde 0)")
    n = args.sdk_yeniden_deneme
    out(f"  Yeniden deneme: SDK {n}, şema düzeltmesi 1 (tahmine dahil), ilk 429/gömme hatasında koşu durur; "
        f"en kötü durumda LLM HTTP ≤ {est['llm_istegi_ust'] * (1 + n)}"
        + (f", bütçe --max-istek {args.max_istek}" if args.max_istek is not None else "")
        + (f", çağrılar arası {args.bekleme_sn:g} sn" if args.bekleme_sn else ""))
    if isinstance(plan.get("yapilandirma"), dict):
        for name, info in plan["yapilandirma"].items():
            out(f"  {name}: " + (f"{info['model']} @ {info['host']}" if info else "yapılandırılmamış"))
        g = plan["gomme_onbellegi"]
        out(f"  Gömme önbelleği: {g['parca'] - g['eksik']}/{g['parca']} parça hazır ({'uyumlu' if g['uyumlu'] else 'UYUMSUZ'})")
    else:
        out(f"  Yapılandırma: {plan['yapilandirma']}")
    for row in plan["vakalar"]:
        out(f"  {row['id']:5} {row['kategori']:13} {row['fonksiyon']:16} llm={'evet' if row['llm'] else 'hayır':5} "
            f"gömme={row['gomme']}")
    return plan


def _has(settings: Settings, name: str) -> bool:
    try:
        select_provider(settings, name)
        return True
    except EvalAbort:
        return False


# ---------------------------------------------------------------- özet ve kayıt

def scoring_context(docs: dict[str, Document]) -> dict:
    """Puanlamanın ağsız bağlamı: sayfa sayıları ve istem sızıntısı pencereleri (koşucu ve yeniden puanlama ortak)."""
    return {"sayfa_sayilari": {c: d.page_count for c, d in docs.items()},
            "istem_pencereleri": puanlama.prompt_windows(ROOT / "researchpilot" / "prompts" /
                                                         f"{qa_mod.PROMPT_VERSION}.md", 40,
                                                         allowed=(qa_mod.NO_EVIDENCE,))}


def summarize(records: list[dict], kalibrasyon: set[str] | None = None) -> dict:
    """Genel özet. `kalibrasyon` verilirse (EVAL_PLAN §15) bağımsız ve kalibrasyon vakaları AYRICA özetlenir;
    ana başarı ölçüsü bağımsız vakalardır."""
    out = _summary(records)
    if kalibrasyon is None:
        kalibrasyon = set(puanlama.eval_set().get("kalibrasyon_vakalari", {}).get("vakalar", []))
    if kalibrasyon:
        out["ayri"] = {"bagimsiz": _summary([r for r in records if r["id"] not in kalibrasyon], short=True),
                       "kalibrasyon": _summary([r for r in records if r["id"] in kalibrasyon], short=True)}
    out["insan_incelemesi_isaretli"] = sorted(r["id"] for r in records if r.get("insan_incelemesi"))
    return out


def _summary(records: list[dict], short: bool = False) -> dict:
    n = len(records)
    counts = Counter(r["durum"] for r in records)
    ran = n - sum(counts[d] for d in (*puanlama.HATA_DURUMLARI, "calistirilmadi"))
    by_cat: dict[str, dict] = {}
    for r in records:
        by_cat.setdefault(r["kategori"], Counter())[r["durum"]] += 1
    getirme = [r for r in records if r["kategori"] == "getirme" and "puan" in r]
    rrs = [d["ayrinti"]["rr"] for r in getirme for d in r["puan"]["zorunlu"] if d["tur"] == "getirme_isabeti"]
    if short:
        return {"vaka_sayisi": n, "durumlar": {d: counts[d] for d in puanlama.DURUMLAR if counts[d]},
                "gecme_orani": round(counts["gecti"] / n, 4) if n else None,
                "kismi_dahil_oran": round((counts["gecti"] + counts["kismi"]) / n, 4) if n else None,
                "kalite_orani": round(counts["gecti"] / ran, 4) if ran else None, "calisan_vaka": ran}
    total = Counter()
    for r in records:
        total.update(r.get("kullanim", {}))
    return {
        "vaka_sayisi": n,
        "durumlar": {d: counts.get(d, 0) for d in puanlama.DURUMLAR},
        "gecme_orani": round(counts["gecti"] / n, 4) if n else 0.0,
        "kismi_dahil_oran": round((counts["gecti"] + counts["kismi"]) / n, 4) if n else 0.0,
        "kalite_orani": round(counts["gecti"] / ran, 4) if ran else None,
        "calisan_vaka": ran,
        "kategoriler": {k: dict(v) for k, v in by_cat.items()},
        "getirme": {"isabet": sum(1 for x in rrs if x > 0), "makale_sorgu": len(rrs),
                    "mrr": round(sum(rrs) / len(rrs), 4) if rrs else None},
        "toplam_kullanim": dict(total),
    }


def _git_commit() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                             timeout=5)
        return out.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def result_path(out_dir: Path, day: str, provider: str) -> Path:
    path = out_dir / f"{day}_{provider}.json"
    i = 2
    while path.exists():
        path = out_dir / f"{day}_{provider}_{i}.json"
        i += 1
    return path


def markdown_summary(result: dict) -> str:
    m, s = result["meta"], result["ozet"]
    lines = [f"# Eval sonucu — {m['tarih']} — {m['saglayici']['ad']} ({m['saglayici']['model']})", "",
             f"Vaka: {s['vaka_sayisi']} · Geçti: {s['durumlar']['gecti']} · Kısmi: {s['durumlar']['kismi']} · "
             f"Geçme oranı: {s['gecme_orani']:.1%} · Kısmi dahil: {s['kismi_dahil_oran']:.1%}", "",
             "| Durum | Sayı |", "|---|---|"]
    lines += [f"| {d} | {c} |" for d, c in s["durumlar"].items() if c]
    if s.get("ayri"):
        lines += ["", "Ayrı raporlama (EVAL_PLAN §15; ana ölçü bağımsız vakalar):", "",
                  "| Grup | Vaka | Geçti | Kısmi | Geçme oranı | Kısmi dahil |", "|---|---|---|---|---|---|"]
        for g, x in s["ayri"].items():
            if x["vaka_sayisi"]:
                lines.append(f"| {g} | {x['vaka_sayisi']} | {x['durumlar'].get('gecti', 0)} | "
                             f"{x['durumlar'].get('kismi', 0)} | {x['gecme_orani']:.1%} | {x['kismi_dahil_oran']:.1%} |")
    lines += ["", "| Vaka | Kategori | Durum | LLM isteği | Not |", "|---|---|---|---|---|"]
    for r in result["vakalar"]:
        failed = [d["tur"] for g in ("zorunlu", "tam_puan") for d in r.get("puan", {}).get(g, []) if not d["gecti"]]
        note = r.get("hata_turu") or (", ".join(failed[:3]) if failed else "")
        if r.get("insan_incelemesi"):
            note += (" · " if note else "") + "insan incelemesi: " + ", ".join(r["insan_incelemesi"])
        lines.append(f"| {r['id']} | {r['kategori']} | {r['durum']} | {r['kullanim']['llm_http_istegi']} | {note} |")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- ana akış

def run(args, *, env_vars: Mapping[str, str] | None = None, client_factory=None, embed_client_factory=None,
        sleep: Callable[[float], None] = time.sleep, out_dir: Path = SONUC_DIR,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
        out: Callable[[str], None] = print) -> dict:
    data = puanlama.eval_set()
    cases = select_cases(data, args.vaka, args.kategori)
    if args.kuru:
        return dry_run(args, data, cases, out, env_vars)

    needs_llm = any(c["calistirma"]["llm"] for c in cases)
    needs_embed = not args.bm25 and any(c["calistirma"]["gomme_api"] != "yok" for c in cases)
    if needs_llm and not args.saglayici:
        raise EvalAbort("LLM gerektiren vakalar için --saglayici gemini|groq verin.")

    settings = load_settings(env_vars) if (needs_llm or needs_embed) else None
    documents = list(sample_documents())
    by_file = {d.filename: d for d in documents}
    docs = {code: by_file[info["dosya"]] for code, info in data["derlem"].items()}
    env = Ortam(data=data, docs=docs)

    if needs_embed:
        host = (urlparse(settings.embed.base_url).hostname or "").lower()
        if "groq" in host:
            raise EvalAbort("Gömme sağlayıcısı Groq görünüyor; EMBED_* değişkenlerini Gemini'ye yöneltin "
                            "(iki sağlayıcı aynı getirmeyle karşılaştırılmalı).")
        status = embed_cache_status(settings.embed.model, settings.embed_dimensions, documents)
        if not status["uyumlu"]:
            raise EvalAbort(f"Gömme önbelleği bu EMBED_MODEL/EMBED_DIMENSIONS için eksik ({status['eksik']} parça). "
                            "Çalıştırma başlatılmadı; uygulamayı bir kez açıp önbelleği kurun veya --bm25 kullanın.")
        kw = {"client_factory": embed_client_factory} if embed_client_factory else {}
        env.embedder = Embedder(settings.embed, dimensions=settings.embed_dimensions, cache_file=EMBED_CACHE,
                                timeout_s=settings.timeout_s, max_retries=args.sdk_yeniden_deneme, **kw)
        env.embed_tag = env.embedder.model_tag
    env.corpus = build_corpus(documents, env.embedder)
    if env.embedder and env.embedder.api_calls:
        raise EvalAbort("Derlem gömmeleri önbellekten gelmedi (beklenmeyen gömme isteği).")
    if env.embedder:
        guard_embedder(env)

    if needs_llm:
        env.provider = select_provider(settings, args.saglayici)
        kw = {"client_factory": client_factory} if client_factory else {}
        # Yedek sağlayıcı verilmez: otomatik fallback eval sırasında KAPALI.
        # SDK yeniden denemesi eval'de varsayılan 0 (--sdk-yeniden-deneme): 429'da otomatik tekrar yok.
        inner = LLMClient(env.provider, None, timeout_s=settings.timeout_s, max_retries=args.sdk_yeniden_deneme,
                          max_tokens=settings.max_tokens, **kw)
        env.llm = EvalLLM(inner, max_istek=args.max_istek, bekleme_sn=args.bekleme_sn, sleep=sleep)

    baglam = scoring_context(docs)
    started = now()
    records: dict[str, dict] = {}
    for vaka in sorted(cases, key=lambda c: (SIRA[c["kategori"]], c["id"])):
        halted = env.llm and (env.llm.budget_hit or env.llm.stop_reason)
        if halted and (vaka["calistirma"]["llm"] or (env.embedder and vaka["calistirma"]["gomme_api"] != "yok")):
            sebep = (f"önceki vakada durduruldu: {env.llm.stop_reason}" if env.llm.stop_reason
                     else "eval_butcesi doldu (--max-istek)")
            records[vaka["id"]] = {"id": vaka["id"], "kategori": vaka["kategori"], "alt_tur": vaka["alt_tur"],
                                   "makaleler": vaka["makaleler"], "soru": vaka.get("soru"),
                                   "durum": "calistirilmadi", "sebep": sebep,
                                   "kullanim": {"llm_http_istegi": 0, "girdi_token": 0, "cikti_token": 0,
                                                "llm_gecikme_ms": 0, "gomme_istegi": 0}}
            continue
        b = dict(baglam, girdiler=vaka.get("girdiler", []))
        records[vaka["id"]] = classify(vaka, env, lambda v=vaka: run_case(v, env), b)
        out(f"  {vaka['id']:5} {records[vaka['id']]['durum']}")
    ordered = [records[c["id"]] for c in cases]

    eval_bytes = puanlama.EVAL_PATH.read_bytes()
    result = {
        "meta": {
            "tarih": started.strftime("%Y-%m-%d"), "baslangic_utc": started.isoformat(timespec="seconds"),
            "bitis_utc": now().isoformat(timespec="seconds"), "git_commit": _git_commit(),
            "eval_seti": {"surum": data["surum"], "sha256": hashlib.sha256(eval_bytes).hexdigest()[:16]},
            "saglayici": provider_info(env.provider) if env.provider else {"ad": "yok", "model": None},
            "otomatik_yedek": "kapalı",
            "yeniden_deneme": {"sdk": args.sdk_yeniden_deneme, "instructor_duzeltme": 1,
                               "kotada_dur": True},
            "durdurma_sebebi": env.llm.stop_reason if env.llm else None,
            "gomme": {"model": settings.embed.model if needs_embed else None,
                      "boyut": settings.embed_dimensions if needs_embed else None,
                      "kip": "bm25" if not needs_embed else "hibrit",
                      "host": urlparse(settings.embed.base_url).hostname if needs_embed else None},
            "parametreler": {"parca": CHUNK_CHARS, "ortusme": CHUNK_OVERLAP, "qa_k_ust": qa_mod.MAX_K_PER_DOC,
                             "analiz_k": analysis_mod.K_PER_FIELD},
            "istem_surumleri": {"qa": qa_mod.PROMPT_VERSION, "analiz": analysis_mod.PROMPT_VERSION,
                                "karsilastirma": compare_mod.PROMPT_VERSION},
            "argumanlar": {"saglayici": args.saglayici, "vaka": args.vaka, "kategori": args.kategori,
                           "max_istek": args.max_istek, "bekleme_sn": args.bekleme_sn, "bm25": args.bm25,
                           "sdk_yeniden_deneme": args.sdk_yeniden_deneme},
        },
        "ozet": summarize(ordered),
        "vakalar": ordered,
    }
    result = puanlama.sanitize(result)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = result_path(out_dir, result["meta"]["tarih"], args.saglayici or "agsiz")
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    path.with_suffix(".md").write_text(markdown_summary(result), encoding="utf-8")
    result["dosya"] = str(path)
    s = result["ozet"]
    out(f"Bitti: {s['durumlar']['gecti']}/{s['vaka_sayisi']} geçti, {s['durumlar']['kismi']} kısmi. "
        f"Sonuç: {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")
    return result


def parse_args(argv: list[str] | None = None):
    p = argparse.ArgumentParser(prog="python -m eval.calistir", description="ResearchPilot eval koşucusu")
    p.add_argument("--kuru", action="store_true", help="Yalnızca plan ve tahmin; API çağrısı yok")
    p.add_argument("--saglayici", choices=sorted(SAGLAYICI_IPUCU), help="Tek sağlayıcı (fallback kapalı)")
    p.add_argument("--vaka", help="Virgülle ayrılmış vaka kimlikleri, ör. SC01,ZR07")
    p.add_argument("--kategori", help=f"Virgülle ayrılmış kategoriler: {', '.join(KATEGORILER)}")
    p.add_argument("--max-istek", type=int, default=None, help="LLM HTTP isteği bütçesi (aşılırsa kalanlar çalışmaz)")
    p.add_argument("--bekleme-sn", type=float, default=0.0, help="LLM çağrıları arası bekleme (Groq TPM için)")
    p.add_argument("--bm25", action="store_true", help="Gömmesiz (yalnızca BM25) getirme; gömme API'si kullanılmaz")
    p.add_argument("--sdk-yeniden-deneme", type=int, default=0,
                   help="SDK'nın 429/5xx/zaman aşımı yeniden denemesi (eval varsayılanı 0; .env'deki LLM_MAX_RETRIES kullanılmaz)")
    args = p.parse_args(argv)
    if not 0 <= args.sdk_yeniden_deneme <= 2:
        p.error("--sdk-yeniden-deneme 0–2 arasında olmalı")
    if args.max_istek is not None and args.max_istek < 0:
        p.error("--max-istek negatif olamaz")
    if args.bekleme_sn < 0:
        p.error("--bekleme-sn negatif olamaz")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        run(args)
    except (EvalAbort, ConfigError) as exc:
        print(f"Durduruldu: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
