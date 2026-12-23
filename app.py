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
import re
import uuid

import streamlit as st

from researchpilot.analysis import (GROUPS as ANALYSIS_GROUPS, MAX_LLM_CALLS_PER_ANALYSIS,
                                    PROMPT_VERSION as ANALYSIS_PROMPT, AnalysisError, analyze_paper)
from researchpilot.compare import (MODEL_FAILED_NOTE, PROMPT_VERSION as COMPARE_PROMPT, CompareError,
                                   compare_papers, shown_metric_warning, value_metrics)
from researchpilot.config import ConfigError, ProviderConfig, Settings, load_settings, secrets_to_env
from researchpilot.corpus import EMBED_CACHE, Corpus, build_corpus, load_sample_documents
from researchpilot.embeddings import Embedder
from researchpilot.ingest import TITLE_MAX_CHARS, Document, IngestError, load_pdf
from researchpilot.llm import CallUsage, LLMClient, LLMError
from researchpilot.qa import MAX_QUESTION_CHARS, PROMPT_VERSION as QA_PROMPT, QAInputError, answer_question
from researchpilot.quota import DAILY_LIMIT_MSG, DailyQuota
from researchpilot.schemas import (ANALYSIS_FIELDS, MAX_COMPARE, MIN_COMPARE, NOT_FOUND_TEXT, Comparison,
                                   PaperAnalysis, QAAnswer, check_no_superiority)
from researchpilot.security import safe_markdown as md
from researchpilot.tracing import TraceRecord, write_trace

log = logging.getLogger("researchpilot.app")
# RT-09: küçük bir PDF açılınca milyonlarca karaktere büyüyüp günlük gömme kotasını tüketebilir. En uzun örnek
# makale yaklaşık 55 bin karakterdir.
MAX_DOC_CHARS = 600_000

st.set_page_config(page_title="ResearchPilot", page_icon=":material/auto_stories:", layout="wide",
                   initial_sidebar_state=256)

# Tek stil bloğu; kullanıcı/model metni girmez. Streamlit'in iç adları ileride değişirse uygulama çalışmaya devam eder,
# yalnız bu ayrıntılar varsayılana döner (yükleme kutusunun İngilizce metni dahil).
st.html("""<style>
.stMainBlockContainer {max-width:1240px; padding-top:4.25rem; padding-bottom:3rem;}
.stMainBlockContainer [data-testid="stVerticalBlock"] {gap:.7rem;}
[class*="st-key-kart"] {background:#FFFFFF; box-shadow:0 1px 2px rgba(15,23,42,.05);}
[class*="st-key-kart_mak"] {padding:.7rem .9rem; gap:.35rem !important;}
[class*="st-key-kart_an_"] {padding:.8rem 1rem;}
[data-testid="stCaptionContainer"] {opacity:1; color:#475569;}
[data-testid="stCaptionContainer"] p {color:inherit;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {color:#CBD5E1;}
blockquote, blockquote p {color:#475569 !important; opacity:1 !important;}
.stTabs [role="tablist"] {gap:2rem;}
.stTabs [role="tab"] p {font-size:1rem; font-weight:600;}
.stCheckbox .stMarkdownEllipsis, .stCheckbox .stMarkdownEllipsis p {white-space:normal; overflow:visible;}
.stCheckbox label > span:not(:has(:checked)) + div {border-color:#64748B;}
[class*="st-key-secim"] {gap:.25rem !important;}
[class*="st-key-secim"] .stCheckbox {width:100%; padding:.4rem .6rem; border-radius:.5rem; border:1px solid transparent;}
[class*="st-key-secim"] .stCheckbox:has(:checked) {background:#EEF2FF; border-color:#C7D2FE;}
[data-testid="stFileUploaderDropzone"] {border:2px dashed #818CF8; background:#EEF2FF;}
[data-testid="stFileUploaderDropzone"] button p, [data-testid="stFileUploaderDropzoneInstructions"] span {font-size:0;}
[data-testid="stFileUploaderDropzone"] button p::after {content:"PDF seç"; font-size:1rem;}
[data-testid="stFileUploaderDropzoneInstructions"] span::after {content:"ya da dosyayı buraya sürükleyin"; font-size:.875rem;}
.st-key-sor_alani button[kind="primaryFormSubmit"] p {font-size:1.05rem; font-weight:600;}
.st-key-kart_cevap [data-testid="stMarkdownContainer"] p {line-height:1.75;}
[class*="st-key-grup"] {border-left:4px solid #4F46E5; padding-left:.8rem; gap:0 !important; margin-top:.6rem;}
div:has(> .st-key-an_gezinti) {position:sticky; top:3.5rem; z-index:20;}
.st-key-an_gezinti {background:#F8FAFC; padding:.5rem 0; border-bottom:1px solid #E2E8F0;}
.stMainBlockContainer h2 {scroll-margin-top:8rem; padding-top:.5rem;}
[class*="st-key-kart"] h2, [class*="st-key-kart"] h3, [class*="st-key-grup"] h2 {padding-top:0;}
[data-testid="stSidebarHeader"] {margin-bottom:0; height:3.5rem;}
[class*="st-key-kr_baslik"] .stMarkdownBadge, [class*="st-key-kart_kr_sayi"] .stMarkdownBadge,
[class*="st-key-kr_mobil"] .stMarkdownBadge, [class*="st-key-kr_rozet"] .stMarkdownBadge {background:#4F46E5 !important; color:#FFFFFF !important;}
.st-key-kr_baslik {background:#EEF2FF; border-radius:.5rem; padding:.7rem .8rem;}
[class*="st-key-kr_satir"] {padding:.55rem .8rem; border-top:1px solid #E2E8F0;}
[class*="st-key-kr_satir"] [data-testid="stVerticalBlock"], [class*="st-key-kr_satir"] {gap:.25rem !important;}
[class*="st-key-kr_mobil"] {display:none;}
[data-testid="stCode"] div:has(> div > [data-testid="stElementToolbarButton"]) {
  opacity:1 !important; visibility:visible !important;}
@media (max-width:640px) {
  .stTabs [role="tablist"] {gap:1.25rem;}
  [class*="st-key-kr_mobil"] {display:flex;}
  div:has(> .st-key-an_gezinti) {position:static;}
}
</style>""")

_LOGO = ('<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="32" viewBox="0 0 {w} 32">'
         '<rect width="32" height="32" rx="8" fill="#4F46E5"/><g fill="none" stroke="#fff" stroke-width="2" '
         'stroke-linecap="round" stroke-linejoin="round"><path d="M16 11v13M16 11C14 9.400 11 9 8 9v12.500c3 0 6 .5 8 2.500'
         'M16 11c2-1.600 5-2 8-2v12.500c-3 0-6 .5-8 2.500"/></g>{t}</svg>')
_YAZI = ('<text x="42" y="22" font-family="Segoe UI,system-ui,Roboto,sans-serif" font-size="18" font-weight="600" '
         'fill="{c}">ResearchPilot</text>')
st.logo(_LOGO.format(w=170, t=_YAZI.format(c="#F8FAFC")), size="large",
        icon_image=_LOGO.format(w=170, t=_YAZI.format(c="#0F172A")))

LANGS = {"tr": "Türkçe", "en": "İngilizce"}
DRAFT_NOTE = "Yapay zekâ tarafından üretilmiş taslaktır. Kullanmadan önce atıfları makaleden doğrulayın."
QUOTE_NOTE = ("Gösterilen alıntılar ve sayfa numaraları kaynakta otomatik olarak doğrulandı. Cevaptaki her cümle ayrıca "
              "doğrulanmadı; önemli bilgileri alıntıyla karşılaştırın.")
# durum → (rozet metni, simge, renk, rozetin altındaki açıklama). "Kanıtla destekleniyor" denmez: denetlenen şey alıntıdır, cevabın her cümlesi değil.
EVIDENCE_LABELS = {
    "destekli": ("Alıntılar kaynakta bulundu", ":material/format_quote:", "green", ""),
    "kısmi": ("Kısmen yanıtlandı", ":material/warning:", "orange",
              "Sorunun bir kısmı için seçili makalelerde bilgi bulunamadı."),
    "yetersiz": ("Yeterli kanıt bulunamadı", ":material/info:", "gray",
                  "Seçili makalelerde bu soruyu yanıtlayacak yeterli bilgi bulunamadı."),
}
SAMPLE_QUESTIONS = ("Hangi veri seti kullanılmış?", "Yöntem nasıl çalışıyor?", "Hangi sınırlılıklar belirtilmiş?")
# Analiz sayfasının bölümleri: başlık → (sayfa içi bağlantı, alanlar)
SECTIONS = {
    "Amaç ve kapsam": ("an-amac", ("objective", "research_questions", "contributions")),
    "Yöntem ve veri": ("an-yontem", ("methodology", "datasets", "experimental_setup", "metrics")),
    "Bulgular": ("an-bulgular", ("results", "findings")),
    "Sonuç ve sınırlılıklar": ("an-sonuc", ("conclusion", "limitations")),
}
STATUS_BADGES = {"bulunamadı": ":gray-badge[:material/remove: Bulunamadı]",
                 "doğrulanamadı": ":orange-badge[:material/warning: Doğrulanamadı]",
                 "alınamadı": ":red-badge[:material/error: Alınamadı]"}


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


def _trace(operation: str, status: str, **fields) -> None:
    """İşlemi bu oturumun izlerine ve günlük iz dosyasına ekle (metin yok: bkz. researchpilot/tracing.py)."""
    record = TraceRecord(session=st.session_state.session_id, operation=operation, status=status, **fields)
    st.session_state.traces.append(record)
    write_trace(record)


def _trace_error(operation: str, usage, kind: str, active, **fields) -> None:
    u = usage or CallUsage()
    _trace(operation, "hata", provider=active.name, model=active.model, requests=u.http_requests,
           input_tokens=u.input_tokens, output_tokens=u.output_tokens, latency_ms=u.latency_ms,
           error_kind=kind, **fields)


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
        with st.spinner("Makaleler hazırlanıyor: metin parçalarına ayrılıyor ve aranabilir hale getiriliyor..."):
            st.session_state.corpus = build_corpus(docs, _session_embedder())
        st.session_state.corpus_key = key
    return st.session_state.corpus


def _on_upload(max_mb: int, max_pages: int, max_docs: int) -> None:
    """Yükleme kutusunun geri çağırması: dosyaları oturuma ekler, sonra kutuyu boşaltır.

    Kutu dosyaları tuttuğu sürece kaldırılan makale bir sonraki çalıştırmada yeniden ekleniyordu. Artık tek liste
    `uploads`'tır; kutunun anahtarı değiştiği için içinde dosya (ve ✕ düğmesi) kalmaz. Geri çağırma betikten önce
    çalıştığından tablo ve seçim listeleri aynı çalıştırmada güncel çizilir; `st.rerun()` gerekmez.
    """
    files = st.session_state.get(_uploader_key()) or []
    if not files or not st.session_state.get("consent"):  # KK4: onay yoksa işlenmez
        return
    st.session_state.uploader_round += 1
    for f in files:
        name = md(f.name)
        if len(st.session_state.uploads) >= max_docs:
            st.session_state.upload_msgs.append(("error", f"'{name}': en fazla {max_docs} makale yüklenebilir."))
            continue
        try:
            doc = load_pdf(f.getvalue(), f.name, max_mb=max_mb, max_pages=max_pages)
        except IngestError as err:
            st.session_state.upload_msgs.append(("error", md(str(err))))
            continue
        except Exception as exc:  # noqa: BLE001 — RT-08: zararlı PDF pypdf sınırını aşınca bütün ekran çöküyordu
            log.warning("PDF işlenemedi: %s", type(exc).__name__)
            st.session_state.upload_msgs.append(("error", f"'{name}' güvenli biçimde okunamadı; dosya bozuk veya "
                                                          "olağan dışı büyük içerikli olabilir."))
            continue
        if sum(len(p.text) for p in doc.pages) > MAX_DOC_CHARS:
            st.session_state.upload_msgs.append(("error", f"'{name}' çok fazla metin içeriyor; en fazla "
                                                          f"{_num(MAX_DOC_CHARS)} karakter işlenebilir."))
            continue
        if doc.doc_id in st.session_state.uploads or doc.doc_id in {d.doc_id for d in _sample_documents()}:
            st.session_state.upload_msgs.append(("info", f"'{name}' zaten listede."))
            continue
        st.session_state.uploads[doc.doc_id] = doc
        st.session_state.upload_msgs.append(("success", f"'{name}' eklendi ({doc.page_count} sayfa)."))


def _uploader_key() -> str:
    return f"uploader_{st.session_state.uploader_round}"


def _remove_uploads(doc_ids: list[str]) -> None:
    """Yalnız verilen makaleleri ve onlardan türeyen her şeyi (gömme, analiz, cevap, seçim) oturumdan siler."""
    state, gone = st.session_state, set(doc_ids)
    if "corpus" in state and "embedder" in state:
        kept = {c.text for c in state.corpus.index.chunks if c.doc_id not in gone}
        state.embedder.forget([c.text for c in state.corpus.index.chunks if c.doc_id in gone and c.text not in kept])
    for d in gone:
        state.uploads.pop(d, None)
        for prefix in ("title_", "qa_sel_", "cmp_sel_"):
            state.pop(f"{prefix}{d}", None)
    for store in (state.analyses, state.partial_analyses):
        for key in [k for k in store if k[0] in gone]:
            del store[key]
    ans, an, cmp = (state.get(k) for k in ("last_answer", "last_analysis", "last_comparison"))
    if ans and gone & ({c.doc_id for c in ans.citations} | {r["doc_id"] for r in ans.retrieved}
                       | set(state.last_answer_docs)):
        del state["last_answer"]
    if an and an[2][0] in gone:
        del state["last_analysis"]
    if cmp and gone & set(cmp.doc_ids):
        del state["last_comparison"]
    if "cmp_error" in state and gone & set(state.cmp_error[1]):
        del state["cmp_error"]
    if "an_error" in state and state.an_error[1][0] in gone:
        del state["an_error"]


TITLE_SOURCE_NOTES = {
    "pdf-düzen": "Başlık, ilk sayfadaki en büyük yazıdan otomatik bulundu. Yanlışsa Düzenle ile değiştirin.",
    "pdf-bilgi": "Başlık, PDF'in bilgi alanından alındı. Yanlışsa Düzenle ile değiştirin.",
    "dosya-adı": "Güvenilir bir başlık bulunamadı; dosya adı kullanılıyor. Lütfen Düzenle ile makalenin başlığını yazın.",
    "kullanıcı": "Başlık sizin tarafınızdan düzenlendi.",
}


def _on_title_change(doc_id: str) -> None:
    doc, new = st.session_state.uploads.get(doc_id), st.session_state[f"title_{doc_id}"].strip()
    if doc and new and new != doc.title:
        st.session_state.uploads[doc_id] = dataclasses.replace(doc, title=new, title_source="kullanıcı")


# ------------------------------------------------------------------ ortak görünüm parçaları

def _page_header(title: str, text: str) -> None:
    st.title(title, anchor=False)
    st.caption(text)


def _empty(icon: str, title: str, text: str) -> None:
    with st.container(border=True, key=f"kart_bos_{icon}", horizontal_alignment="center"):
        st.markdown(f":gray[:material/{icon}:] **{title}**", width="content")
        st.caption(text, width="content")


def _num(x: int) -> str:
    return f"{x:,}".replace(",", ".")


def _sec(ms: int) -> str:
    return f"{ms / 1000:.1f}".replace(".", ",")


def _quotes(citations, with_page: bool = True) -> None:
    for c in citations:
        st.markdown(f"> {md(c.quote)}")
        if with_page:
            st.caption(f"Sayfa {c.page}")


def _pages(citations) -> str:
    return ", ".join(map(str, sorted({c.page for c in citations})))


def _with_badges(text: str, valid: set[str]) -> str:
    """Metin önce güvenli hale getirilir, SONRA yalnız doğrulanmış kaynak kimlikleri ([K1] veya [K1, K2]) rozet olur."""
    def badge(m: re.Match) -> str:
        ids = re.findall(r"K\d+", m[1])
        return " ".join(f":blue-badge[{i}]" for i in ids) if set(ids) <= valid else m[0]
    return re.sub(r"\\\[(K\d+(?:\s*[,;]\s*K\d+)*)\\\](?![({])", badge, md(text))


def _results_text(text: str) -> str:
    """Deneysel sonuçlar: cümle cümle liste, metinde zaten yazan yüzdeler kalın. Sayı üretilmez veya değiştirilmez."""
    lines = [md(c) for c in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])", text)]
    if "*" not in text and "`" not in text:
        lines = [re.sub(r"%\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?%", r"**\g<0>**", c) for c in lines]
    return "\n".join(f"- {c}" for c in lines) if len(lines) > 1 else lines[0]


def _copy_box(text: str, key: str) -> None:
    """Ek bağımlılık ve JavaScript yok: st.code'un kendi kopyala düğmesi. Metin kod olarak durur, Markdown çalışmaz."""
    with st.popover("Kopyala", icon=":material/content_copy:", key=key):
        st.caption("Kutunun sağ üstündeki simgeyle tamamını kopyalayın.")
        st.code(text, language=None, wrap_lines=True, height=260)


def _usage_note(fallback_used: bool) -> None:
    if fallback_used:
        st.caption(":material/swap_horiz: Birincil sağlayıcı yanıt vermediği için yedek sağlayıcı kullanıldı.")


def _paper_checkboxes(prefix: str, corpus: Corpus, limit: int | None = None) -> list[str]:
    """Her makale için ayrı onay kutusu; seçili kimlikleri döndürür.

    K4 (manuel test 4 ve 5): `st.multiselect`'te bir etiketin ✕ düğmesi öğrencinin tarayıcısında tüm seçimi siliyordu.
    Ayrı ve anahtarlı kutularda birini kaldırmak diğerlerinin durumuna dokunamaz.
    """
    ids = list(corpus.documents)
    full = limit is not None and sum(bool(st.session_state.get(f"{prefix}{d}")) for d in ids) >= limit
    with st.container(key=f"secim_{prefix}"):
        for d in ids:
            st.checkbox(md(_doc_label(corpus.documents[d])), key=f"{prefix}{d}",
                        disabled=full and not st.session_state.get(f"{prefix}{d}"))
    return [d for d in ids if st.session_state.get(f"{prefix}{d}")]


def _doc_label(doc: Document) -> str:
    title = doc.title if len(doc.title) <= 90 else doc.title[:87] + "..."
    return f"{title} ({LANGS.get(doc.lang, doc.lang.upper())}, {doc.page_count} sayfa)"


def _render_library(corpus: Corpus) -> None:
    """Makale kartları; yalnız kullanıcının yükledikleri düzenlenebilir ve kaldırılabilir."""
    chunk_counts: dict[str, int] = {}
    for c in corpus.index.chunks:
        chunk_counts[c.doc_id] = chunk_counts.get(c.doc_id, 0) + 1
    st.header(f"Kütüphane ({len(corpus.documents)})", anchor=False)
    for doc_id, doc in corpus.documents.items():
        mine = doc_id in st.session_state.uploads
        with st.container(border=True, key=f"kart_mak_{doc_id}"):
            st.markdown(f"**{md(doc.title)}**")
            with st.container(horizontal=True, vertical_alignment="center", gap="small"):
                st.badge("Yüklediğiniz" if mine else "Örnek", color="blue" if mine else "gray",
                         icon=":material/upload_file:" if mine else ":material/menu_book:")
                st.caption(f"{LANGS.get(doc.lang, doc.lang.upper())} · {doc.page_count} sayfa · "
                           f"{chunk_counts.get(doc_id, 0)} metin parçası", width="content")
                if mine:
                    with st.popover("Düzenle", icon=":material/edit:", type="tertiary", key=f"edit_{doc_id}"):
                        st.text_input(f"Başlık · {md(doc.filename)}", value=doc.title, max_chars=TITLE_MAX_CHARS,
                                      key=f"title_{doc_id}", on_change=_on_title_change, args=(doc_id,))
                        st.caption("Değiştirmek için yazıp Enter'a basın.")
                    st.button("Kaldır", key=f"remove_{doc_id}", icon=":material/delete:", type="tertiary",
                              on_click=_remove_uploads, args=([doc_id],),
                              help="Yalnız bu makaleyi ve ondan üretilen sonuçları oturumdan siler.")
            if mine:
                note = TITLE_SOURCE_NOTES.get(doc.title_source, "")
                (st.warning if doc.title_source == "dosya-adı" else st.caption)(note)
    if len(st.session_state.uploads) > 1:
        st.button("Yüklenen makalelerin tümünü kaldır", key="remove_all", icon=":material/delete_sweep:",
                  on_click=_remove_uploads, args=(list(st.session_state.uploads),))


# Soru-cevap uyarıları (redteam RT-10, RT-05, RT-04). Yalnız BİLGİLENDİRİR: cevabı değiştirmez, gizlemez, reddetmez.
# Uyarı çıkmaması cevabın doğru olduğunu göstermez; sayı içermeyen yanlış cümle yakalanmaz.
_NUM = re.compile(r"(?<![\w.,])(?<![^\W\d_][-–])\d+(?:[.,]\d+)*(?!\w)")
_PAGE_LIST = r"\d+(?:\s*(?:[-–,]|ve)\s*\d+)*"
_PAGE_REF = re.compile(rf"\bsayfa(?:lar)?(?:da|sı|sında|ları|larında)?\s+({_PAGE_LIST})"
                       rf"|\b({_PAGE_LIST})(?:\.|['’]?(?:inci|ıncı|uncu|üncü|nci|ncı))\s*sayfa(?!l[ıi])"
                       rf"|\bs\.\s*({_PAGE_LIST})", re.IGNORECASE)


_SPACED = re.compile(r"(?<![\d.,])\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?!\d)")  # "150 000" → "150000"


def _join_thousands(text: str) -> str:
    return _SPACED.sub(lambda m: re.sub(r"\s", "", m[0]), text)


def _num_forms(token: str) -> set[str]:
    """'0,910' ve '0.91' aynı sayıdır; '1.250' hem 1,25 hem 1250 olabilir (binlik ayırıcı)."""
    forms = {re.sub(r"[.,]", "", token)} if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", token) else set()
    if len(re.findall(r"[.,]", token)) <= 1:
        forms.add(str(float(token.replace(",", "."))))
    return forms | {token}


def _unquoted_numbers(ans: QAAnswer) -> list[str]:
    known: set[str] = set()
    for c in ans.citations:
        for t in re.findall(r"\d+(?:[.,]\d+)*", re.sub(r"(?<!\d)([.,]\d)", r"0\1", _join_thousands(f"{c.quote} {c.doc_title}"))):
            known |= _num_forms(t)
    text = _join_thousands(_PAGE_REF.sub(" ", re.sub(r"\[[^\[\]]*\]", " ", ans.answer)))
    out = []
    for m in _NUM.finditer(text):
        percent = re.search(r"(%|yüzde)\s*$", text[:m.start()], re.IGNORECASE) or text[m.end():].lstrip().startswith("%")
        # "3 model" gibi küçük sayımlar kaynakta yazıyla geçebilir; liste numaraları da buraya düşer.
        forms = _num_forms(m[0])
        if percent and len(re.findall(r"[.,]", m[0])) <= 1:  # kaynaktaki 0.86, cevapta %86 yazılabilir
            forms.add(str(round(float(m[0].replace(",", ".")) / 100, 6)))
        if (percent or not m[0].isdigit() or int(m[0]) > 10) and not forms & known:
            out.append(m[0])
    return list(dict.fromkeys(out))


def _uncited_pages(ans: QAAnswer) -> list[str]:
    cited, out = {c.page for c in ans.citations}, []
    for m in _PAGE_REF.finditer(f"{ans.answer}\n{ans.interpretation or ''}"):
        for a, b in re.findall(r"(\d+)(?:\s*[-–]\s*(\d+))?", m[1] or m[2] or m[3]):
            if not any(int(a) <= p <= int(b or a) for p in cited):
                out.append(f"{a}-{b}" if b else a)
    return list(dict.fromkeys(out))


def _answer_alerts(ans: QAAnswer, n_papers: int) -> list[str]:
    alerts = []
    if ans.citations and (nums := _unquoted_numbers(ans)):
        alerts.append(f"Cevaptaki şu sayılar gösterilen alıntılarda geçmiyor: {'; '.join(nums)}. Kullanmadan önce "
                      "makaleden kontrol edin.")
    if n_papers > 1:  # tek makalede "en iyi model hangisi?" meşru bir sorudur
        try:
            check_no_superiority(f"{ans.answer}\n{ans.interpretation or ''}")
        except ValueError:
            alerts.append("Cevapta bir üstünlük ifadesi var. Bunun makalenin kendi bulgusu olup olmadığını alıntıdan "
                          "kontrol edin; farklı veri setleriyle alınan sonuçlar makaleleri sıralamaya yetmez.")
    if pages := _uncited_pages(ans):
        alerts.append(f"Cevap metninde geçen şu sayfa numaraları kaynak kartlarıyla eşleşmiyor: {', '.join(pages)}. "
                      "Kaynaklar bölümündeki sayfaları esas alın.")
    return alerts


def _render_answer(ans: QAAnswer, titles: list[str]) -> None:
    grouped: dict[str, dict[str, list]] = {}  # makale başlığı → kaynak kimliği → alıntılar
    for c in ans.citations:
        grouped.setdefault(c.doc_title, {}).setdefault(c.source_id, []).append(c)
    valid = {c.source_id for c in ans.citations}
    alerts = _answer_alerts(ans, len(titles))
    with st.container(border=True, key="kart_cevap"):
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            label, icon, color, note = EVIDENCE_LABELS[ans.evidence_status]
            st.badge(label, icon=icon, color=color)
            sources = "\n".join(f"[{c.source_id}] {c.doc_title}, sayfa {c.page}: \"{c.quote}\"" for c in ans.citations)
            _copy_box("\n\n".join(p for p in (
                f"Soru: {ans.question}", f"Cevap: {ans.answer}",
                f"Model yorumu (makalelerde açıkça yazmıyor): {ans.interpretation}" if ans.interpretation else "",
                *(f"Uyarı: {a}" for a in alerts),
                f"Kaynaklar:\n{sources}" if sources else "", DRAFT_NOTE) if p), "copy_qa")
        if note or ans.citations:
            st.caption(" ".join(x for x in (note, QUOTE_NOTE if ans.citations else "") if x))
        st.markdown(_with_badges(ans.answer, valid))
        if ans.interpretation:
            st.info(f"**Model yorumu (makalelerde açıkça yazmıyor):** {_with_badges(ans.interpretation, valid)}")
        for w in alerts + ans.warnings:
            st.warning(md(w), icon=":material/warning:")
        if grouped:
            st.header("Kaynaklar", anchor=False)
            first = True
            for title, by_source in grouped.items():
                st.markdown(f":blue[:material/description:] **{md(title)}**")
                for sid, items in by_source.items():  # aynı kaynaktan birden fazla alıntı tek satırda
                    with st.expander(f":blue-badge[{sid}] Sayfa {items[0].page} · {len(items)} alıntı", expanded=first):
                        _quotes(items, with_page=False)
                    first = False
        if titles:
            st.caption("Sorulan makaleler: " + " · ".join(md(t) for t in titles))
        _usage_note(ans.fallback_used)
        if ans.provider:
            st.caption(f"{md(ans.provider)} · {_num(ans.input_tokens)} girdi, {_num(ans.output_tokens)} çıktı token · "
                       f"{_sec(ans.latency_ms)} sn")
        st.caption(DRAFT_NOTE)


def _render_field(key: str, f) -> None:
    if f.status == "bulundu":
        st.markdown(_results_text(f.value) if key == "results" else md(f.value))
        return
    st.markdown(STATUS_BADGES[f.status])


def _render_analysis(an: PaperAnalysis, from_cache: bool) -> None:
    counts = {k: sum(f.status == k for f in an.fields.values())
              for k in ("bulundu", "bulunamadı", "doğrulanamadı", "alınamadı")}
    name_col, copy_col = st.columns([4, 1], vertical_alignment="center")
    name_col.header(md(an.doc_title), anchor=False)
    with copy_col:
        _copy_box("\n\n".join([an.doc_title] + [
            f"{ANALYSIS_FIELDS[k]}: " + (f"{an.fields[k].value} (sayfa {_pages(an.fields[k].citations)})"
                                         if an.fields[k].status == "bulundu" else an.fields[k].status)
            for _, keys in SECTIONS.values() for k in keys] + [DRAFT_NOTE]), "copy_an")
    with st.container(horizontal=True, gap="small", vertical_alignment="center"):
        st.badge(f"Toplam {len(an.fields)} alan", color="blue")
        st.badge(f"{counts['bulundu']} bulundu", icon=":material/check_circle:", color="green")
        for k, icon, color in (("bulunamadı", "remove", "gray"), ("doğrulanamadı", "warning", "orange"),
                               ("alınamadı", "error", "red")):
            if counts[k]:
                st.badge(f"{counts[k]} {k}", icon=f":material/{icon}:", color=color)
    st.caption("Bu sayılar kaç alan için bilgi çıkarıldığını gösterir; analizin doğruluk puanı değildir. Makalenin tamamı "
               "değil, her alan için getirilen bölümler incelenir.")
    if from_cache:
        st.caption(":material/history: Bu oturumda saklanan analiz gösteriliyor; yeni istek harcanmadı.")
    _usage_note(an.fallback_used)
    for w in an.warnings:
        st.warning(md(w), icon=":material/warning:")
    with st.container(key="an_gezinti"):
        st.markdown("Bölüme git: " + "  ·  ".join(f"[{s}](#{a})" for s, (a, _) in SECTIONS.items()))
    for section, (anchor, keys) in SECTIONS.items():
        with st.container(key=f"grup_{anchor}"):
            st.header(section, anchor=anchor)
            st.caption(f"{len(keys)} alan, {sum(an.fields[k].status == 'bulundu' for k in keys)} bulundu")
        for key in keys:
            f = an.fields[key]
            with st.container(border=True, key=f"kart_an_{key}"):
                a, b = st.columns([1, 4])
                a.markdown(f"**{ANALYSIS_FIELDS[key]}**")
                with b:
                    _render_field(key, f)
                    if f.status == "bulundu":
                        with st.expander(f"Kaynaklar · sayfa {_pages(f.citations)}"):
                            _quotes(f.citations)
                    elif f.status == "bulunamadı":
                        st.caption(f"{NOT_FOUND_TEXT} (incelenen sayfalar: {', '.join(map(str, f.pages_examined)) or '-'}) "
                                   "Bilgi makalenin başka bir yerinde olabilir; Soru-Cevap sekmesinden sorabilirsiniz.")
                    elif f.status == "doğrulanamadı":
                        st.caption("Model bir bilgi verdi ama alıntısı makalede birebir bulunamadı. Bu yüzden bilgi "
                                   "gösterilmiyor.")
                    else:
                        st.caption("Model isteği başarısız olduğu için bu alan alınamadı.")
    with st.expander("Teknik ayrıntılar"):
        st.caption(f"{md(', '.join(an.providers)) or '-'} · {md(', '.join(an.models)) or '-'} · {an.llm_requests} istek "
                   f"({an.correction_calls} düzeltme, {an.failed_calls} başarısız, {an.rate_limited} hız sınırı) · "
                   f"{_num(an.input_tokens)} girdi, {_num(an.output_tokens)} çıktı token · {_sec(an.latency_ms)} sn")
    st.caption(DRAFT_NOTE)


def _run_analysis(corpus: Corpus, doc_id: str, cache_key: tuple, use_fallback_first: bool, max_requests: int,
                  active: ProviderConfig) -> None:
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
    with st.status("**Makale analiz ediliyor**", expanded=True) as status:
        bar = st.progress(0.0)
        st.caption("İşlem bitene kadar bu sayfayı açık tutun.")

        def progress(step: int, total: int, label: str) -> None:
            bar.progress((step - 1) / total, f"Adım {step} / {total}")
            st.write(f"Adım {step}/{total}: {md(label)}")
        try:
            result = analyze_paper(corpus, _client(use_fallback_first), doc_id, previous=previous,
                                   on_progress=progress)
        except AnalysisError as err:
            _spend(err.usage.http_requests)  # başarısız istekler de kotadan düşer
            _trace_error("analiz", err.usage, "analiz_hatası", active, documents=1, prompt_version=ANALYSIS_PROMPT)
            status.update(label="Analiz başarısız oldu", state="error")
            st.session_state.an_error = (str(err), cache_key)
            return
        status.update(label="Analiz tamamlandı" if result.complete else "Analiz eksik tamamlandı",
                      state="complete" if result.complete else "error", expanded=False)
    def new(name: str) -> int:  # yeniden denemede alanlar önceki denemeyi de içerir: yalnız bu işlemin payı
        return getattr(result, name) - (getattr(previous, name) if previous else 0)
    _spend(new("llm_requests"))
    _trace("analiz", "başarılı" if result.complete else "eksik", provider=", ".join(result.providers),
           model=", ".join(result.models), prompt_version=ANALYSIS_PROMPT, documents=1, requests=new("llm_requests"),
           input_tokens=new("input_tokens"), output_tokens=new("output_tokens"), latency_ms=new("latency_ms"),
           fallback_used=result.fallback_used)
    if result.complete:
        st.session_state.analyses[cache_key] = result
        st.session_state.partial_analyses.pop(cache_key, None)
    else:  # eksik analiz önbelleğe alınmaz; yalnızca eksik alanlar yeniden denenebilsin diye saklanır
        st.session_state.partial_analyses[cache_key] = result
    st.session_state.last_analysis = (result, False, cache_key)


def _run_comparison(corpus: Corpus, doc_ids: list[str], use_fallback_first: bool, max_requests: int,
                    active: ProviderConfig) -> None:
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

    with st.status("**Makaleler karşılaştırılıyor**", expanded=True) as status:
        bar = st.progress(0.0)
        st.caption("İşlem bitene kadar bu sayfayı açık tutun.")

        def cmp_progress(step: int, total: int, label: str) -> None:
            bar.progress((step - 1) / total, f"Adım {step} / {total}")
            st.write(f"Adım {step}/{total}: {md(label)}")
        try:
            cmp, new = compare_papers(corpus, _client(use_fallback_first), doc_ids, known, on_progress=cmp_progress)
        except CompareError as err:
            _spend(err.usage.http_requests)   # başarısız istekler de sayılır
            _trace_error("karşılaştırma", err.usage, "karşılaştırma_hatası", active, documents=len(doc_ids),
                         prompt_version=COMPARE_PROMPT)
            keep(err.analyses)
            status.update(label="Karşılaştırma başarısız oldu", state="error")
            saved = f" Tamamlanan {len(err.analyses)} analiz saklandı; yeniden denemede tekrar istenmez." \
                if err.analyses else ""
            st.session_state.cmp_error = (f"{err}{saved}", doc_ids)
        except Exception as exc:  # noqa: BLE001 — K2: kullanıcıya ham traceback gösterilmez
            log.error("Karşılaştırmada beklenmeyen hata: %s", type(exc).__name__)
            _trace_error("karşılaştırma", None, "beklenmeyen", active, documents=len(doc_ids),
                         prompt_version=COMPARE_PROMPT)
            status.update(label="Karşılaştırma başarısız oldu", state="error")
            st.session_state.cmp_error = ("Karşılaştırma beklenmeyen bir nedenle tamamlanamadı. Lütfen tekrar "
                                          "deneyin; sorun sürerse diğer sağlayıcıyı seçin.", doc_ids)
        else:
            _spend(cmp.llm_requests)
            _trace("karşılaştırma", "eksik" if cmp.failed_calls else "başarılı", provider=", ".join(cmp.providers),
                   model=", ".join(cmp.models), prompt_version=COMPARE_PROMPT, documents=len(doc_ids),
                   requests=cmp.llm_requests, input_tokens=cmp.input_tokens, output_tokens=cmp.output_tokens,
                   latency_ms=cmp.latency_ms, fallback_used=cmp.fallback_used)
            keep(new)
            st.session_state.last_comparison = cmp
            status.update(label="Karşılaştırma tamamlandı", state="complete", expanded=False)


def _render_metrics(cmp: Comparison) -> None:
    """Sayısal sonuç kartları; sayıların karşılaştırılamayacağını söyleyen uyarı kartların hemen üstündedir."""
    st.header("Makalelerin raporladığı sayısal sonuçlar", anchor=False)
    if not cmp.metric_values:
        st.caption("Doğrulanmış sayısal sonuç gösterilemiyor. Bu, makalelerde sayı olmadığı anlamına gelmez.")
        return
    shown = shown_metric_warning(cmp.metric_values)
    others = {w.aspect for w in cmp.warnings if w.aspect in ("veri seti", "deney düzeni") or
              (w.aspect == "metrik" and not shown)}
    if shown:
        st.warning("**Metrikler farklı:** " + md(shown["text"]) + " Büyük sayı daha iyi makale anlamına gelmez.",
                   icon=":material/warning:")
    if others:
        st.warning(f"**Doğrudan karşılaştırmayın:** {', '.join(sorted(others))} için yukarıda uyarı var. Bu değerler farklı "
                   "koşullarda elde edilmiş olabilir.", icon=":material/warning:")
    title_of = {cmp.labels[d]: cmp.titles[d] for d in cmp.doc_ids}
    values = sorted(enumerate(cmp.metric_values), key=lambda x: x[1].paper)  # makale sırası; değere göre sıralanmaz
    for row in range(0, len(values), 2):
        for col, (i, m) in zip(st.columns(2), values[row:row + 2]):
            with col, st.container(border=True, key=f"kart_kr_sayi_{i}", height="stretch"):
                st.markdown(f":blue-badge[**{m.paper}**] {md(title_of[m.paper])}")
                x, y = st.columns(2)
                x.metric("Metrik", md(", ".join(sorted(value_metrics(m.metric)))))
                y.metric("Makaledeki değer", md(m.value_text or str(m.value)))
                st.markdown(f"**Makaledeki metrik adı:** {md(m.metric)}")
                st.markdown(f"**Koşul:** {md(m.setting) if m.setting else 'belirtilmemiş'}")
                if m.setting and not m.setting_verified:
                    st.markdown(":orange[:material/warning: Koşul kaynakta doğrulanamadı]")
                st.markdown(f"> {md(m.quote)}")
                pages = ", ".join(map(str, cmp.metric_pages.get(i, [])))
                st.caption(f"Kaynak: {m.paper}, sayfa {pages or 'bilinmiyor'}")
    st.caption("Sayı, metrik adı ve alıntı makalede otomatik doğrulandı; değerler ölçeklenmez. Koşul bilgisinin anlamca "
               "doğruluğu garanti edilmez. Aynı metrikte bile veri seti ve deney koşulu farklıysa değerler sıralama için "
               "kullanılmamalıdır.")


def _render_comparison(cmp: Comparison) -> None:
    st.info("Bu karşılaştırma hangi makalenin daha iyi olduğunu söylemez.", icon=":material/info:")
    if cmp.warnings:
        st.header("Karşılaştırılabilirlik uyarıları", anchor=False)
        for w in cmp.warnings:
            origin = "otomatik kural" if w.source == "kural" else "yapay zekâ"
            st.warning(f"**{w.aspect.capitalize()}** ({', '.join(w.papers)}) · {md(w.text)} _(Uyarıyı üreten: {origin})_",
                       icon=":material/warning:")
    for n in cmp.notes:
        st.caption(f":material/info: {md(n)}")
    st.header("Karşılaştırma tablosu", anchor=False)
    # K5: st.dataframe uzun metni tek satırda kesiyordu; metin tam ve satır kaydırmalı gösterilir. 3–4 makalede alan adı
    # ayrı sütun yerine satır başlığı olur; makalelere daha çok yer kalır.
    narrow = len(cmp.doc_ids) > 2
    widths = len(cmp.doc_ids) if narrow else [1, 2, 2]
    with st.container(border=True, key="kart_kr_tablo"):
        with st.container(key="kr_baslik"):
            cols = st.columns(widths, gap="medium")
            if not narrow:
                cols[0].markdown("**Alan**")
            for col, d in zip(cols if narrow else cols[1:], cmp.doc_ids):
                col.markdown(f":blue-badge[**{cmp.labels[d]}**] **{md(cmp.titles[d])}**")
        for r in cmp.rows:
            with st.container(key=f"kr_satir_{r.dimension}"):
                if narrow:
                    st.markdown(f"**{r.label}**")
                cols = st.columns(widths, gap="medium")
                if not narrow:
                    cols[0].markdown(f"**{r.label}**")
                for col, d in zip(cols if narrow else cols[1:], cmp.doc_ids):
                    f, code = r.cells[d], cmp.labels[d]
                    with col:
                        with st.container(key=f"kr_{'rozet' if narrow else 'mobil'}_{r.dimension}_{code}"):
                            st.badge(code, color="blue")
                        _render_field(r.dimension, f)
                        if f.citations:
                            with st.popover(f"{code} · sayfa {_pages(f.citations)}", icon=":material/format_quote:",
                                            type="tertiary", key=f"kr_kaynak_{r.dimension}_{code}"):
                                _quotes(f.citations)
    _render_metrics(cmp)
    if cmp.overview:
        with st.container(border=True, key="kart_kr_ozet"):
            st.header("Karşılaştırma özeti (Yapay zekâ taslağı)", anchor=False)
            st.markdown(md(cmp.overview))
            st.caption(DRAFT_NOTE)
    else:
        st.caption(DRAFT_NOTE)
    _usage_note(cmp.fallback_used)
    with st.expander("Teknik ayrıntılar"):
        st.caption(f"{md(', '.join(cmp.providers)) or '-'} · {cmp.llm_requests} istek ({cmp.failed_calls} başarısız, "
                   f"{cmp.rate_limited} hız sınırı) · {_num(cmp.input_tokens)} girdi, {_num(cmp.output_tokens)} çıktı token · "
                   f"{_sec(cmp.latency_ms)} sn")


# ------------------------------------------------------------------ İzler ve Maliyet

TRACE_STATUS = {"başarılı": ":green-badge[:material/check_circle: Başarılı]",
                "eksik": ":orange-badge[:material/warning: Eksik]", "hata": ":red-badge[:material/error: Hata]"}
ERROR_KINDS = {"rate_limit": "Kota / hız sınırı", "timeout": "Zaman aşımı", "connection": "Bağlantı", "server": "Sunucu",
               "auth": "Yetki", "not_found": "Model bulunamadı", "length": "Çıktı sınırı", "validation": "Doğrulama",
               "bad_output": "Geçersiz çıktı", "bad_request": "Geçersiz istek", "empty": "Boş cevap",
               "quota": "Günlük uygulama sınırı", "analiz_hatası": "Analiz", "karşılaştırma_hatası": "Karşılaştırma",
               "beklenmeyen": "Beklenmeyen", "unknown": "Beklenmeyen"}
UNKNOWN = "Bilinmiyor"


def _requests_text(t: TraceRecord) -> str:
    return UNKNOWN if t.error_kind == "beklenmeyen" else str(t.requests)


def _measured(t: TraceRecord, value: int, fmt=_num) -> str:
    """Sıfır, 'ölçülemedi' demektir: istek gitmişse 'Bilinmiyor', hatalı işlemde kısmi toplamsa 'en az' yazılır."""
    if not value:
        return UNKNOWN if t.requests or t.error_kind == "beklenmeyen" else "—"
    return fmt(value) if t.status == "başarılı" else f"en az {fmt(value)}"


def _render_traces() -> None:
    _page_header("İzler ve Maliyet",
                 "Yalnız bu oturumdaki model işlemleri. Soru, cevap, belge metni ve makale adı kaydedilmez.")
    traces = st.session_state.traces
    if not traces:
        _empty("monitoring", "Henüz işlem yok", "Soru sorduğunuzda veya analiz yaptığınızda kayıtlar burada görünür.")
        return
    tokens = sum(t.input_tokens + t.output_tokens for t in traces)
    unknown = [t for t in traces if UNKNOWN in (_requests_text(t), _measured(t, t.input_tokens),
                                                _measured(t, t.output_tokens), _measured(t, t.latency_ms))
               or t.status != "başarılı" and t.requests]
    for col, (key, label, value) in zip(st.columns(4), (
            ("islem", "İşlem", str(len(traces))), ("istek", "Model isteği", str(sum(t.requests for t in traces))),
            ("token", "Token (girdi + çıktı)", _num(tokens) if tokens else UNKNOWN),
            ("sure", "Toplam süre", f"{_sec(sum(t.latency_ms for t in traces))} sn"))):
        with col, st.container(border=True, key=f"kart_iz_{key}"):
            st.metric(label, value)
    if unknown:
        st.caption(f":material/info: {len(unknown)} işlemde ölçümlerin bir kısmı bilinmiyor; toplamlar yalnız bilinen "
                   "değerleri içerir.")
    rows = list(enumerate(traces, start=1))[::-1]
    with st.container(border=True, key="kart_iz_tablo"):
        st.header("İşlem özetleri", anchor=False)
        st.caption("Her satır, başlattığınız bir işlemin toplamıdır. Bir analiz birden fazla model isteği içerebilir.")
        st.table([{"No": str(no), "Saat (UTC)": t.time_utc[11:19], "İşlem": t.operation.capitalize(),
                   "Durum": TRACE_STATUS.get(t.status, md(t.status)), "Sağlayıcı": md(t.provider) or "—",
                   "İstek": _requests_text(t), "Girdi token": _measured(t, t.input_tokens),
                   "Çıktı token": _measured(t, t.output_tokens), "Süre (sn)": _measured(t, t.latency_ms, _sec),
                   "Hata türü": ERROR_KINDS.get(t.error_kind, "Diğer") if t.error_kind else "—"} for no, t in rows],
                 hide_index=True, border="horizontal")
        with st.expander("Teknik ayrıntılar: tekil model istekleri"):
            _render_calls(rows)
        st.caption("Makale arama (gömme) istekleri bu tablolara dahil değildir. Saklanan analizi yeniden açmak istek "
                   "harcamaz ve kayıt oluşturmaz.")
    with st.container(border=True, key="kart_maliyet"):
        st.header("Tahmini maliyet", anchor=False)
        st.caption("Henüz hesaplanmıyor. Fiyat kaynakları doğrulandığında bu bölümde gösterilecek.")


def _render_calls(rows: list[tuple[int, TraceRecord]]) -> None:
    """KK18 tekil istek tablosu. Şimdilik yalnız tek istekten oluşan işlemler gerçek bir tekil kayıttır; çok istekli
    işlemlerin istekleri `tracing.py` genişletilene kadar ayrı kaydedilmez ve burada tahminle doldurulmaz."""
    single = [(no, t) for no, t in rows if t.requests == 1]
    if single:
        st.table([{"No": str(no), "Saat (UTC)": t.time_utc[11:19], "Sağlayıcı": md(t.provider) or "—",
                   "Model": md(t.model) or "—", "İstem sürümü": md(t.prompt_version).replace("_", r"\_") or "—",
                   "Girdi token": _measured(t, t.input_tokens), "Çıktı token": _measured(t, t.output_tokens),
                   "Süre (sn)": _measured(t, t.latency_ms, _sec),
                   "Durum": TRACE_STATUS.get(t.status, md(t.status)),
                   "Yedek sağlayıcı": "Kullanıldı" if t.fallback_used else "Hayır",
                   "Hata türü": ERROR_KINDS.get(t.error_kind, "Diğer") if t.error_kind else "—"} for no, t in single],
                 hide_index=True, border="horizontal")
        st.caption("Her satır tek bir model isteğidir; No sütunu üstteki işlemi gösterir.")
    if len(single) < len(rows):
        st.caption(f":material/info: {len(rows) - len(single)} işlemin istekleri tek tek kaydedilmediği için burada "
                   "gösterilmiyor; toplamları yukarıdaki tabloda.")


try:
    settings = _settings()
except ConfigError as err:
    st.error(f"Yapılandırma hatası: {err}")
    st.stop()

for name, default in (("uploads", {}), ("uploader_round", 0), ("upload_msgs", []), ("requests", 0),
                      ("analyses", {}), ("partial_analyses", {}), ("traces", []), ("last_answer_docs", []),
                      ("session_id", uuid.uuid4().hex[:8])):
    st.session_state.setdefault(name, default)


def _draw_quota() -> None:
    remaining = max(0, settings.max_requests_per_session - st.session_state.requests)
    quota_slot.progress(remaining / settings.max_requests_per_session,
                        f"Bu oturum: {remaining} / {settings.max_requests_per_session}")


def _connection_test() -> None:
    """Gerçek bir model isteği harcar; bu yüzden yalnız SHOW_CONNECTION_TEST=true iken görünür (varsayılan: gizli)."""
    if not st.button("Bağlantıyı sına (1 istek)", key="connection_test"):
        return
    if st.session_state.requests >= settings.max_requests_per_session:
        st.error("Bu oturumun istek sınırına ulaşıldı.")
        return
    if not _daily_quota().allows(1):
        st.error(DAILY_LIMIT_MSG)
        return
    try:  # bağlantı testi de gerçek bir model isteğidir; gerçek istek sayısı oturum sayacına işlenir
        result = _client(use_fallback_first).chat(
            [{"role": "user", "content": "Yalnızca 'Bağlantı başarılı.' yaz."}], max_tokens=300)
    except LLMError as err:
        _spend(_err_requests(err))
        _trace_error("bağlantı testi", err.usage, err.kind, active)
        st.error(str(err))
    else:
        _spend(result.http_requests)
        _trace("bağlantı testi", "başarılı", provider=result.provider, model=result.model,
               requests=result.http_requests, input_tokens=result.input_tokens, output_tokens=result.output_tokens,
               latency_ms=result.latency_ms, fallback_used=result.fallback_used)
        st.success(md(result.content))
        st.caption(f"{result.provider} · {result.latency_ms} ms")


with st.sidebar:
    st.caption("Akademik makaleleri kaynak göstererek inceleyin, sorgulayın ve karşılaştırın.")
    st.subheader("Yapay zekâ sağlayıcısı", anchor=False)
    options = [settings.primary.name] + ([settings.fallback.name] if settings.fallback else [])
    chosen = st.radio("Etkin sağlayıcı", options, index=0, label_visibility="collapsed")
    use_fallback_first = settings.fallback is not None and chosen == settings.fallback.name
    active = settings.fallback if use_fallback_first else settings.primary
    st.caption(f"Model: {md(active.model)}")
    st.subheader("Kalan istek hakkı", anchor=False)
    quota_slot = st.empty()
    _draw_quota()
    st.caption(":material/info: Bu bir yapay zekâ asistanıdır. Çıktıları kaynaklardan doğrulayın.")
    with st.expander("Teknik ayrıntılar"):
        st.caption(f"Gömme modeli: {md(settings.embed.model)}")
        st.caption("Yedek sağlayıcı: " + ("tanımlı, gerektiğinde otomatik devreye girer" if settings.fallback
                                          else "tanımlı değil, otomatik yedekleme kapalı"))
    if os.environ.get("SHOW_CONNECTION_TEST", "").strip().lower() in ("1", "true"):
        _connection_test()

try:
    corpus = _session_corpus()
except (OSError, ValueError, IngestError) as err:
    st.error(f"Örnek derlem yüklenemedi: {err}")
    st.stop()
for w in corpus.warnings:
    st.warning(w, icon=":material/warning:")

providers_text = " veya ".join(md(o) for o in options)
embed_text = md(settings.embed.name)

tab_docs, tab_qa, tab_an, tab_cmp, tab_trace = st.tabs(
    ["Makaleler", "Soru-Cevap", "Analiz", "Karşılaştır", "İzler ve Maliyet"])

with tab_docs:
    _page_header("Makaleler", "Örnek makaleleri kullanın ya da kendi PDF'lerinizi ekleyin.")
    left, right = st.columns([5, 3], gap="medium")
    with left:
        _render_library(corpus)
    with right, st.container(border=True, key="kart_yukle"):
        st.header("PDF ekle", anchor=False)
        consent = st.checkbox(
            f"Yüklediğim PDF'lerin tüm metninin, aranabilir hale getirilmek için parçalar halinde {embed_text} hizmetine; "
            f"soru, analiz ve karşılaştırmalarda ilgili bölümlerin {providers_text} hizmetine gönderileceğini anlıyorum. "
            "Kişisel veya gizli bilgi içeren belge yüklemiyorum.", key="consent")
        quota_open = _daily_quota().allows(1)
        st.file_uploader(f"Makale PDF'i (en fazla {settings.max_upload_mb} MB ve {settings.max_pages} sayfa)",
                         accept_multiple_files=True, disabled=not consent or not quota_open,
                         key=_uploader_key(), on_change=_on_upload,
                         args=(settings.max_upload_mb, settings.max_pages, settings.max_docs))
        if not quota_open:
            st.caption(DAILY_LIMIT_MSG)
        elif not consent:
            st.caption(":material/arrow_upward: Yüklemek için önce yukarıdaki kutuyu işaretleyin.")
        for kind, msg in st.session_state.upload_msgs:
            getattr(st, kind)(msg, icon={"success": ":material/check_circle:", "error": ":material/error:"}.get(
                kind, ":material/info:"))
        st.session_state.upload_msgs = []
        n_up = len(st.session_state.uploads)
        st.progress(min(1.0, n_up / settings.max_docs), f"Yüklediğiniz makale: {n_up} / {settings.max_docs}")
        st.caption(f"Bu sınır yalnız sizin yüklediklerinize uygulanır; {len(_sample_documents())} örnek makale sayılmaz. "
                   "Bir makaleyi kaldırdığınızda yeri açılır.")
        st.caption(":material/lock: Uygulama dosyalarınızı yalnız bu oturumun belleğinde tutar, diske yazmaz ve oturum "
                   "kapanınca siler. Sağlayıcılara gönderilen metin için onların kendi veri koşulları geçerlidir.")


def _fill_question(text: str) -> None:
    st.session_state.question = text


with tab_qa:
    _page_header("Soru-Cevap", "Seçtiğiniz makalelere Türkçe soru sorun. Her soru bağımsız değerlendirilir.")
    left, right = st.columns([1, 1], gap="medium")
    with left, st.container(border=True, key="kart_qa_sec", height="stretch"):
        head = st.container(horizontal=True, vertical_alignment="center")
        head.subheader("1. Makaleleri seçin", anchor=False, width="content")
        selected = _paper_checkboxes("qa_sel_", corpus)
        head.badge(f"{len(selected)} makale seçili" if selected else "Makale seçilmedi",
                   color="blue" if selected else "orange")
    with right, st.container(border=True, key="kart_soru", height="stretch"):
        st.subheader("2. Sorunuzu yazın", anchor=False)
        st.caption("Örnek sorular (yalnız kutuyu doldurur, istek göndermez):")
        with st.container(horizontal=True, gap="small"):
            for i, sample in enumerate(SAMPLE_QUESTIONS):
                st.button(sample, key=f"sample_{i}", on_click=_fill_question, args=(sample,))
        with st.container(key="sor_alani"), st.form("qa_form", border=False):
            question = st.text_area("Sorunuz", key="question", height=130, max_chars=MAX_QUESTION_CHARS,
                                    label_visibility="collapsed",
                                    placeholder="Örn. Bu çalışmada hangi veri seti kullanılmış ve kaç örnek içeriyor?")
            st.caption(f":material/shield: Sorunuz, arama için {embed_text} hizmetine; ilgili makale bölümleriyle birlikte "
                       f"cevap üretmek için {md(active.name)} hizmetine gönderilir"
                       + (". Bu hizmet yanıt vermezse yedek sağlayıcı kullanılır" if settings.fallback else "")
                       + ". Kişisel veya gizli bilgi yazmayın.")
            submitted = st.form_submit_button("Sor", type="primary", icon=":material/send:", width="stretch",
                                              disabled=not selected)
    if submitted:
        # Yeni istek gönderildiği anda önceki cevap kaldırılır: istek başarısız olursa eski cevap
        # güncel cevap gibi görünmesin (manuel testte bulundu: Groq hatasından sonra Gemini cevabı kalıyordu).
        st.session_state.pop("last_answer", None)
        if st.session_state.requests >= settings.max_requests_per_session:
            st.error("Bu oturumun istek sınırına ulaşıldı. Kota koruması için yeni bir oturum açın.")
        elif not _daily_quota().allows(1):
            st.error(DAILY_LIMIT_MSG)
        else:
            progress_slot = st.empty()
            try:
                with progress_slot.status("**Cevap hazırlanıyor**", expanded=True):
                    st.markdown(":blue[:material/hourglass_top:] Seçili makalelerde ilgili bölümler aranıyor, cevap "
                                "yazılıyor ve alıntılar kaynakla karşılaştırılıyor")
                    st.caption("İşlem bitene kadar bu sayfayı açık tutun.")
                    st.session_state.last_answer = answer_question(
                        corpus, _client(use_fallback_first), question, selected)
                    st.session_state.last_answer_docs = list(selected)
            except QAInputError as err:
                st.warning(str(err), icon=":material/warning:")  # model çağrılmadı: sayaç değişmez
            except LLMError as err:
                _spend(_err_requests(err))  # başarısız, yeniden denenen ve yedeğe giden istekler dahil
                _trace_error("soru-cevap", err.usage, err.kind, active, documents=len(selected),
                             prompt_version=QA_PROMPT)
                st.error(str(err), icon=":material/error:")
            else:
                ans = st.session_state.last_answer
                if ans.provider:  # getirme boşsa model çağrılmaz: istek de iz de yoktur
                    _spend(ans.http_requests)
                    _trace("soru-cevap", "başarılı", provider=ans.provider, model=ans.model, prompt_version=QA_PROMPT,
                           documents=len(selected), requests=ans.http_requests, input_tokens=ans.input_tokens,
                           output_tokens=ans.output_tokens, latency_ms=ans.latency_ms, fallback_used=ans.fallback_used)
            finally:
                progress_slot.empty()
    if "last_answer" in st.session_state:
        ans = st.session_state.last_answer
        with st.chat_message("user", avatar=":material/person:"):
            st.markdown(md(ans.question))
        with st.chat_message("assistant", avatar=":material/auto_stories:"):
            _render_answer(ans, [corpus.documents[d].title for d in st.session_state.last_answer_docs
                                 if d in corpus.documents])
    elif not submitted:
        _empty("forum", "Henüz soru sormadınız", "Bir veya daha fazla makale seçip sorunuzu yazın.")

with tab_an:
    _page_header("Analiz", f"Seçtiğiniz makaleden {len(ANALYSIS_FIELDS)} alan çıkarılır. Her bilgi, sayfa numaralı "
                           "birebir alıntıyla gösterilir.")
    an_labels = {d.doc_id: _doc_label(d) for d in corpus.documents.values()}
    with st.container(border=True, key="kart_an_sec"), st.form("analysis_form", border=False):
        a, b = st.columns([5, 1], vertical_alignment="bottom")
        an_doc = a.selectbox("Makale", list(an_labels), format_func=an_labels.get, index=None,
                             placeholder="Analiz edilecek makaleyi seçin")
        an_submitted = b.form_submit_button("Analiz et", type="primary", width="stretch")
        st.caption(f"Genellikle {len(ANALYSIS_GROUPS)}, doğrulanamayan alan olursa en fazla {MAX_LLM_CALLS_PER_ANALYSIS} "
                   "istek harcar. Tamamlanan analiz bu oturumda saklanır ve yeniden istek harcamadan açılır.")
    if an_submitted:
        st.session_state.pop("last_analysis", None)  # başarısız istekte eski analiz güncel gibi görünmesin
        st.session_state.pop("an_error", None)
        if an_doc is None:
            st.warning("Lütfen bir makale seçin.", icon=":material/warning:")
        else:
            doc = corpus.documents[an_doc]
            # Önbellek anahtarı: makale, başlık (atıflarda görünür), sağlayıcı sırası ve istem sürümü
            key = (an_doc, doc.title, use_fallback_first, ANALYSIS_PROMPT)
            if key in st.session_state.analyses:
                st.session_state.last_analysis = (st.session_state.analyses[key], True, key)
            else:  # yarım kalmış analiz varsa yalnızca eksik alanlar istenir
                _run_analysis(corpus, an_doc, key, use_fallback_first, settings.max_requests_per_session, active)
    if "retry_key" in st.session_state:  # "Yeniden dene" / "Eksik alanları yeniden dene" (önceki çalıştırmada)
        retry_key = st.session_state.pop("retry_key")
        st.session_state.pop("last_analysis", None)
        st.session_state.pop("an_error", None)
        _run_analysis(corpus, retry_key[0], retry_key, use_fallback_first, settings.max_requests_per_session, active)
    if "an_error" in st.session_state:
        msg, failed_key = st.session_state.an_error
        st.error(msg, icon=":material/error:")
        if failed_key[2] == use_fallback_first:
            st.button("Yeniden dene", icon=":material/refresh:", key="an_retry_btn",
                      on_click=lambda key=failed_key: st.session_state.update(retry_key=key))
    last = st.session_state.get("last_analysis")
    if last and last[2] in st.session_state.partial_analyses and last[2][2] == use_fallback_first:
        missing = st.session_state.partial_analyses[last[2]].incomplete_fields
        st.button(f"Eksik alanları yeniden dene ({len(missing)} alan)", key="retry_missing", icon=":material/refresh:",
                  on_click=lambda key=last[2]: st.session_state.update(retry_key=key))
    if "last_analysis" in st.session_state:
        _render_analysis(*st.session_state.last_analysis[:2])
    elif "an_error" not in st.session_state and not an_submitted:
        _empty("lab_profile", "Henüz analiz yok", "Yukarıdan bir makale seçip Analiz et düğmesine basın.")

with tab_cmp:
    _page_header("Karşılaştır",
                 f"{MIN_COMPARE}–{MAX_COMPARE} makaleyi yan yana inceleyin. Hangi makalenin daha iyi olduğu söylenmez.")
    with st.container(border=True, key="kart_kr_sec"):
        head = st.container(horizontal=True, vertical_alignment="center")
        head.subheader("Makaleleri seçin", anchor=False, width="content")
        cmp_docs = _paper_checkboxes("cmp_sel_", corpus, MAX_COMPARE)
        head.badge(f"{len(cmp_docs)} / {MAX_COMPARE} seçili", color="blue" if len(cmp_docs) >= MIN_COMPARE else "orange")
        with st.container(horizontal=True, vertical_alignment="center"):
            cmp_clicked = st.button("Karşılaştır", type="primary", icon=":material/compare_arrows:", key="cmp_submit",
                                    disabled=len(cmp_docs) < MIN_COMPARE)
            st.caption(f"En fazla {MAX_COMPARE} makale seçildi; başkasını seçmek için birinin işaretini kaldırın."
                       if len(cmp_docs) >= MAX_COMPARE else
                       f"Analizi olmayan her makale yaklaşık {len(ANALYSIS_GROUPS)}, karşılaştırma 1 istek harcar "
                       "(çıktı sınırı aşılırsa 1 ek deneme).", width="content")
    run_docs = None
    if cmp_clicked:
        run_docs = list(cmp_docs)
    elif "cmp_retry" in st.session_state:  # "Yeniden dene" (önceki çalıştırmada tıklandı)
        run_docs = st.session_state.pop("cmp_retry")
    if run_docs is not None:
        _run_comparison(corpus, run_docs, use_fallback_first, settings.max_requests_per_session, active)
    # Sonuç ve hata yalnız ait oldukları seçimle gösterilir; seçim değişince silinmez, eski seçime dönülünce geri gelir.
    cmp_last = st.session_state.get("last_comparison")
    cmp_error = st.session_state.get("cmp_error")
    if cmp_error and set(cmp_error[1]) == set(cmp_docs):
        st.error(cmp_error[0], icon=":material/error:")
        if st.button("Yeniden dene", key="cmp_retry_btn", icon=":material/refresh:"):
            st.session_state.cmp_retry = cmp_error[1]
            st.session_state.pop("cmp_error", None)
            st.rerun()
    elif cmp_last and set(cmp_last.doc_ids) == set(cmp_docs):
        if any(n.startswith(MODEL_FAILED_NOTE) for n in cmp_last.notes):
            if st.button("Model uyarılarını yeniden dene (1 istek)", key="cmp_model_retry", icon=":material/refresh:"):
                st.session_state.cmp_retry = list(cmp_last.doc_ids)
                st.rerun()
        _render_comparison(cmp_last)
    elif cmp_last:
        _empty("compare_arrows", "Seçim değişti",
               "Son karşılaştırma başka makalelere ait olduğu için gizlendi. Yeni seçim için Karşılaştır düğmesine basın "
               "ya da önceki seçime dönün: " + " · ".join(md(cmp_last.titles[d]) for d in cmp_last.doc_ids))
    elif run_docs is None:
        _empty("compare_arrows", "Henüz karşılaştırma yok", f"En az {MIN_COMPARE} makale seçip Karşılaştır düğmesine basın.")

with tab_trace:
    _render_traces()

_draw_quota()  # en sonda yeniden çizilir: bu çalıştırmada yapılan istek de sayılmış olur
