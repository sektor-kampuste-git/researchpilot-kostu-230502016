"""ResearchPilot — Streamlit arayüzü (yalnızca arayüz; iş mantığı `researchpilot/` paketinde).

Oturum yalıtımı (SPEC KK17):
- Örnek derlem salt okunur ve paylaşılır (lisanslı, `data/corpus/`).
- Yüklenen PDF'ler, onların gömmeleri ve indeks yalnızca bu oturumun `st.session_state`'inde tutulur;
  diske yazılmaz, başka oturumla paylaşılmaz.
Çalıştırma: streamlit run app.py
"""
from __future__ import annotations

import dataclasses
import logging
import os

import streamlit as st

from researchpilot.analysis import (GROUPS as ANALYSIS_GROUPS, MAX_LLM_CALLS_PER_ANALYSIS,
                                    PROMPT_VERSION as ANALYSIS_PROMPT, AnalysisError, analyze_paper)
from researchpilot.compare import MODEL_FAILED_NOTE, CompareError, compare_papers
from researchpilot.config import ConfigError, Settings, load_settings, secrets_to_env
from researchpilot.corpus import EMBED_CACHE, Corpus, build_corpus, load_sample_documents
from researchpilot.embeddings import Embedder
from researchpilot.ingest import TITLE_MAX_CHARS, Document, IngestError, load_pdf
from researchpilot.llm import LLMClient, LLMError
from researchpilot.qa import MAX_QUESTION_CHARS, QAInputError, answer_question
from researchpilot.quota import DAILY_LIMIT_MSG, DailyQuota
from researchpilot.schemas import (ANALYSIS_FIELDS, MAX_COMPARE, MIN_COMPARE, NOT_FOUND_TEXT, Comparison,
                                   PaperAnalysis, QAAnswer)

log = logging.getLogger("researchpilot.app")

st.set_page_config(page_title="ResearchPilot", page_icon="📚", layout="wide")

EVIDENCE_LABELS = {
    "destekli": ("success", "✅ Kanıtla destekleniyor"),
    "kısmi": ("warning", "⚠️ Kısmen destekleniyor: sorunun bir kısmı makalelerde yok"),
    "yetersiz": ("info", "ℹ️ Seçili makalelerde yeterli kanıt bulunamadı"),
}
CONSENT_TEXT = ("Yüklediğim PDF'lerin metin parçalarının, gömme ve cevap üretimi için seçili yapay zeka "
                "sağlayıcılarına (Google Gemini / Groq) gönderileceğini anlıyorum. Kişisel veya gizli "
                "bilgi içeren belge yüklemiyorum.")


def _secrets_to_env() -> None:
    """Streamlit Cloud'da sırlar st.secrets içindedir; paket ortam değişkeni okuduğu için aktarılır."""
    try:
        secrets_to_env(st.secrets, os.environ)
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        pass  # Yerelde secrets.toml yok: .env kullanılır.


@st.cache_resource
def _settings() -> Settings:
    _secrets_to_env()
    return load_settings()


@st.cache_resource
def _daily_quota() -> DailyQuota:
    """Tüm oturumların paylaştığı günlük istek sayacı (herkese açık dağıtımda kota koruması)."""
    return DailyQuota(_settings().max_requests_per_day)


def _spend(n: int) -> None:
    """Oturum sayacına gerçek LLM HTTP isteklerini işle.

    Günlük genel kota burada değil, istemcilerin HTTP katmanında her istekten önce atomik olarak düşülür
    (`researchpilot/quota.py`): LLM, gömme, yeniden deneme ve yedek sağlayıcı istekleri dahil.
    """
    st.session_state.requests += max(0, n)


def _err_requests(err: LLMError) -> int:
    return err.usage.http_requests if err.usage is not None else 0


@st.cache_resource
def _client(use_fallback_first: bool) -> LLMClient:
    s = _settings()
    first, second = (s.fallback, s.primary) if use_fallback_first and s.fallback else (s.primary, s.fallback)
    return LLMClient(first, second, timeout_s=s.timeout_s, max_retries=s.max_retries, max_tokens=s.max_tokens,
                     quota=_daily_quota())


@st.cache_resource
def _sample_documents() -> tuple[Document, ...]:
    """Örnek derlem (salt okunur, oturumlar arasında paylaşılır)."""
    s = _settings()
    return tuple(load_sample_documents(max_mb=s.max_upload_mb, max_pages=s.max_pages))


def _session_embedder() -> Embedder:
    """Her oturumun kendi gömme önbelleği: örnek derlem diskten okunur, yüklemeler yalnızca bellekte kalır."""
    if "embedder" not in st.session_state:
        s = _settings()
        st.session_state.embedder = Embedder(s.embed, dimensions=s.embed_dimensions, cache_file=EMBED_CACHE,
                                             timeout_s=s.timeout_s, max_retries=s.max_retries,
                                             quota=_daily_quota())
    return st.session_state.embedder


def _session_corpus() -> Corpus:
    """Belge kümesi veya başlıklar değiştiğinde oturum indeksini yeniden kur (gömmeler bellekte; API çağrısı yok)."""
    docs = list(_sample_documents()) + list(st.session_state.uploads.values())
    key = tuple((d.doc_id, d.title) for d in docs)  # başlık düzenlenince atıflar da yeni başlığı göstersin
    if st.session_state.get("corpus_key") != key:
        with st.spinner("Makaleler indeksleniyor..."):
            st.session_state.corpus = build_corpus(docs, _session_embedder())
        st.session_state.corpus_key = key
    return st.session_state.corpus


def _handle_uploads(files, max_mb: int, max_pages: int, max_docs: int) -> bool:
    """Yeni dosyaları işler; en az bir makale eklendiyse True (indeks yeniden kurulmalı)."""
    added = False
    for f in files or []:
        if f.file_id in st.session_state.seen_files:
            continue
        st.session_state.seen_files.add(f.file_id)
        if len(st.session_state.uploads) >= max_docs:
            st.session_state.upload_msgs.append(("error", f"'{f.name}': en fazla {max_docs} makale yüklenebilir."))
            continue
        try:
            doc = load_pdf(f.getvalue(), f.name, max_mb=max_mb, max_pages=max_pages)
        except IngestError as err:
            st.session_state.upload_msgs.append(("error", str(err)))
            continue
        if doc.doc_id in st.session_state.uploads or doc.doc_id in {d.doc_id for d in _sample_documents()}:
            st.session_state.upload_msgs.append(("info", f"'{f.name}' zaten listede."))
            continue
        st.session_state.uploads[doc.doc_id] = doc
        st.session_state.upload_msgs.append(("success", f"'{f.name}' eklendi ({doc.page_count} sayfa)."))
        added = True
    return added


TITLE_SOURCE_NOTES = {
    "pdf-düzen": "Başlık, ilk sayfadaki en büyük yazıdan otomatik bulundu. Yanlışsa düzeltin.",
    "pdf-bilgi": "Başlık, PDF'in bilgi alanından alındı. Yanlışsa düzeltin.",
    "dosya-adı": "Güvenilir bir başlık bulunamadı; dosya adı kullanılıyor. Lütfen makalenin başlığını yazın.",
    "kullanıcı": "Başlık sizin tarafınızdan düzenlendi.",
}


def _edit_upload_titles() -> None:
    """Yüklenen makalelerin otomatik başlığını kullanıcı düzeltebilir (örnek derlem başlıkları künyeden gelir)."""
    st.markdown("**Yüklenen makalelerin başlıkları**")
    for doc_id, doc in list(st.session_state.uploads.items()):
        new = st.text_input(f"Başlık · {doc.filename}", value=doc.title, max_chars=TITLE_MAX_CHARS,
                            key=f"title_{doc_id}").strip()
        note = TITLE_SOURCE_NOTES.get(doc.title_source, "")
        (st.warning if doc.title_source == "dosya-adı" else st.caption)(note)
        if new and new != doc.title:
            st.session_state.uploads[doc_id] = dataclasses.replace(doc, title=new, title_source="kullanıcı")
            st.rerun()


def _doc_label(doc: Document) -> str:
    title = doc.title if len(doc.title) <= 90 else doc.title[:87] + "..."
    return f"{title} ({doc.lang.upper()}, {doc.page_count} s.)"


def _render_answer(ans: QAAnswer) -> None:
    st.markdown(f"**Soru:** {ans.question}")
    kind, label = EVIDENCE_LABELS[ans.evidence_status]
    getattr(st, kind)(label)
    st.markdown(ans.answer)
    if ans.interpretation:
        st.info(f"**Model yorumu (makalelerde açıkça yazmıyor):** {ans.interpretation}")
    if ans.citations:
        st.markdown("**Kaynaklar**")
        grouped: dict[str, list] = {}
        for c in ans.citations:  # aynı kaynaktan birden fazla alıntı tek satırda
            grouped.setdefault(c.source_id, []).append(c)
        for sid, items in grouped.items():
            with st.expander(f"[{sid}] {items[0].doc_title} — sayfa {items[0].page}"):
                for c in items:
                    st.markdown(f"> {c.quote}")
    for w in ans.warnings:
        st.warning(w)
    note = " · ⚠️ birincil sağlayıcı yanıt vermediği için yedek sağlayıcı kullanıldı" if ans.fallback_used else ""
    if ans.provider:
        st.caption(f"{ans.provider} · {ans.model} · girdi {ans.input_tokens} / çıktı {ans.output_tokens} token · "
                   f"{ans.latency_ms} ms{note}")
    st.caption("Bu cevap yapay zeka tarafından üretilmiş bir taslaktır. Kullanmadan önce atıfları makaleden doğrulayın.")


def _render_analysis(an: PaperAnalysis, from_cache: bool) -> None:
    st.markdown(f"**Makale:** {an.doc_title}")
    counts = {k: sum(f.status == k for f in an.fields.values())
              for k in ("bulundu", "bulunamadı", "doğrulanamadı", "alınamadı")}
    st.caption(f"{len(an.fields)} alan: {counts['bulundu']} bulundu, {counts['bulunamadı']} incelenen bölümlerde "
               f"bulunamadı, {counts['doğrulanamadı']} doğrulanamadı, {counts['alınamadı']} alınamadı. "
               "Analiz makalenin tamamını değil, her alan için getirilen bölümleri inceler; bilgi uydurulmaz.")
    for w in an.warnings:
        st.warning(w)
    for key, label in ANALYSIS_FIELDS.items():
        f = an.fields[key]
        pages = ", ".join(map(str, f.pages_examined)) or "-"
        with st.container(border=True):
            st.markdown(f"**{label}**")
            if f.status == "bulundu":
                st.markdown(f.value)
                cited = sorted({c.page for c in f.citations})
                with st.expander(f"Kaynaklar · sayfa {', '.join(map(str, cited))}"):
                    for c in f.citations:
                        st.markdown(f"> {c.quote}  \n— sayfa {c.page}")
            elif f.status == "bulunamadı":
                st.caption(f"⚪ {NOT_FOUND_TEXT} (incelenen sayfalar: {pages}). Bilgi makalenin başka bir "
                           "yerinde olabilir; Soru-Cevap sekmesinden sorabilirsiniz.")
            elif f.status == "doğrulanamadı":
                st.caption("⚠️ Doğrulanamadı: model bir değer verdi ancak alıntısı kaynakta birebir bulunamadı; "
                           "uydurma riskine karşı gösterilmiyor.")
            else:
                st.caption("⚠️ Alınamadı: model isteği başarısız oldu.")
    note = " · ⚠️ birincil sağlayıcı yanıt vermediği için yedek sağlayıcı kullanıldı" if an.fallback_used else ""
    cache = " · önbellekten gösteriliyor, yeni istek harcanmadı" if from_cache else ""
    st.caption(f"{', '.join(an.providers) or '-'} · {', '.join(an.models) or '-'} · {an.llm_requests} istek "
               f"({an.correction_calls} düzeltme, {an.failed_calls} başarısız, {an.rate_limited} hız sınırı) · "
               f"girdi {an.input_tokens} / çıktı {an.output_tokens} token · {an.latency_ms} ms{note}{cache}")
    st.caption("Bu analiz yapay zeka tarafından üretilmiş bir taslaktır. Kullanmadan önce atıfları makaleden doğrulayın.")


def _run_analysis(corpus: Corpus, doc_id: str, cache_key: tuple, use_fallback_first: bool, max_requests: int) -> None:
    """Analizi (ya da eksik alanların yeniden denenmesini) çalıştırır; ilerlemeyi ve gerçek istek sayısını işler."""
    previous = st.session_state.partial_analyses.get(cache_key)
    groups_needed = len(ANALYSIS_GROUPS) if previous is None else len(
        {label for label, names, _ in ANALYSIS_GROUPS for n in names if n in previous.incomplete_fields})
    if st.session_state.requests + groups_needed > max_requests:
        st.error("Bu işlem için oturumun istek hakkı yetmiyor. Kota koruması için yeni bir oturum açın.")
        return
    if not _daily_quota().allows(groups_needed):
        st.error(DAILY_LIMIT_MSG)
        return
    with st.status("Makale analiz ediliyor...", expanded=True) as status:
        def progress(step: int, total: int, label: str) -> None:
            status.update(label=f"Adım {step}/{total}: {label}...")
            st.write(f"Adım {step}/{total}: {label}")
        try:
            result = analyze_paper(corpus, _client(use_fallback_first), doc_id, previous=previous,
                                   on_progress=progress)
        except AnalysisError as err:
            _spend(err.usage.http_requests)  # başarısız istekler de kotadan düşer
            status.update(label="Analiz başarısız oldu", state="error")
            st.error(str(err))
            return
        status.update(label="Analiz tamamlandı" if result.complete else "Analiz eksik tamamlandı",
                      state="complete" if result.complete else "error", expanded=False)
    _spend(result.llm_requests - (previous.llm_requests if previous else 0))
    if result.complete:
        st.session_state.analyses[cache_key] = result
        st.session_state.partial_analyses.pop(cache_key, None)
    else:  # eksik analiz önbelleğe alınmaz; yalnızca eksik alanlar yeniden denenebilsin diye saklanır
        st.session_state.partial_analyses[cache_key] = result
    st.session_state.last_analysis = (result, False, cache_key)

CELL_TEXT = {"bulunamadı": "— incelenen bölümlerde bulunamadı", "doğrulanamadı": "⚠️ doğrulanamadı",
             "alınamadı": "⚠️ alınamadı"}


def _run_comparison(corpus: Corpus, doc_ids: list[str], use_fallback_first: bool, max_requests: int) -> None:
    st.session_state.pop("last_comparison", None)
    st.session_state.pop("cmp_error", None)
    if len(doc_ids) < MIN_COMPARE:
        st.warning(f"Lütfen en az {MIN_COMPARE} makale seçin.")
        return
    keys = {d: (d, corpus.documents[d].title, use_fallback_first, ANALYSIS_PROMPT) for d in doc_ids
            if d in corpus.documents}
    known = {d: st.session_state.analyses.get(k) or st.session_state.partial_analyses.get(k) for d, k in keys.items()}
    known = {d: a for d, a in known.items() if a is not None}
    need = 1 + len(ANALYSIS_GROUPS) * (len(doc_ids) - len(known))
    if st.session_state.requests + need > max_requests:
        st.error(f"Bu karşılaştırma yaklaşık {need} istek gerektiriyor; oturumun istek hakkı yetmiyor.")
        return
    if not _daily_quota().allows(need):
        st.error(DAILY_LIMIT_MSG)
        return

    def keep(new: dict[str, PaperAnalysis]) -> None:  # K3: tamamlanan analizler her durumda önbelleğe alınır
        for d, a in new.items():
            (st.session_state.analyses if a.complete else st.session_state.partial_analyses)[keys[d]] = a

    with st.status("Karşılaştırma hazırlanıyor...", expanded=True) as status:
        def cmp_progress(step: int, total: int, label: str) -> None:
            status.update(label=f"Adım {step}/{total}: {label}...")
            st.write(f"Adım {step}/{total}: {label}")
        try:
            cmp, new = compare_papers(corpus, _client(use_fallback_first), doc_ids, known, on_progress=cmp_progress)
        except CompareError as err:
            _spend(err.usage.http_requests)   # başarısız istekler de sayılır
            keep(err.analyses)
            status.update(label="Karşılaştırma başarısız oldu", state="error")
            saved = f" Tamamlanan {len(err.analyses)} analiz saklandı; yeniden denemede tekrar istenmez." \
                if err.analyses else ""
            st.session_state.cmp_error = (f"{err}{saved}", doc_ids)
        except Exception as exc:  # noqa: BLE001 — K2: kullanıcıya ham traceback gösterilmez
            log.error("Karşılaştırmada beklenmeyen hata: %s", type(exc).__name__)
            status.update(label="Karşılaştırma başarısız oldu", state="error")
            st.session_state.cmp_error = ("Karşılaştırma beklenmeyen bir nedenle tamamlanamadı. Lütfen tekrar "
                                          "deneyin; sorun sürerse diğer sağlayıcıyı seçin.", doc_ids)
        else:
            _spend(cmp.llm_requests)
            keep(new)
            st.session_state.last_comparison = cmp
            status.update(label="Karşılaştırma tamamlandı", state="complete", expanded=False)


def _render_comparison(cmp: Comparison) -> None:
    st.markdown("**Makaleler:** " + " · ".join(f"**{cmp.labels[d]}** = {cmp.titles[d]}" for d in cmp.doc_ids))
    st.info("Bu karşılaştırma hangi makalenin daha iyi olduğunu söylemez. Sayılar farklı veri seti, metrik ve "
            "deney düzenlerinde elde edilmiş olabilir; aşağıdaki uyarıları okuyun.")
    if cmp.warnings:
        st.markdown("**Karşılaştırılabilirlik uyarıları**")
        for w in cmp.warnings:
            origin = "kural" if w.source == "kural" else "model"
            st.warning(f"**{w.aspect.capitalize()}** ({', '.join(w.papers)}) · _{origin}_: {w.text}")
    for n in cmp.notes:
        st.caption(f"ℹ️ {n}")
    st.markdown("**Karşılaştırma tablosu**")
    # K5: st.dataframe uzun metni tek satırda kesiyordu. Her boyut ayrı bir kutuda, makaleler yan yana sütunlarda,
    # metin tam ve satır kaydırmalı (HTML kullanılmaz: makale metni güvenilmeyen veridir).
    for r in cmp.rows:
        with st.container(border=True):
            st.markdown(f"**{r.label}**")
            for col, d in zip(st.columns(len(cmp.doc_ids)), cmp.doc_ids):
                f = r.cells[d]
                with col:
                    st.caption(cmp.labels[d])
                    if f.status == "bulundu":
                        st.markdown(f.value)
                        st.caption("sayfa " + ", ".join(str(p) for p in sorted({c.page for c in f.citations})))
                    else:
                        st.caption(CELL_TEXT[f.status])
    with st.expander("Tablodaki bilgilerin kaynakları (sayfa numaralı alıntılar)"):
        for r in cmp.rows:
            for d in cmp.doc_ids:
                f = r.cells[d]
                for c in f.citations:
                    st.markdown(f"**{r.label} · {cmp.labels[d]}** — sayfa {c.page}: “{c.quote}”")
    if cmp.metric_values:
        st.markdown("**Makalelerin raporladığı sayısal sonuçlar** (sayı, metrik adı ve alıntı makalede doğrulandı)")
        st.dataframe([{"Makale": m.paper, "Metrik": m.metric, "Kaynaktaki değer": m.value_text, "Birim": m.unit,
                       "Koşul": (m.setting or "—") + ("" if m.setting_verified or not m.setting
                                                      else " ⚠️ kaynakta doğrulanamadı"),
                       "Sayfa": ", ".join(map(str, cmp.metric_pages.get(i, []))), "Alıntı": m.quote}
                      for i, m in enumerate(cmp.metric_values)], hide_index=True, width="stretch")
        st.caption("Birim kaynaktaki yazımdan belirlenir; değerler ölçeklenmez. Farklı koşullarda elde edilen bu "
                   "değerler sıralama amacıyla kullanılmamalıdır. \"Koşul\" bilgisinin anlamca doğruluğu otomatik "
                   "olarak garanti edilmez.")
    if cmp.overview:
        st.info(f"**Model özeti (taslak):** {cmp.overview}")
    note = " · ⚠️ yedek sağlayıcı kullanıldı" if cmp.fallback_used else ""
    st.caption(f"{', '.join(cmp.providers) or '-'} · {cmp.llm_requests} istek ({cmp.failed_calls} başarısız, "
               f"{cmp.rate_limited} hız sınırı) · girdi {cmp.input_tokens} / çıktı {cmp.output_tokens} token · "
               f"{cmp.latency_ms} ms{note}")
    st.caption("Bu karşılaştırma yapay zeka tarafından üretilmiş bir taslaktır. Kullanmadan önce atıfları makalelerden "
               "doğrulayın.")


st.title("📚 ResearchPilot")
st.caption("RAG tabanlı akademik makale analizi ve karşılaştırma sistemi")

try:
    settings = _settings()
except ConfigError as err:
    st.error(f"Yapılandırma hatası: {err}")
    st.stop()

for name, default in (("uploads", {}), ("seen_files", set()), ("upload_msgs", []), ("requests", 0),
                      ("analyses", {}), ("partial_analyses", {})):
    st.session_state.setdefault(name, default)

with st.sidebar:
    st.subheader("Model sağlayıcısı")
    options = [settings.primary.name] + ([settings.fallback.name] if settings.fallback else [])
    chosen = st.radio("Etkin sağlayıcı", options, index=0)
    use_fallback_first = settings.fallback is not None and chosen == settings.fallback.name
    active = settings.fallback if use_fallback_first else settings.primary
    st.markdown(f"**Model:** `{active.model}`")
    st.markdown(f"**Gömme modeli:** `{settings.embed.model}`")
    if settings.fallback is None:
        st.caption("İkincil sağlayıcı tanımlı değil; otomatik yedekleme kapalı.")
    st.info("Bu bir yapay zeka asistanıdır. Çıktılar kaynaklardan doğrulanmalıdır.")
    with st.expander("Bağlantı testi"):
        if st.button("Sağlayıcıyı sına"):
            if st.session_state.requests >= settings.max_requests_per_session:
                st.error("Bu oturumun istek sınırına ulaşıldı.")
            elif not _daily_quota().allows(1):
                st.error(DAILY_LIMIT_MSG)
            else:
                try:  # bağlantı testi de gerçek bir model isteğidir; gerçek istek sayısı oturum sayacına işlenir
                    result = _client(use_fallback_first).chat(
                        [{"role": "user", "content": "Yalnızca 'Bağlantı başarılı.' yaz."}], max_tokens=300)
                except LLMError as err:
                    _spend(_err_requests(err))
                    st.error(str(err))
                else:
                    _spend(result.http_requests)
                    st.success(result.content)
                    st.caption(f"{result.provider} · {result.latency_ms} ms")

try:
    corpus = _session_corpus()
except (OSError, ValueError, IngestError) as err:
    st.error(f"Örnek derlem yüklenemedi: {err}")
    st.stop()
for w in corpus.warnings:
    st.warning(w)

tab_docs, tab_qa, tab_an, tab_cmp = st.tabs(["📄 Makaleler", "💬 Soru-Cevap", "🔬 Analiz", "⚖️ Karşılaştır"])

with tab_docs:
    chunk_counts: dict[str, int] = {}
    for c in corpus.index.chunks:
        chunk_counts[c.doc_id] = chunk_counts.get(c.doc_id, 0) + 1
    st.dataframe(
        [{"Kaynak": d.source, "Dil": d.lang.upper(), "Sayfa": d.page_count,
          "Parça": chunk_counts.get(d.doc_id, 0), "Başlık": d.title} for d in corpus.documents.values()],
        hide_index=True, width="stretch",
    )
    st.subheader("PDF yükle")
    consent = st.checkbox(CONSENT_TEXT, key="consent")
    files = st.file_uploader(
        f"Makale PDF'i (en fazla {settings.max_upload_mb} MB, {settings.max_pages} sayfa; "
        f"oturum başına {settings.max_docs} makale)",
        accept_multiple_files=True, disabled=not consent or not _daily_quota().allows(1),
    )
    if not _daily_quota().allows(1):
        st.caption(DAILY_LIMIT_MSG)
    if consent and _handle_uploads(files, settings.max_upload_mb, settings.max_pages, settings.max_docs):
        st.rerun()  # tablo ve seçim listesi yeni makaleyle hemen güncellensin
    for kind, msg in st.session_state.upload_msgs:
        getattr(st, kind)(msg)
    st.session_state.upload_msgs = []
    if st.session_state.uploads:
        _edit_upload_titles()
    if st.session_state.uploads and st.button("Yüklenen makaleleri oturumdan kaldır"):
        st.session_state.uploads = {}
        st.session_state.seen_files = set()
        st.session_state.analyses = {}
        st.session_state.partial_analyses = {}
        for k in ("last_analysis", "last_comparison"):
            st.session_state.pop(k, None)
        st.rerun()
    st.caption("Yüklenen dosyalar yalnızca bu oturumun belleğinde tutulur, diske kaydedilmez ve "
               "oturum kapanınca silinir.")

with tab_qa:
    labels = {d.doc_id: _doc_label(d) for d in corpus.documents.values()}
    with st.form("qa_form"):
        selected = st.multiselect("Makaleler", list(labels), format_func=labels.get,
                                  placeholder="Soru sorulacak makaleleri seçin")
        question = st.text_area("Sorunuz", max_chars=MAX_QUESTION_CHARS,
                                placeholder="Örn. Bu çalışmada hangi veri seti kullanılmış ve kaç örnek içeriyor?")
        submitted = st.form_submit_button("Sor", type="primary")
    if submitted:
        # Yeni istek gönderildiği anda önceki cevap kaldırılır: istek başarısız olursa eski cevap
        # güncel cevap gibi görünmesin (manuel testte bulundu: Groq hatasından sonra Gemini cevabı kalıyordu).
        st.session_state.pop("last_answer", None)
        if st.session_state.requests >= settings.max_requests_per_session:
            st.error("Bu oturumun istek sınırına ulaşıldı. Kota koruması için yeni bir oturum açın.")
        elif not _daily_quota().allows(1):
            st.error(DAILY_LIMIT_MSG)
        else:
            try:
                with st.spinner("Kaynaklar aranıyor ve cevap hazırlanıyor..."):
                    st.session_state.last_answer = answer_question(
                        corpus, _client(use_fallback_first), question, selected)
            except QAInputError as err:
                st.warning(str(err))  # model çağrılmadı: sayaç değişmez
            except LLMError as err:
                _spend(_err_requests(err))  # başarısız, yeniden denenen ve yedeğe giden istekler dahil
                st.error(str(err))
            else:
                _spend(st.session_state.last_answer.http_requests)
    if "last_answer" in st.session_state:
        _render_answer(st.session_state.last_answer)

with tab_an:
    st.markdown("Seçilen makaleden 11 alan çıkarılır: amaç, araştırma soruları, yöntem, veri setleri, deney düzeni, "
                "metrikler, sonuçlar, bulgular, katkılar, sınırlılıklar ve sonuç. Her alan için makaleden ilgili "
                "bölümler getirilir (kaynakça hariç); her bilgi sayfa numaralı birebir alıntıyla gösterilir.")
    an_labels = {d.doc_id: _doc_label(d) for d in corpus.documents.values()}
    with st.form("analysis_form"):
        an_doc = st.selectbox("Makale", list(an_labels), format_func=an_labels.get, index=None,
                              placeholder="Analiz edilecek makaleyi seçin")
        st.caption(f"Bir analiz genellikle {len(ANALYSIS_GROUPS)} model isteği harcar (doğrulanamayan alan olursa "
                   f"en fazla {MAX_LLM_CALLS_PER_ANALYSIS}). Tamamlanan analiz bu oturumda saklanır ve yeniden "
                   "istek harcamadan gösterilir.")
        an_submitted = st.form_submit_button("Analiz et", type="primary")
    if an_submitted:
        st.session_state.pop("last_analysis", None)  # başarısız istekte eski analiz güncel gibi görünmesin
        if an_doc is None:
            st.warning("Lütfen bir makale seçin.")
        else:
            doc = corpus.documents[an_doc]
            # Önbellek anahtarı: makale, başlık (atıflarda görünür), sağlayıcı sırası ve istem sürümü
            key = (an_doc, doc.title, use_fallback_first, ANALYSIS_PROMPT)
            if key in st.session_state.analyses:
                st.session_state.last_analysis = (st.session_state.analyses[key], True, key)
            else:  # yarım kalmış analiz varsa yalnızca eksik alanlar istenir
                _run_analysis(corpus, an_doc, key, use_fallback_first, settings.max_requests_per_session)
    if "retry_key" in st.session_state:  # "Eksik alanları yeniden dene" tıklandı (önceki çalıştırmada)
        retry_key = st.session_state.pop("retry_key")
        st.session_state.pop("last_analysis", None)
        _run_analysis(corpus, retry_key[0], retry_key, use_fallback_first, settings.max_requests_per_session)
    last = st.session_state.get("last_analysis")
    if last and last[2] in st.session_state.partial_analyses and last[2][2] == use_fallback_first:
        missing = st.session_state.partial_analyses[last[2]].incomplete_fields
        if st.button(f"Eksik alanları yeniden dene ({len(missing)} alan)", key="retry_missing"):
            st.session_state.retry_key = last[2]
            st.rerun()
    if "last_analysis" in st.session_state:
        _render_analysis(*st.session_state.last_analysis[:2])

with tab_cmp:
    st.markdown(f"{MIN_COMPARE}–{MAX_COMPARE} makale seçin. Tablo, her makalenin tek makale analizinden kurulur; "
                "ardından bir model isteğiyle karşılaştırılabilirlik uyarıları ve makalelerden birebir alıntılı "
                "sayısal sonuçlar çıkarılır.")
    # K4 (manuel test 4 ve 5): st.multiselect'te bir etiketin ✕ düğmesi öğrencinin tarayıcısında tüm seçimi
    # siliyordu; Claude'un tarayıcısında 4 senaryoda yeniden üretilemedi (form içi/dışı, karşılaştırma öncesi/
    # sonrası). Seçim artık her makale için ayrı, anahtarlı bir onay kutusu: birini kaldırmak diğerlerinin durumuna
    # dokunamaz ve seçim her yeniden çalıştırmada session_state'te korunur.
    st.markdown("**Makaleler**")
    cmp_ids = list(corpus.documents)
    chosen_now = [d for d in cmp_ids if st.session_state.get(f"cmp_sel_{d}")]
    for d in cmp_ids:
        st.checkbox(_doc_label(corpus.documents[d]), key=f"cmp_sel_{d}",
                    disabled=len(chosen_now) >= MAX_COMPARE and d not in chosen_now)
    cmp_docs = [d for d in cmp_ids if st.session_state.get(f"cmp_sel_{d}")]
    st.caption(f"Seçili: {len(cmp_docs)} / en fazla {MAX_COMPARE}. Analizi bu oturumda yapılmamış her makale için önce "
               "analiz yapılır (yaklaşık 3 istek); karşılaştırmanın kendisi 1 istek harcar (çıktı sınırı aşılırsa "
               "küçültülmüş 1 yeniden deneme).")
    run_docs = None
    if st.button("Karşılaştır", type="primary", key="cmp_submit"):
        run_docs = list(cmp_docs)
    elif "cmp_retry" in st.session_state:  # "Yeniden dene" (önceki çalıştırmada tıklandı)
        run_docs = st.session_state.pop("cmp_retry")
    if run_docs is not None:
        _run_comparison(corpus, run_docs, use_fallback_first, settings.max_requests_per_session)
    if "cmp_error" in st.session_state:
        msg, failed_docs = st.session_state.cmp_error
        st.error(msg)
        if st.button("Yeniden dene", key="cmp_retry_btn"):
            st.session_state.cmp_retry = failed_docs
            st.session_state.pop("cmp_error", None)
            st.rerun()
    if "last_comparison" in st.session_state:
        cmp_last = st.session_state.last_comparison
        if any(n.startswith(MODEL_FAILED_NOTE) for n in cmp_last.notes):
            if st.button("Model uyarılarını yeniden dene (1 istek)", key="cmp_model_retry"):
                st.session_state.cmp_retry = list(cmp_last.doc_ids)
                st.rerun()
        _render_comparison(cmp_last)

# Sayaç en sonda çizilir: bu çalıştırmada yapılan istek de sayılmış olur.
remaining = max(0, settings.max_requests_per_session - st.session_state.requests)
st.sidebar.caption(f"Bu oturumda kalan istek hakkı: {remaining} / {settings.max_requests_per_session}")
if _daily_quota().enabled:
    st.sidebar.caption(f"Bugün uygulama genelinde kalan istek: {_daily_quota().remaining} / "
                       f"{settings.max_requests_per_day}")
