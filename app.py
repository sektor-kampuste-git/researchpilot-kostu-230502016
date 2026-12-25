"""ResearchPilot — Streamlit arayüzü (yalnızca arayüz; iş mantığı `researchpilot/` paketinde).

Oturum yalıtımı (SPEC KK17):
- Örnek derlem salt okunur ve paylaşılır (lisanslı, `data/corpus/`).
- Yüklenen PDF'ler, onların gömmeleri ve indeks yalnızca bu oturumun `st.session_state`'inde tutulur;
  diske yazılmaz, başka oturumla paylaşılmaz.
Çalıştırma: streamlit run app.py
"""
from __future__ import annotations

import dataclasses
import importlib.util
import json
import logging
import os
import re
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import streamlit as st

from researchpilot.analysis import (GROUPS as ANALYSIS_GROUPS, PROMPT_VERSION as ANALYSIS_PROMPT, AnalysisError,
                                    analyze_paper)
from researchpilot.compare import (MAX_METRICS_PER_PAPER, MODEL_FAILED_NOTE, PROMPT_VERSION as COMPARE_PROMPT, CompareError,
                                   compare_papers, shown_metric_warning, value_metrics)
from researchpilot.config import ConfigError, ProviderConfig, Settings, load_settings, secrets_to_env
from researchpilot.corpus import CORPUS_DIR, EMBED_CACHE, Corpus, build_corpus, load_sample_documents
from researchpilot.embeddings import Embedder
from researchpilot.ingest import TITLE_MAX_CHARS, Document, IngestError, load_pdf
from researchpilot.llm import CallUsage, LLMClient, LLMError
from researchpilot.qa import MAX_QUESTION_CHARS, PROMPT_VERSION as QA_PROMPT, QAInputError, answer_question
from researchpilot.quota import DAILY_LIMIT_MSG, TR_TZ, DailyQuota
from researchpilot.schemas import (ANALYSIS_FIELDS, COMPARISON_DIMENSIONS, MAX_COMPARE, MIN_COMPARE, NOT_FOUND_TEXT, Comparison,
                                   MetricValue, PaperAnalysis, QAAnswer, check_no_superiority)
from researchpilot.security import safe_markdown as md
from researchpilot.tracing import (RequestLog, RequestRecord, TracedLLM, TraceRecord, collect_requests, watch_embedder, watch_llm,
                                   write_trace)

log = logging.getLogger("researchpilot.app")
# RT-09: küçük bir PDF açılınca milyonlarca karaktere büyüyüp günlük gömme kotasını tüketebilir. En uzun örnek
# makale yaklaşık 55 bin karakterdir.
MAX_DOC_CHARS = 600_000

st.set_page_config(page_title="ResearchPilot", page_icon=":material/auto_stories:", layout="wide",
                   initial_sidebar_state=288)

# Tek stil bloğu; kullanıcı/model metni girmez. Streamlit'in iç adları ileride değişirse uygulama çalışmaya devam eder,
# yalnız bu ayrıntılar varsayılana döner (yükleme kutusunun İngilizce metni dahil).
# Renkler `light-dark()` ile Streamlit'in çizdiği alanın kendi `color-scheme` değerine bağlıdır: kenar çubuğu ve koyu tema
# kendiliğinden uyar. `st.context.theme` kullanılmaz; koyu işletim sisteminde açık sayfa için de "dark" döndürebiliyor.
st.html("""<style>:root {
  --rp-kart:light-dark(#FFFFFF, #161B26); --rp-zemin:light-dark(#F8FAFC, #0E1117); --rp-cizgi:light-dark(#E2E8F0, #334155);
  --rp-soluk:light-dark(#475569, #CBD5E1); --rp-acik:light-dark(#EEF2FF, #1E2547);
  --rp-acik-cizgi:light-dark(#C7D2FE, #4F5BB5); --rp-vurgu:light-dark(#4F46E5, #818CF8);}
.stMainBlockContainer {max-width:1200px; padding-top:3.25rem; padding-bottom:4rem;}
.stMainBlockContainer [data-testid="stVerticalBlock"] {gap:.75rem;}
.stMainBlockContainer h1 {letter-spacing:-.02em; padding:.25rem 0 .4rem;}
.stMainBlockContainer h2 {letter-spacing:-.01em;}
.stMainBlockContainer :is(h1, h2, h3, p, li) {overflow-wrap:break-word;}
[data-testid^="stBaseButton-primary"]:disabled {background:light-dark(#E2E8F0, #334155); color:var(--rp-soluk); border-color:transparent;}
[data-testid="stCaptionContainer"] {opacity:1; color:var(--rp-soluk);}
[data-testid="stCaptionContainer"] p {color:inherit;}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {color:#CBD5E1;}
[data-testid="stSidebarHeader"] {margin-bottom:0; height:3.75rem;}
:is(button, a, summary, [role="tab"]):focus-visible {outline:3px solid var(--rp-vurgu) !important; outline-offset:2px;}

/* kenar çubuğu */
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap:.75rem;}
[data-testid="stSidebar"] h3 {font-size:.8rem; font-weight:600; color:#CBD5E1; padding:.75rem 0 .5rem;}
.st-key-slogan p {font-size:.8rem;}
.st-key-saglayici [data-testid="stRadioGroup"] {gap:.5rem; width:100%;}
.st-key-saglayici .stRadio {width:100%;}
.st-key-saglayici [data-testid="stRadioGroup"] > div {position:relative; width:100%; padding:.5rem .75rem; border:1px solid #334155;
  border-radius:.5rem;}
.st-key-saglayici [data-testid="stRadioOption"] {position:static;}  /* kutunun tamamı tıklanır: etiket kutuyu kaplar */
.st-key-saglayici [data-testid="stRadioOption"]::after {content:""; position:absolute; inset:0;}
.st-key-saglayici [data-testid="stRadioGroup"] > div:hover {border-color:#64748B;}
.st-key-saglayici [data-testid="stRadioGroup"] > div:has(:checked) {background:#1E2547; border-color:#818CF8;}
.st-key-saglayici [data-testid="stRadioGroup"] > div:has(:focus-visible) {outline:3px solid #818CF8; outline-offset:2px;}
.st-key-saglayici [data-testid="stCaptionContainer"] p {overflow-wrap:anywhere;}
.st-key-dogrulama_notu {border-left:3px solid #818CF8; padding:.1rem 0 .1rem .75rem;}
[data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stCaptionContainer"] p {line-height:1.55;}
[data-testid="stSidebar"] [data-testid="stExpander"] strong {color:#F8FAFC;}

/* kartlar */
[class*="st-key-kart"] {background:var(--rp-kart); box-shadow:0 1px 2px rgba(15,23,42,.04);}
[class*="st-key-kart_mak"] {padding:1rem 1.1rem; gap:.35rem !important;}
[class*="st-key-kart_mak"] p {overflow-wrap:anywhere;}
[class*="st-key-kart_mak"] > div:has(> [class*="st-key-alt_mak"]) {margin-top:auto; padding-top:.35rem;}
[class*="st-key-alt_mak"] {gap:.25rem !important;}
[class*="st-key-kart"] h2, [class*="st-key-kart"] h3 {padding-top:0;}
.stMainBlockContainer h2 {scroll-margin-top:8rem; padding-top:.5rem;}
[class*="st-key-adim"] {position:relative; padding-left:2.6rem; gap:.1rem !important;}
[class*="st-key-adim"]::before {position:absolute; left:0; top:.05rem; width:1.8rem; height:1.8rem; border-radius:50%;
  display:grid; place-items:center; background:var(--rp-acik); color:var(--rp-vurgu); font-weight:700; font-size:.9rem;}
.st-key-adim_1::before {content:"1";} .st-key-adim_2::before {content:"2";} .st-key-adim_3::before {content:"3";}
.st-key-karsilama {padding-bottom:.75rem;}
[class*="st-key-on_bilgi"] {border-left:2px solid var(--rp-acik-cizgi); padding-left:.9rem; gap:.2rem !important; height:100%;}
[class*="st-key-on_bilgi"] li {font-size:.875rem; color:var(--rp-soluk);}
[class*="st-key-kart_bos"] {padding:1.5rem 1rem; background:transparent; box-shadow:none; border-style:dashed;}
[class*="st-key-kart_bos"] p {text-align:center;}
[class*="st-key-kart_iz_"] [data-testid="stMetricValue"] {font-variant-numeric:tabular-nums;}
.st-key-kart_iz_maliyet [data-testid="stMetricValue"], .st-key-kart_iz_maliyet [data-testid="stMetricValue"] * {
  white-space:normal; overflow:visible; text-overflow:clip;}

/* sekmeler */
.stTabs [role="tablist"] {gap:.35rem;}
.stTabs [role="tab"] {padding:.55rem .85rem; border-radius:.5rem .5rem 0 0; color:var(--rp-soluk);}
.stTabs [role="tab"] p {font-size:.98rem; font-weight:600;}
.stTabs [role="tab"]:hover {background:var(--rp-acik);}
.stTabs [role="tab"][aria-selected="true"] {color:var(--rp-vurgu);}

/* makale seçimi */
.stCheckbox .stMarkdownEllipsis, .stCheckbox .stMarkdownEllipsis p {white-space:normal; overflow:visible;}
.stCheckbox label > span:not(:has(:checked)) + div {border-color:#64748B;}
[class*="st-key-secim"] {gap:.4rem !important;}
[class*="st-key-secim"] .stCheckbox {width:100%; height:100%; padding:.55rem .7rem; border-radius:.5rem; border:1px solid var(--rp-cizgi);}
[class*="st-key-secim"] .stCheckbox label {width:100%;}
[class*="st-key-secim"] .stCheckbox p {line-height:1.4;}
[class*="st-key-secim"] .stCheckbox .stMarkdownColoredText {display:block; font-size:.82rem;}
@media (min-width:1000px) {.st-key-secim_cmp_sel_ {display:grid !important; grid-template-columns:1fr 1fr;}}
[class*="st-key-secim"] .stCheckbox:has(:checked) {background:var(--rp-acik); border-color:var(--rp-acik-cizgi);}

/* yükleme kutusunun Türkçesi */
.st-key-kart_yukle summary, .st-key-kart_yukle summary * {color:var(--rp-vurgu) !important; opacity:1 !important;}
.st-key-kart_yukle summary p {font-size:1rem;}
[data-testid="stFileUploaderDropzone"] {border:2px dashed #818CF8; background:var(--rp-acik); min-height:6.5rem; align-items:center;}
.st-key-onay_kutusu {border-left:3px solid var(--rp-acik-cizgi); padding-left:.9rem; gap:.4rem !important;}
.st-key-onay_kutusu li {font-size:.9rem;}
[data-testid="stFileUploaderDropzone"] button p, [data-testid="stFileUploaderDropzoneInstructions"] span {font-size:0;}
[data-testid="stFileUploaderDropzone"] button p::after {content:"PDF seç"; font-size:1rem;}
[data-testid="stFileUploaderDropzoneInstructions"] span::after {content:"ya da dosyayı buraya sürükleyin"; font-size:.875rem;}

/* cevap ve kanıt */
blockquote {border-left:3px solid var(--rp-vurgu) !important; background:var(--rp-zemin); padding:.6rem .9rem !important;
  border-radius:0 .5rem .5rem 0; margin:0 0 1rem !important;}
blockquote p:last-child {margin-bottom:0 !important;}
blockquote, blockquote p {color:var(--rp-soluk) !important; opacity:1 !important;}
.st-key-soru_satiri {border-left:3px solid var(--rp-vurgu); padding-left:.9rem; gap:0 !important;}
.st-key-soru_satiri [data-testid="stMarkdownContainer"] p {font-size:1.05rem; font-weight:600;}
.st-key-soru_satiri [data-testid="stCaptionContainer"] p {font-size:.875rem; font-weight:400;}
.st-key-cevap_metni p, .st-key-cevap_metni li {line-height:1.75; font-size:1.05rem;}

/* analiz raporu */
.st-key-an_baslik h2 {font-size:1.4rem; padding-top:0;}
div:has(> .st-key-an_gezinti) {position:sticky; top:3.5rem; z-index:20;}
.st-key-an_gezinti {background:var(--rp-zemin); padding:.5rem 0; border-bottom:1px solid var(--rp-cizgi);}
[class*="st-key-kart_bolum"] {padding:1.1rem 1.25rem;}
[class*="st-key-an_satir"] {border-top:1px solid var(--rp-cizgi); padding-top:.8rem;}
[class*="st-key-an_satir"] p, [class*="st-key-an_satir"] li {line-height:1.65;}
[class*="st-key-an_satir"] summary, [class*="st-key-an_satir"] summary * {color:var(--rp-vurgu) !important; opacity:1 !important;}

/* karşılaştırma tablosu */
[class*="st-key-kr_baslik"] .stMarkdownBadge, .st-key-kart_kr_makale .stMarkdownBadge,
[class*="st-key-kart_kr_sayi"] .stMarkdownBadge, [class*="st-key-kr_mobil"] .stMarkdownBadge,
[class*="st-key-kr_rozet"] .stMarkdownBadge {background:#4F46E5 !important; color:#FFFFFF !important;}
div:has(> .st-key-kr_baslik) {position:sticky; top:3.5rem; z-index:15;}
.st-key-kr_baslik {background:var(--rp-acik); border-radius:.5rem; padding:.6rem .8rem;}
[class*="st-key-kr_satir"] {padding:.7rem .8rem; border-top:1px solid var(--rp-cizgi);}
[class*="st-key-kr_satir"] [data-testid="stVerticalBlock"], [class*="st-key-kr_satir"] {gap:.25rem !important;}
[class*="st-key-kr_kaynak"] button {color:var(--rp-vurgu);}
[class*="st-key-kr_mobil"] {display:none;}
[class*="st-key-kr_sayi_satir"] {padding:.55rem 0; border-top:1px solid var(--rp-cizgi); gap:.25rem !important;}
[class*="st-key-kr_sayi_satir"] [data-testid="stVerticalBlock"] {gap:.1rem !important;}
[class*="st-key-kr_sayi_satir"] p {overflow-wrap:anywhere;}
[class*="st-key-kr_sayi_satir"] summary, [class*="st-key-kr_sayi_satir"] summary * {color:var(--rp-vurgu) !important; opacity:1 !important;}
[class*="st-key-kr_deger"] p {font-size:1.15rem; font-variant-numeric:tabular-nums;}
[data-testid="stCode"] div:has(> div > [data-testid="stElementToolbarButton"]) {
  opacity:1 !important; visibility:visible !important;}

@media (max-width:900px) {
  .stTabs [role="tablist"] {gap:.15rem;}
  .stTabs [role="tab"] {padding-left:.6rem; padding-right:.6rem;}
  [class*="st-key-kr_mobil_sayi"] {display:flex;}
  [class*="st-key-kr_sayi_baslik"] {display:none;}
  [class*="st-key-kr_sayi_satir"] .stHorizontalBlock {flex-wrap:wrap; gap:.6rem 1rem;}
  [class*="st-key-kr_sayi_satir"] .stColumn {min-width:calc(50% - .5rem); flex:1 1 calc(50% - .5rem);}
}
@media (max-width:640px) {
  .stMainBlockContainer {padding-left:1rem; padding-right:1rem;}
  .stMainBlockContainer h1 {font-size:1.4rem;}
  .stColumn:has([class*="st-key-adim"]):not(:last-child) {margin-bottom:-.5rem;}
  [class*="st-key-adim"] [data-testid="stCaptionContainer"] p {margin-bottom:0;}
  .stTabs [role="tablist"] {gap:.7rem;}
  .stTabs [role="tab"]:hover {background:transparent;}
  .stTabs [role="tab"] {padding-left:0; padding-right:0;}
  .stTabs [role="tab"] p {font-size:.78rem;}
  [class*="st-key-kr_mobil"] {display:flex;}
  .stHorizontalBlock:has(> .stColumn [class*="st-key-kart_iz_"]) > .stColumn {min-width:calc(50% - 1rem); flex:1 1 calc(50% - 1rem);}
  [class*="st-key-an_satir"] .stHorizontalBlock {gap:.25rem;}
  div:has(> .st-key-kr_baslik) {display:none;}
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
ANALYSIS_NOTE = ("Gösterilen alıntılar ve sayfa numaraları kaynakta otomatik olarak doğrulandı. Alanlardaki her cümle ayrıca "
                 "doğrulanmadı; önemli bilgileri alıntıyla karşılaştırın.")
# durum → (rozet metni, simge, renk, rozetin altındaki açıklama). "Kanıtla destekleniyor" denmez: denetlenen şey alıntıdır, cevabın her cümlesi değil.
EVIDENCE_LABELS = {
    "destekli": ("Alıntılar kaynakta bulundu", ":material/format_quote:", "green", ""),
    "kısmi": ("Kısmen yanıtlandı", ":material/warning:", "orange",
              "Sorunuzun bazı bölümleri için yeterli kanıt bulunamadı. Bu durum, ilgili bilginin makalede kesinlikle "
              "bulunmadığı anlamına gelmez."),
    "yetersiz": ("Yeterli kanıt bulunamadı", ":material/info:", "gray",
                  "Erişilen makale bölümlerinde bu soruyu yanıtlamak için yeterli kanıt bulunamadı. İlgili bilgi makalenin "
                  "başka bir bölümünde yer alabilir."),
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
    """Ayarları süreç başına bir kez okur. `.env` ya da Secrets değişikliği için uygulama yeniden başlatılmalıdır."""
    _secrets_to_env()
    return load_settings()


@st.cache_resource
def _daily_quota() -> DailyQuota:
    """Tüm oturumların paylaştığı günlük istek sayacı (herkese açık dağıtımda kota koruması)."""
    return DailyQuota(_settings().max_requests_per_day)


def _spend(n: int, request_log: RequestLog) -> None:
    """Oturum sayacına gerçek LLM HTTP isteklerini işle. `n` yalnız cevabı gelen istekleri sayar; zaman aşımı ve bağlantı
    hataları tekil kayıtlardan eklenir.

    Günlük genel kota burada değil, istemcilerin HTTP katmanında her istekten önce atomik olarak düşülür
    (`researchpilot/quota.py`): LLM, gömme, yeniden deneme ve yedek sağlayıcı istekleri dahil.
    """
    st.session_state.requests += max(0, n, len(request_log.records))


def _err_requests(err: LLMError) -> int:
    return err.usage.http_requests if err.usage is not None else 0


@contextmanager
def _observe(request_log: RequestLog) -> Iterator[None]:
    """İşlem süresince gönderilen istekleri topla ve (işlem hata verse de) bu oturumun listesine ekle."""
    try:
        with collect_requests(request_log):
            yield
    finally:
        st.session_state.request_traces += request_log.records
        st.session_state.embed_traces += request_log.embeddings


STAGES = {"QADraft": ("Cevap", QA_PROMPT), "ComparisonDraftRaw": ("Karşılaştırma", COMPARE_PROMPT),
          "WarningsOnlyRaw": ("Karşılaştırma (kısaltılmış)", COMPARE_PROMPT)}


class _Stages:
    """Model çağrısının aşama adını, istenen çıktı şemasından bulur; istem ve belge metnine bakmaz."""

    def __init__(self) -> None:
        self.paper, self._group = "", ""

    def start_paper(self, label: str) -> None:
        """Karşılaştırmada sıradaki makaleye geçer: aşama adları onun etiketiyle ("M1 · ") başlar."""
        self.paper, self._group = f"{label} · ", ""

    def __call__(self, response_model) -> tuple[str, str, bool]:
        """Çıktı şemasından (aşama adı, istem sürümü, düzeltme mi) üçlüsünü döndürür; `TracedLLM` her çağrıda kullanır."""
        names = set(getattr(response_model, "model_fields", {}))
        for label, keys, _ in ANALYSIS_GROUPS:
            if names and names <= set(keys):
                group = label.split(",")[0]
                correction, self._group = group == self._group, group  # aynı grup art arda istenirse düzeltmedir
                return f"{self.paper}Analiz: {group}", ANALYSIS_PROMPT, correction
        return *STAGES.get(getattr(response_model, "__name__", ""), ("Bağlantı testi", "")), False


def _trace(operation: str, status: str, request_log: RequestLog, **fields) -> None:
    """İşlemi bu oturumun izlerine ve günlük iz dosyasına ekle (metin yok: bkz. researchpilot/tracing.py).

    Tekil kayıtlar varsa toplamlar onlardan hesaplanır; böylece iki tablo tutarlıdır ve zaman aşımları da sayılır."""
    if records := request_log.records:
        fields |= {"operation_id": request_log.operation_id, "requests": len(records),
                   "input_tokens": sum(r.input_tokens or 0 for r in records),
                   "output_tokens": sum(r.output_tokens or 0 for r in records),
                   "unknown_usage": request_log.unknown_usage, "fallback_used": any(r.fallback for r in records),
                   "provider": ", ".join(dict.fromkeys(r.provider for r in records)),
                   "model": ", ".join(dict.fromkeys(r.model for r in records))}
    record = TraceRecord(session=st.session_state.session_id, operation=operation, status=status, **fields)
    st.session_state.traces.append(record)
    write_trace(record)


def _trace_error(operation: str, usage, kind: str, active, request_log: RequestLog, **fields) -> None:
    """Hata veren işlemi kaydeder; hata metni değil yalnız türü yazılır.

    Sağlayıcı ve model başlangıçta seçili hizmetten alınır. Tekil istek kaydı varsa `_trace` bunları, isteklerin
    gerçekten gittiği hizmetlerle değiştirir.
    """
    u = usage or CallUsage()
    _trace(operation, "hata", request_log, provider=active.name, model=active.model, requests=u.http_requests,
           input_tokens=u.input_tokens, output_tokens=u.output_tokens, latency_ms=u.latency_ms,
           error_kind=kind, **fields)


@st.cache_resource
def _client(use_fallback_first: bool) -> LLMClient:
    """Oturumların paylaştığı model istemcisi; günlük kota ve istek izleme burada bağlanır.

    `use_fallback_first` True ise sıra ters döner: ikincil sağlayıcı önce denenir, birincil onun yedeği olur. Yani yedekleme
    iki yönlüdür. İkincil sağlayıcı tanımlı değilse sıra değişmez ve yedek yoktur.
    """
    s = _settings()
    first, second = (s.fallback, s.primary) if use_fallback_first and s.fallback else (s.primary, s.fallback)
    client = LLMClient(first, second, timeout_s=s.timeout_s, max_retries=s.max_retries, max_tokens=s.max_tokens,
                       quota=_daily_quota())
    watch_llm(client)
    return client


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
        watch_embedder(st.session_state.embedder)
    return st.session_state.embedder


def _session_corpus() -> Corpus:
    """Belge kümesi veya başlıklar değiştiğinde oturum indeksini yeniden kur (gömmeler bellekte; API çağrısı yok)."""
    docs = list(_sample_documents()) + list(st.session_state.uploads.values())
    key = tuple((d.doc_id, d.title) for d in docs)  # başlık düzenlenince atıflar da yeni başlığı göstersin
    if st.session_state.get("corpus_key") != key:
        with st.spinner("Makaleler hazırlanıyor: metin parçalarına ayrılıyor ve aranabilir hale getiriliyor..."):
            with _observe(RequestLog(st.session_state.session_id,
                                     "pdf yükleme" if st.session_state.uploads else "makale hazırlama")):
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


@st.cache_resource
def _sample_meta() -> dict[str, dict]:
    """Örnek makalelerin künyesi (`manifest.json`): belge kimliği → kayıt. Okunamazsa kart künyesiz çizilir, bilgi uydurulmaz."""
    try:
        entries = json.loads((CORPUS_DIR / "manifest.json").read_text(encoding="utf-8"))["belgeler"]
        return {f"doc-{e['sha256'][:12]}": e for e in entries}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def _cite(doc_id: str) -> str:
    """Kısa künye, ör. 'Mutlu ve Özgür, 2022'. Yüklenen makalelerde yazar bilinmediği için boş döner."""
    meta = _sample_meta().get(doc_id, {})
    names = [a.split()[-1] for a in meta.get("yazarlar", "").split(",") if a.strip()]
    if not names or not meta.get("yil"):
        return ""
    who = names[0] if len(names) == 1 else " ve ".join(names) if len(names) == 2 else f"{names[0]} ve ark."
    return f"{who}, {meta['yil']}"


def _source_url(doc_id: str) -> str:
    """Yalnız projenin kendi künye dosyasındaki https adresi; PDF ya da model metninden bağlantı üretilmez."""
    url = _sample_meta().get(doc_id, {}).get("kaynak", "")
    return url if re.fullmatch(r"https://[\w./:-]+", url) else ""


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
    """Başlık kutusunun geri çağırması; boş ya da aynı başlığı yok sayar.

    Başlık, indeksin ve saklanan analizlerin anahtarında yer alır: değişince indeks yeniden kurulur (gömmeler bellekten
    gelir) ve eski başlıkla üretilmiş analiz kullanılmaz.
    """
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


def _preview(items: list[tuple[str, str]], name: str) -> None:
    """Sonuç yokken ne üretileceğini anlatan başlık + açıklama sütunları; örnek ya da uydurma sonuç içermez."""
    for i, (col, (title, text)) in enumerate(zip(st.columns(len(items), gap="medium"), items)):
        with col, st.container(key=f"on_bilgi_{name}_{i}"):
            st.markdown(f"**{title}**")
            st.markdown(text)


def _producer(providers: str, models: str) -> None:
    """Sonucu gerçekte üreten hizmet; seçili hizmetten farklı olabilir (yedek devreye girdiyse)."""
    st.caption(f":material/smart_toy: Bu sonucu üreten model: {md(providers) or '-'} · {md(models) or '-'}")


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


# Modelin LaTeX ile yazdığı bilinen simgeler. Yalnız gösterimde çevrilir; saklanan cevap, alıntılar ve kayıtlar değişmez.
_SYMBOLS = dict(zip("alpha beta gamma delta epsilon theta kappa lambda mu rho sigma tau phi chi omega Delta Sigma times pm leq le "
                    "geq ge neq approx cdot".split(), "αβγδεθκλμρστφχωΔΣ×±≤≤≥≥≠≈·", strict=True))
_MATH = re.compile(r"\$([^$\n]{1,60})\$|\\\(([^$\n]{1,60}?)\\\)")
_PLAIN_MATH = re.compile(r"(?!.*<\s*[A-Za-z/!])[\w\s=<>.,%+\-" + "".join(set(_SYMBOLS.values())) + "]+")


def _symbols(text: str | None) -> str:
    """`$\\kappa$` → `κ`. İfadede listede olmayan bir komut ya da başka karakter varsa metin olduğu gibi kalır (para tutarları
    dahil). Güvenlik süzgecinin yerine geçmez: ekrana giden sonuç yine `md` içinden geçer."""
    def convert(m: re.Match) -> str:
        found = []

        def symbol(c: re.Match) -> str:
            found.append(c[1])
            return _SYMBOLS.get(c[1], c[0])
        plain = re.sub(r"\\([A-Za-z]+)", symbol, m[1] or m[2])
        return plain.strip() if found and _PLAIN_MATH.fullmatch(plain) else m[0]
    return _MATH.sub(convert, text or "")


def _with_badges(text: str, valid: set[str]) -> str:
    """Metin önce güvenli hale getirilir, SONRA yalnız doğrulanmış kaynak kimlikleri ([K1] veya [K1, K2]) rozet olur."""
    def badge(m: re.Match) -> str:
        ids = re.findall(r"K\d+", m[1])
        return " ".join(f":blue-badge[{i}]" for i in ids) if set(ids) <= valid else m[0]
    return re.sub(r"\\\[(K\d+(?:\s*[,;]\s*K\d+)*)\\\](?![({])", badge, md(_symbols(text)))


def _results_text(text: str) -> str:
    """Deneysel sonuçlar: cümle cümle liste, metinde zaten yazan yüzdeler kalın. Sayı üretilmez veya değiştirilmez."""
    text = _symbols(text)
    lines = [md(c) for c in re.split(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])", text)]
    if "*" not in text and "`" not in text:
        lines = [re.sub(r"%\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?%", r"**\g<0>**", c) for c in lines]
    return "\n".join(f"- {c}" for c in lines) if len(lines) > 1 else lines[0]


def _copy_box(text: str, key: str) -> None:
    """Ek bağımlılık ve JavaScript yok: st.code'un kendi kopyala düğmesi. Metin kod olarak durur, Markdown çalışmaz."""
    with st.popover("Kopyala", icon=":material/content_copy:", key=key):
        st.caption("Kutunun sağ üstündeki simgeyle tamamını kopyalayın.")
        st.code(text, language=None, wrap_lines=True, height=260)


def _one_line(text: str | None) -> str:
    """Dışa aktarılan tek satırlık alan: satır sonu yeni başlık ya da liste başlatamaz, bağlantı ve görsel etkisizdir."""
    return md(" ".join((text or "").split()))


def _flat(text: str | None) -> str:
    """Kopyalanan düz metin: tek satır, içerik değişmez (kopyalama kutusu metni kod olarak gösterir, Markdown çalışmaz)."""
    return " ".join((text or "").split())


def _export_quotes(citations) -> str:
    return "\n\n".join(f"> {_one_line(c.quote)}\n>\n> {_one_line(c.doc_title)}, sayfa {c.page}" for c in citations)


def _export_papers(papers: list[tuple[str, str, str]]) -> str:
    """(etiket, başlık, belge kimliği) → makale listesi; kaynak adresi yalnız künye dosyasından gelir."""
    out = []
    for label, title, doc_id in papers:
        extra = [x for x in (_cite(doc_id), f"<{_source_url(doc_id)}>" if _source_url(doc_id) else "") if x]
        out.append(f"- {label}{_one_line(title)}" + (f" ({'; '.join(extra)})" if extra else ""))
    return "\n".join(out)


def _export(*parts: str) -> str:
    """İndirilen Markdown metnini birleştirir; boş parçaları atlar, sona her zaman taslak uyarısını ekler."""
    return "\n\n".join([p for p in parts if p] + ["---", f"_{DRAFT_NOTE}_"]) + "\n"


def _result_actions(copy_text: str, export_text: str, name: str, key: str) -> None:
    """Kopyala ve indir. İndirme yalnız ekrandaki sonucu yazar; model isteği harcamaz ve sayfayı yeniden çalıştırmaz."""
    with st.container(horizontal=True, gap="small", width="content", key=f"eylem_{key}"):
        _copy_box(copy_text, key)
        st.download_button("Markdown indir", export_text, file_name=f"researchpilot-{name}.md", mime="text/markdown",
                           icon=":material/download:", key=f"indir_{key}", on_click="ignore")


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
            doc = corpus.documents[d]
            title = doc.title if len(doc.title) <= 160 else doc.title[:157] + "..."
            st.checkbox(f"**{md(title)}** :gray[({md(_doc_facts(doc))})]", key=f"{prefix}{d}",
                        disabled=full and not st.session_state.get(f"{prefix}{d}"))
    return [d for d in ids if st.session_state.get(f"{prefix}{d}")]


def _doc_label(doc: Document) -> str:
    title = doc.title if len(doc.title) <= 90 else doc.title[:87] + "..."
    return f"{title} ({_doc_facts(doc)})"


def _doc_facts(doc: Document) -> str:
    cite = _cite(doc.doc_id)
    return f"{f'{cite}; ' if cite else ''}{LANGS.get(doc.lang, doc.lang.upper())}, {doc.page_count} sayfa"


def _render_paper(doc: Document, n_chunks: int, mine: bool) -> None:
    """Künye kartı. Yazar, yıl, yayın ve lisans yalnız örnek makalelerin künye dosyasından gelir."""
    meta, doc_id = _sample_meta().get(doc.doc_id, {}), doc.doc_id
    with st.container(border=True, key=f"kart_mak_{doc_id}", height="stretch"):
        st.markdown(f"**{md(doc.title)}**")
        if meta:
            st.markdown(f":gray[{md(meta.get('yazarlar', ''))} · {md(str(meta.get('yil', '')))}]")
            st.caption(md(meta.get("yayin", "")))
        elif mine:
            st.caption(f"Dosya: {md(doc.filename)} · Yazar ve yıl bilgisi PDF'ten okunmaz.")
        with st.container(key=f"alt_mak_{doc_id}"):  # kartlar farklı uzunlukta olsa da alt satırlar hizalı kalır
            with st.container(horizontal=True, vertical_alignment="center", gap="small"):
                st.badge("Yüklediğiniz" if mine else "Örnek", color="blue" if mine else "gray",
                         icon=":material/upload_file:" if mine else ":material/menu_book:")
                st.caption(f"{LANGS.get(doc.lang, doc.lang.upper())} · {doc.page_count} sayfa · {n_chunks} metin parçası",
                           width="content")
            if meta:
                url = _source_url(doc_id)
                st.caption(f"Lisans: {md(meta.get('lisans', 'belirtilmemiş'))}"
                           + (f" · [Makalenin kaynağı]({url})" if url else ""))
        if mine:
            note = TITLE_SOURCE_NOTES.get(doc.title_source, "")
            (st.warning if doc.title_source == "dosya-adı" else st.caption)(note)
            with st.container(horizontal=True, gap="small"):
                with st.popover("Düzenle", icon=":material/edit:", type="tertiary", key=f"edit_{doc_id}"):
                    st.text_input(f"Başlık · {md(doc.filename)}", value=doc.title, max_chars=TITLE_MAX_CHARS,
                                  key=f"title_{doc_id}", on_change=_on_title_change, args=(doc_id,))
                    st.caption("Değiştirmek için yazıp Enter'a basın.")
                st.button("Kaldır", key=f"remove_{doc_id}", icon=":material/delete:", type="tertiary",
                          on_click=_remove_uploads, args=([doc_id],),
                          help="Yalnız bu makaleyi ve ondan üretilen sonuçları oturumdan siler.")


def _render_library(corpus: Corpus) -> None:
    """Önce kullanıcının yükledikleri, sonra örnekler; yalnız yüklenenler düzenlenebilir ve kaldırılabilir."""
    chunk_counts: dict[str, int] = {}
    for c in corpus.index.chunks:
        chunk_counts[c.doc_id] = chunk_counts.get(c.doc_id, 0) + 1
    uploads = [d for i, d in corpus.documents.items() if i in st.session_state.uploads]
    samples = [d for i, d in corpus.documents.items() if i not in st.session_state.uploads]
    for heading, docs, mine in (("Yüklediğiniz makaleler", uploads, True), ("Örnek makaleler", samples, False)):
        if not docs:
            continue
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            st.header(f"{heading} ({len(docs)})", anchor=False, width="content")
            if mine and len(docs) > 1:
                st.button("Yüklenen makalelerin tümünü kaldır", key="remove_all", icon=":material/delete_sweep:",
                          on_click=_remove_uploads, args=(list(st.session_state.uploads),))
        for row in range(0, len(docs), 2):
            for col, doc in zip(st.columns(2, gap="small"), docs[row:row + 2]):
                with col:
                    _render_paper(doc, chunk_counts.get(doc.doc_id, 0), mine)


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


def _unquoted_numbers(answer: str, citations) -> list[str]:
    """Cevapta geçip alıntılarda ve makale başlıklarında geçmeyen sayılar (RT-10 uyarısı).

    Kaynak işaretleri ([K1]), sayfa numaraları ve yüzdesiz 0–10 arası tam sayılar atlanır. Yüzde, kaynaktaki oran biçimiyle de
    aranır (%86 → 0,86). Alıntıda geçen sayının doğru modele ya da metriğe bağlandığını denetlemez.
    """
    known: set[str] = set()
    for c in citations:
        for t in re.findall(r"\d+(?:[.,]\d+)*", re.sub(r"(?<!\d)([.,]\d)", r"0\1", _join_thousands(f"{c.quote} {c.doc_title}"))):
            known |= _num_forms(t)
    text = _join_thousands(_PAGE_REF.sub(" ", re.sub(r"\[[^\[\]]*\]", " ", answer)))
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
    """Cevap metninde anılan ama hiçbir kaynak kartında bulunmayan sayfalar (RT-04 uyarısı).

    "3-5" gibi bir aralık, içinde kaynak kartı sayfası varsa kabul edilir. Yazıyla yazılmış sayfa yakalanmaz.
    """
    cited, out = {c.page for c in ans.citations}, []
    for m in _PAGE_REF.finditer(f"{ans.answer}\n{ans.interpretation or ''}"):
        for a, b in re.findall(r"(\d+)(?:\s*[-–]\s*(\d+))?", m[1] or m[2] or m[3]):
            if not any(int(a) <= p <= int(b or a) for p in cited):
                out.append(f"{a}-{b}" if b else a)
    return list(dict.fromkeys(out))


# "Makalede bulunmamaktadır" gibi ifadeler: model yalnız getirilen bölümleri gördüğü için makalenin tamamı adına bunu bilemez.
# İfade gizlenmez veya değiştirilmez; yanına doğrulanmadığı yazılır. Sözcük kalıbıdır, her yazımı yakalamaz.
_NEG = r"(?:m[ae][mdz]|m[iıuü]yor)\w*"
_ABSENCE = re.compile(
    rf"\b(?:makale|metin|metn|kaynak|belge|bölüm)\w*\b[^.!?\n]*?\b(?:(?:bulun|içer){_NEG}|yoktur|yok\b|mevcut\s+değil)"
    rf"|\b(?:makale|metin|metn|kaynak|belge|bölüm|çalışma)\w*\b[^.!?\n]*?\b(?:belirtil|raporlan|açıklan|bahsedil|yer\s+al){_NEG}",
    re.IGNORECASE)
_FINDING = re.compile(r"\b(?:fark|ilişki|etki|korelasyon)\w*", re.IGNORECASE)  # "anlamlı fark bulunmamıştır" bir bulgudur
ABSENCE_NOTE = ("Bu ifade doğrulanmadı: yapay zekâ makalenin tamamını değil, seçilen bölümlerini görür. Bilgi makalenin başka bir "
                "yerinde bulunabilir.")


def _claims_absence(text: str | None) -> bool:
    """Metin, bir bilginin makalede yer almadığını söylüyor mu? "Anlamlı fark bulunmamıştır" gibi bulgular sayılmaz."""
    return any(not _FINDING.search(m[0]) for m in _ABSENCE.finditer(text or ""))


def _answer_alerts(ans: QAAnswer, n_papers: int) -> list[str]:
    """Cevabın altında gösterilecek uyarılar: RT-04, RT-05, RT-10 ve doğrulanmamış "makalede yok" ifadesi.

    Cevabı değiştirmez ve engellemez; boş liste cevabın doğru olduğu anlamına gelmez. `n_papers` sorulan makale sayısıdır:
    üstünlük ifadesi yalnız birden çok makale seçiliyken uyarı üretir.
    """
    alerts = []
    if ans.citations and (nums := _unquoted_numbers(ans.answer, ans.citations)):
        alerts.append(f"Cevaptaki şu sayılar gösterilen alıntılarda geçmiyor: {'; '.join(nums)}. Kullanmadan önce "
                      "makaleden kontrol edin.")
    if n_papers > 1:  # tek makalede "en iyi model hangisi?" meşru bir sorudur
        try:
            check_no_superiority(f"{ans.answer}\n{ans.interpretation or ''}")
        except ValueError:
            alerts.append("Cevapta bir üstünlük ifadesi var. Bunun makalenin kendi bulgusu olup olmadığını alıntıdan "
                          "kontrol edin; farklı veri setleriyle alınan sonuçlar makaleleri sıralamaya yetmez.")
    if ans.evidence_status != "yetersiz" and _claims_absence(f"{ans.answer}\n{ans.interpretation or ''}"):
        alerts.append("Cevap, bir bilginin makalede yer almadığını söylüyor. " + ABSENCE_NOTE)
    if pages := _uncited_pages(ans):
        alerts.append(f"Cevap metninde geçen şu sayfa numaraları kaynak kartlarıyla eşleşmiyor: {', '.join(pages)}. "
                      "Kaynaklar bölümündeki sayfaları esas alın.")
    return alerts


def _source_cards(citations) -> dict[str, dict[tuple[str, ...], list]]:
    """Makale → (kaynak kimlikleri) → alıntılar. Parçalar örtüştüğü için aynı cümle iki kaynakta geçebilir; aynı makale,
    sayfa ve alıntı ekranda bir kez, bütün kimlikleriyle gösterilir. Yalnız boşluk farkı yok sayılır: noktalama, sayı ya da
    harf farkı ayrı alıntıdır. `ans.citations`, kopya ve indirilen dosya değişmez."""
    same: dict[tuple, list] = {}
    for c in citations:
        same.setdefault((c.doc_id, c.page, " ".join(c.quote.split())), []).append(c)
    cards: dict[str, dict[tuple[str, ...], list]] = {}
    for (doc_id, _, _), group in same.items():
        cards.setdefault(doc_id, {}).setdefault(tuple(dict.fromkeys(c.source_id for c in group)), []).append(group[0])
    return cards


def _render_answer(ans: QAAnswer, titles: list[str]) -> None:
    """Soru-cevap sonucunu durum rozeti, uyarılar ve alıntılarla çizer; `titles` sorulan makalelerin başlıklarıdır.

    Model ve PDF metni ekrana kaçışlanarak yazılır (`md`). Kopyalanan metin ham kalır, ama kod kutusunda durduğu için
    Markdown olarak çalışmaz.
    """
    grouped = _source_cards(ans.citations)
    valid = {c.source_id for c in ans.citations}
    alerts = _answer_alerts(ans, len(titles))
    with st.container(border=True, key="kart_cevap"):
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            label, icon, color, note = EVIDENCE_LABELS[ans.evidence_status]
            st.badge(label, icon=icon, color=color)
            sources = "\n".join(f"[{c.source_id}] {c.doc_title}, sayfa {c.page}: \"{c.quote}\"" for c in ans.citations)
            comment = "Model yorumu (makalelerde açıkça yazmıyor)"
            _result_actions(
                "\n\n".join(p for p in (
                    f"Soru: {ans.question}", f"Durum: {label}. {note}".strip(), f"Cevap: {_symbols(ans.answer)}",
                    *(f"Uyarı: {_flat(w)}" for w in alerts + ans.warnings),
                    f"{comment}: {_symbols(ans.interpretation)}" if ans.interpretation else "",
                    f"Kaynaklar:\n{sources}" if sources else "", QUOTE_NOTE if sources else "", DRAFT_NOTE) if p),
                _export("# ResearchPilot: soru-cevap", f"**Soru:** {_one_line(ans.question)}",
                        f"**Durum:** {label}. {note}".strip(), f"## Cevap\n\n{md(_symbols(ans.answer))}",
                        *(f"**Uyarı:** {_one_line(w)}" for w in alerts + ans.warnings),
                        f"## {comment}\n\n{md(_symbols(ans.interpretation))}" if ans.interpretation else "",
                        "## Dayandığı alıntılar" if grouped else "",
                        *(f"**{c.source_id}**\n\n{_export_quotes([c])}" for c in ans.citations),
                        QUOTE_NOTE if ans.citations else ""),
                "soru-cevap", "copy_qa")
        if note or ans.citations:
            st.caption(" ".join(x for x in (note, QUOTE_NOTE if ans.citations else "") if x))
        # Geniş ekranda alıntılar cevabın yanında, dar ekranda altında durur.
        left, right = st.columns([3, 2], gap="large") if grouped else (st.container(), None)
        with left:
            st.header("Cevap", anchor=False)
            with st.container(key="cevap_metni"):
                st.markdown(_with_badges(ans.answer, valid))
            for w in alerts + ans.warnings:
                st.warning(md(w), icon=":material/warning:")
            if ans.interpretation:
                st.info(f"**{comment}:** {_with_badges(ans.interpretation, valid)}")
            if ans.evidence_status == "yetersiz":
                st.caption("Ne yapabilirsiniz: soruyu makalede geçebilecek terimlerle yeniden yazın ya da başka bir makale seçin.")
            elif ans.evidence_status == "kısmi":
                st.caption("Daha kapsamlı bir sonuç için yanıtlanmayan kısmı ayrı bir soru olarak sormayı deneyebilirsiniz.")
        if right is not None:
            with right:
                st.header("Dayandığı alıntılar", anchor=False)
                n_sources = sum(len(s) for s in grouped.values())
                shown = 0
                for by_source in grouped.values():
                    st.markdown(f":blue[:material/description:] **{md(next(iter(by_source.values()))[0].doc_title)}**")
                    for sids, items in by_source.items():  # aynı kaynaktan birden fazla alıntı tek satırda
                        badges = " ".join(f":blue-badge[{s}]" for s in sids)
                        with st.expander(f"{badges} **Sayfa {items[0].page}** · {len(items)} alıntı",
                                         expanded=n_sources <= 4 or shown == 0):
                            _quotes(items, with_page=False)
                        shown += 1
        if titles:
            st.caption("Sorulan makaleler: " + " · ".join(md(t) for t in titles))
        _usage_note(ans.fallback_used)
        if ans.provider:
            _producer(ans.provider, ans.model)
            with st.expander("Teknik ayrıntılar"):
                st.caption(f"{_num(ans.input_tokens)} girdi, {_num(ans.output_tokens)} çıktı token · "
                           f"model süresi {_sec(ans.latency_ms)} sn")
        st.caption(DRAFT_NOTE)


def _render_field(key: str, f) -> None:
    if f.status == "bulundu":
        st.markdown(_results_text(f.value) if key == "results" else md(_symbols(f.value)))
        return
    st.markdown(STATUS_BADGES[f.status], width="content")


def _field_note(f) -> str:
    """Analiz alanının altındaki tek not: alıntıda geçmeyen sayılar ve doğrulanmamış "makalede yok" ifadesi."""
    absent = ABSENCE_NOTE if f.status == "bulundu" and _claims_absence(f.value) else ""
    return " ".join(x for x in (_field_number_note(f), absent) if x)


def _field_number_note(f) -> str:
    """Analiz alanında olup gösterilen alıntılarda olmayan sayılar. Sayının yanlış olduğunu söylemez: V5c yüzdeleri alıntıda
    değil atıf yapılan kaynak parçasının tamamında arar, diğer sayıları aramaz."""
    nums = _unquoted_numbers(f.value, f.citations) if f.status == "bulundu" else []
    return (f"Gösterilen alıntılar şu sayıları doğrudan içermiyor: {'; '.join(nums)}. Bu, sayıların yanlış olduğu anlamına "
            f"gelmez; makaleden kontrol edebilirsiniz (alıntılanan sayfalar: {_pages(f.citations)}).") if nums else ""


def _missing_text(f) -> str:
    """Değeri gösterilmeyen alanın nedeni: kanıt bulunamadı, alıntı doğrulanamadı ya da istek başarısız oldu.

    Üç durum bilerek ayrı anlatılır; hiçbiri bilginin makalede olmadığını kanıtlamaz.
    """
    if f.status == "bulunamadı":
        return f"{NOT_FOUND_TEXT} (incelenen sayfalar: {', '.join(map(str, f.pages_examined)) or '-'})"
    if f.status == "doğrulanamadı":
        return "Model bir bilgi verdi ama alıntısı makalede birebir bulunamadı. Bu yüzden bilgi gösterilmiyor."
    return "Model isteği başarısız olduğu için bu alan alınamadı."


def _analysis_scope(an: PaperAnalysis) -> str:
    missing = any(f.status == "bulunamadı" for f in an.fields.values())
    return (f"{len(an.fields)} alanın kaçı için bilgi çıkarıldığını gösterir; doğruluk puanı değildir. Her alan için makalenin "
            "tamamı değil, getirilen bölümler incelenir."
            + (" Bulunamayan bilgi makalenin başka bir yerinde olabilir; Soru-Cevap sekmesinden sorabilirsiniz." if missing else ""))


def _analysis_report(an: PaperAnalysis, plain: bool) -> str:
    """Kopyalanan (`plain`) ve indirilen analiz tek yerden üretilir: ikisinde de aynı uyarı, not, alıntı ve sayfalar bulunur."""
    t = _flat if plain else _one_line

    def head(level: int, text: str) -> str:
        return text if plain else f"{'#' * level} {text}"

    counts = [f"{n} {k}" for k in ("bulundu", *STATUS_BADGES) if (n := sum(f.status == k for f in an.fields.values()))]
    source = "; ".join(x for x in (_cite(an.doc_id), _source_url(an.doc_id)) if x)
    parts = [head(1, "ResearchPilot: makale analizi"),
             an.doc_title + (f" ({source})" if source else "") if plain else _export_papers([("", an.doc_title, an.doc_id)]),
             f"{', '.join(counts)}. {_analysis_scope(an)}", ANALYSIS_NOTE]
    parts += [f"{'Uyarı:' if plain else '**Uyarı:**'} {t(w)}" for w in an.warnings]
    for section, (_, keys) in SECTIONS.items():
        parts.append(head(2, section))
        for k in keys:
            f = an.fields[k]
            parts.append(f"{ANALYSIS_FIELDS[k]}:" if plain else head(3, ANALYSIS_FIELDS[k]))
            if f.status != "bulundu":
                status = f.status.capitalize()
                parts.append(f"{status if plain else f'_{status}_'}. {_missing_text(f)}")
                continue
            parts.append(_symbols(f.value) if plain else md(_symbols(f.value)))
            if note := _field_note(f):
                parts.append(f"Not: {note}")
            parts.append("\n".join(f"Alıntı: \"{_flat(c.quote)}\" (sayfa {c.page})" for c in f.citations) if plain
                         else _export_quotes(f.citations))
    return "\n\n".join([*parts, DRAFT_NOTE]) if plain else _export(*parts)


def _render_analysis(an: PaperAnalysis, from_cache: bool) -> None:
    """Analiz raporunu bölüm bölüm çizer; değeri olmayan alanlar gizlenmez, nedeni yazılır.

    `from_cache` True ise sonucun oturumda saklandığı ve yeni istek harcanmadığı belirtilir.
    """
    counts = {k: sum(f.status == k for f in an.fields.values())
              for k in ("bulundu", "bulunamadı", "doğrulanamadı", "alınamadı")}
    cite = _cite(an.doc_id)
    with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.caption("Analiz raporu" + (f" · {md(cite)}" if cite else ""), width="content")
        _result_actions(_analysis_report(an, plain=True), _analysis_report(an, plain=False), "analiz", "copy_an")
    with st.container(key="an_baslik"):
        st.header(md(an.doc_title), anchor=False)
    if meta := _sample_meta().get(an.doc_id):
        st.caption(f"{md(meta.get('yazarlar', ''))} · {md(meta.get('yayin', ''))}")
    _producer(", ".join(an.providers), ", ".join(an.models))
    with st.container(horizontal=True, gap="small", vertical_alignment="center"):
        st.badge(f"{counts['bulundu']} bulundu", icon=":material/check_circle:", color="green")
        for k, icon, color in (("bulunamadı", "remove", "gray"), ("doğrulanamadı", "warning", "orange"),
                               ("alınamadı", "error", "red")):
            if counts[k]:
                st.badge(f"{counts[k]} {k}", icon=f":material/{icon}:", color=color)
    st.caption(_analysis_scope(an))
    st.caption(ANALYSIS_NOTE)
    if from_cache:
        st.caption(":material/history: Bu oturumda saklanan analiz gösteriliyor; yeni istek harcanmadı.")
    _usage_note(an.fallback_used)
    for w in an.warnings:
        if w.startswith("Kaynakça bölümü"):  # her analizde çıkan kapsam bilgisi; sorun bildirmez
            st.caption(f":material/info: {md(w)}")
        else:
            st.warning(md(w), icon=":material/warning:")
    with st.container(key="an_gezinti"):
        st.markdown("Bölüme git: " + "  ·  ".join(f"[{s}](#{a})" for s, (a, _) in SECTIONS.items()))
    for section, (anchor, keys) in SECTIONS.items():
        with st.container(border=True, key=f"kart_bolum_{anchor}"):
            st.header(section, anchor=anchor)
            for key in keys:
                f = an.fields[key]
                with st.container(key=f"an_satir_{key}"):
                    a, b = st.columns([1, 4], gap="medium")
                    a.markdown(f"**{ANALYSIS_FIELDS[key]}**")
                    with b:
                        if f.status == "bulundu":
                            _render_field(key, f)
                            if number_note := _field_note(f):
                                st.caption(f":material/info: {md(number_note)}")
                            with st.expander(f"Alıntılar ({len(f.citations)}) · sayfa {_pages(f.citations)}", type="compact",
                                             icon=":material/format_quote:"):
                                _quotes(f.citations)
                        else:
                            with st.container(horizontal=True, gap="small", vertical_alignment="center"):
                                _render_field(key, f)
                                st.caption(_missing_text(f), width="content")
    with st.expander("Teknik ayrıntılar"):
        st.caption(f"{an.llm_requests} istek "
                   f"({an.correction_calls} düzeltme çağrısı, {an.failed_calls} sonuçsuz çağrı, {an.rate_limited} hız sınırı) · "
                   f"{_num(an.input_tokens)} girdi, {_num(an.output_tokens)} çıktı token · model süresi {_sec(an.latency_ms)} sn")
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
        request_log = RequestLog(st.session_state.session_id, "analiz")
        try:
            with _observe(request_log):
                result = analyze_paper(corpus, TracedLLM(_client(use_fallback_first), request_log, _Stages()), doc_id,
                                       previous=previous, on_progress=progress)
        except AnalysisError as err:
            _spend(err.usage.http_requests, request_log)  # başarısız istekler de kotadan düşer
            _trace_error("analiz", err.usage, "analiz_hatası", active, request_log, documents=1,
                         prompt_version=ANALYSIS_PROMPT)
            status.update(label="Analiz başarısız oldu", state="error")
            st.session_state.an_error = (str(err), cache_key)
            return
        if result.complete:  # eksik ya da başarısız analizde çubuk %100 görünmez
            bar.progress(1.0, "Tamamlandı")
        status.update(label="Analiz tamamlandı" if result.complete else "Analiz eksik tamamlandı",
                      state="complete" if result.complete else "error", expanded=False)
    def new(name: str) -> int:  # yeniden denemede alanlar önceki denemeyi de içerir: yalnız bu işlemin payı
        return getattr(result, name) - (getattr(previous, name) if previous else 0)
    _spend(new("llm_requests"), request_log)
    _trace("analiz", "başarılı" if result.complete else "eksik", request_log, provider=", ".join(result.providers),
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
    """Karşılaştırmayı çalıştırır; sonucu `last_comparison`, hatayı `cmp_error` olarak oturuma yazar.

    Oturumda saklanan analizler yeniden istenmez. Başlamadan önce gereken en az istek sayısı oturum ve günlük sınırla
    karşılaştırılır; asıl günlük sınır yine HTTP katmanındadır. `CompareError` durumunda o ana kadar tamamlanan analizler
    saklanır ve harcanan istekler sayılır.
    """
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
        st.error(f"Bu karşılaştırma genellikle en az {need} istek gerektiriyor; oturumun istek hakkı yetmiyor.")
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

        request_log, stages = RequestLog(st.session_state.session_id, "karşılaştırma"), _Stages()

        def cmp_progress(step: int, total: int, label: str) -> None:
            if step < total and (paper := re.match(r"M[1-9]\b", label)):  # yalnız etiket; başlık ize yazılmaz
                stages.start_paper(paper[0])
            bar.progress((step - 1) / total, f"Adım {step} / {total}")
            st.write(f"Adım {step}/{total}: {md(label)}")
        try:
            with _observe(request_log):
                cmp, new = compare_papers(corpus, TracedLLM(_client(use_fallback_first), request_log, stages), doc_ids,
                                          known, on_progress=cmp_progress)
        except CompareError as err:
            _spend(err.usage.http_requests, request_log)   # başarısız istekler de sayılır
            _trace_error("karşılaştırma", err.usage, "karşılaştırma_hatası", active, request_log, documents=len(doc_ids),
                         prompt_version=COMPARE_PROMPT)
            keep(err.analyses)
            status.update(label="Karşılaştırma başarısız oldu", state="error")
            saved = f" Tamamlanan {len(err.analyses)} analiz saklandı; yeniden denemede tekrar istenmez." \
                if err.analyses else ""
            st.session_state.cmp_error = (f"{err}{saved}", doc_ids)
        except Exception as exc:  # noqa: BLE001 — K2: kullanıcıya ham traceback gösterilmez
            log.error("Karşılaştırmada beklenmeyen hata: %s", type(exc).__name__)
            _spend(0, request_log)
            _trace_error("karşılaştırma", None, "beklenmeyen", active, request_log, documents=len(doc_ids),
                         prompt_version=COMPARE_PROMPT)
            status.update(label="Karşılaştırma başarısız oldu", state="error")
            st.session_state.cmp_error = ("Karşılaştırma beklenmeyen bir nedenle tamamlanamadı. Lütfen tekrar "
                                          "deneyin; sorun sürerse diğer sağlayıcıyı seçin.", doc_ids)
        else:
            _spend(cmp.llm_requests, request_log)
            _trace("karşılaştırma", "eksik" if cmp.failed_calls else "başarılı", request_log, provider=", ".join(cmp.providers),
                   model=", ".join(cmp.models), prompt_version=COMPARE_PROMPT, documents=len(doc_ids),
                   requests=cmp.llm_requests, input_tokens=cmp.input_tokens, output_tokens=cmp.output_tokens,
                   latency_ms=cmp.latency_ms, fallback_used=cmp.fallback_used)
            keep(new)
            st.session_state.last_comparison = cmp
            if cmp.failed_calls:  # tablo var ama model çağrısı eksik kaldı: tamamlandı gibi gösterilmez
                status.update(label="Karşılaştırma eksik tamamlandı", state="error", expanded=False)
            else:
                bar.progress(1.0, "Tamamlandı")
                status.update(label="Karşılaştırma tamamlandı", state="complete", expanded=False)


CRITICAL_ASPECTS = ("metrik", "veri seti", "deney düzeni", "görev/alan")
METRIC_NOTE = ("Sayı ve alıntı kaynakta bulundu. Sayının hangi metriğe ve deney koşuluna ait olduğunu kaynak alıntısından "
               "kontrol edin.")
METRIC_SCOPE = (f"Makale başına en fazla {MAX_METRICS_PER_PAPER} değer gösterilir; bunlar makaledeki bütün deney sonuçları "
                "değildir.")
METRIC_USE = ("Değerler ölçeklenmez ve büyüklüğe göre dizilmez. Aynı metrikte bile veri seti veya deney koşulu farklıysa "
              "değerler sıralama için kullanılmamalıdır.")
# Yalnız uyarıdır: sayının hangi tabloya ya da alt kümeye ait olduğunu belirlemez (docs/sinirliliklar.md, T-BERT 0.401 / 0.610).
CONDITION_WARNING = ("Değerler farklı veri, tablo veya deney koşullarından gelebilir. Aynı model, makalenin farklı deneylerinde "
                     "farklı değerler alabilir. Uygulama bu koşulları denetlemez; makaleden kontrol edin.")
NO_WARNING = "Uyarı çıkmadı. Bu, makalelerin doğrudan karşılaştırılabilir olduğunu göstermez."
NO_VALUE = "Gösterilebilecek sayısal değer yok. Bu, makalede sayısal sonuç olmadığı anlamına gelmez."
# Yalnız sayının hemen yanındaki açık ifade kanıt sayılır; "about" gibi başka anlamı da olan sözcükler alınmaz.
_APPROX_BEFORE = re.compile(r"(?:\byaklaşık(?:\s+olarak)?|\bapproximately|\bapprox\.?|\broughly|[~≈∼])\s*$", re.IGNORECASE)
_APPROX_AFTER = re.compile(r"\s*(?:civarında|dolaylarında)\b", re.IGNORECASE)
_PERCENT_BEFORE = re.compile(r"(?:%|\byüzde)\s*$", re.IGNORECASE)
_PERCENT_AFTER = re.compile(r"\s*(?:\(?%|per\s?cent\b|yüzde\b)", re.IGNORECASE)
# Kendi fiziksel birimi olmayan metrikler; diğerlerinde (ör. MAE) alıntıda cm, ms gibi bir birim yazıyor olabilir.
_UNITLESS = {"F1", "Doğruluk", "Kesinlik", "Duyarlılık", "Özgüllük", "ROC-AUC", "AP", "BLEU"}
_TR_METRICS = {"Doğruluk", "Kesinlik", "Duyarlılık", "Özgüllük"}


def _beside_value(m: MetricValue, before: re.Pattern, after: re.Pattern) -> bool:
    """Aranan ifade, değer alıntıda geçtiği HER yerde sayının hemen yanında mı?"""
    if not m.value_text:
        return False
    hits = list(re.finditer(rf"(?<![\d.,]){re.escape(m.value_text)}(?!\d|[.,]\d)", m.quote))
    return bool(hits) and all(before.search(m.quote[:h.start()]) or after.match(m.quote[h.end():]) for h in hits)


def _is_approximate(m: MetricValue) -> bool:
    return _beside_value(m, _APPROX_BEFORE, _APPROX_AFTER)


def _unit_note(m: MetricValue) -> str:
    """Birim yalnız kaynakta sayının kendisine bağlıysa yazılır. `m.unit` kullanılmaz: aynı cümledeki başka bir sayının yüzde
    işaretinden de 'yüzde' olabilir (ör. "82.89(%) ... 81.46")."""
    if "%" in m.value_text:
        return "Birim: yüzde (işaret kaynakta sayının yanında)."
    if _beside_value(m, _PERCENT_BEFORE, _PERCENT_AFTER):
        return "Birim: yüzde (kaynakta sayının yanında sözcükle yazıyor)."
    if value_metrics(m.metric) & _UNITLESS:
        return "Birim, sayının yanında açıkça belirtilmemiştir."
    return "Birim otomatik olarak doğrulanamadı; alıntıdan kontrol edin."


def _value_notes(m: MetricValue) -> list[str]:
    """Değerin altındaki açıklamalar. Değerin kendisi değişmez; kaynakta olmayan işaret veya birim eklenmez."""
    out = []
    if _is_approximate(m):
        out.append("Kaynakta yaklaşık değer olarak geçiyor.")
    return [*out, _unit_note(m)]


def _metric_name(m: MetricValue) -> str:
    """Metrik adı kaynaktaki gibi; yabancı adın Türkçesi yalnız kesin çeviriyse parantezde."""
    names = value_metrics(m.metric)
    tr = next(iter(names)) if len(names) == 1 else ""
    return f"{m.metric} ({tr})" if tr in _TR_METRICS and tr.casefold() not in m.metric.casefold() else m.metric


def _values_of(cmp: Comparison, label: str) -> list[tuple[int, MetricValue]]:
    return [(i, m) for i, m in enumerate(cmp.metric_values) if m.paper == label]


def _metric_pages(cmp: Comparison, i: int) -> str:
    return ", ".join(map(str, cmp.metric_pages.get(i, []))) or "bilinmiyor"


def _metric_warning(cmp: Comparison) -> str:
    """Sayıların hemen üstündeki tek uyarı; ayrıntısı üstteki uyarı bölümündedir. Gerekmiyorsa boş döner."""
    parts = []
    different = bool(shown_metric_warning(cmp.metric_values))
    if different:
        found = {lab: sorted(set().union(*(value_metrics(m.metric) for _, m in _values_of(cmp, lab))))
                 for lab in sorted({m.paper for m in cmp.metric_values})}
        parts.append("Metrikler farklı (" + "; ".join(f"{lab}: {', '.join(v)}" for lab, v in found.items()) + ").")
    others = [a for a in CRITICAL_ASPECTS if any(w.aspect == a for w in cmp.warnings) and not (a == "metrik" and different)]
    if others:
        parts.append(f"Yukarıda uyarı bulunan konular: {', '.join(others)}.")
    if cmp.metric_values:
        parts.append(CONDITION_WARNING)
    return " ".join(["Doğrudan karşılaştırmayın.", *parts, "Büyük sayı daha iyi makale anlamına gelmez."]) if parts else ""


def _render_metrics(cmp: Comparison) -> None:
    """Makale başına bir kart, kartta satır satır değerler. Sıra M1–M4'tür; değere göre sıralama, renk veya grafik yoktur."""
    st.header("Makalelerin raporladığı sayısal sonuçlar", anchor=False)
    if warning := _metric_warning(cmp):
        head, _, rest = warning.partition(". ")
        st.warning(f"**{head}.** {md(rest)}", icon=":material/warning:")
    if not cmp.metric_values:
        st.caption(f"{', '.join(cmp.labels[d] for d in cmp.doc_ids)}: {NO_VALUE}")
        return
    st.caption(f"{METRIC_NOTE} {METRIC_SCOPE}")
    widths = [3, 2, 3]
    heads = ("Model / deney koşulu", "Metrik", "Makaledeki değer")
    for d in cmp.doc_ids:
        lab = cmp.labels[d]
        with st.container(border=True, key=f"kart_kr_sayi_{lab}"):
            st.markdown(f":blue-badge[**{lab}**] **{md(_cite(d) or cmp.titles[d])}**")
            values = _values_of(cmp, lab)
            if not values:
                st.caption(NO_VALUE)
                continue
            with st.container(key=f"kr_sayi_baslik_{lab}"):
                for col, text in zip(st.columns(widths, gap="medium"), heads):
                    col.caption(text)
            for i, m in values:
                with st.container(key=f"kr_sayi_satir_{i}"):
                    cols = st.columns(widths, gap="medium")
                    for n, (col, text) in enumerate(zip(cols, heads)):
                        with col, st.container(key=f"kr_mobil_sayi_{i}_{n}"):  # telefonda sütun başlığı yerine
                            st.caption(text)
                    cols[0].markdown(md(m.setting) if m.setting else "Belirtilmemiş")
                    if m.setting and not m.setting_verified:
                        cols[0].caption(":orange[:material/warning: Koşul kaynakta doğrulanamadı]")
                    cols[1].markdown(md(_metric_name(m)))
                    with cols[2]:
                        with st.container(key=f"kr_deger_{i}"):
                            st.markdown(f"**{md(m.value_text or str(m.value))}**")
                        for note in _value_notes(m):
                            st.caption(note)
                    # Satırın altında açılır; açılan pencere gibi diğer satırların üstünü kapatmaz.
                    with st.expander(f"Alıntı · sayfa {_metric_pages(cmp, i)}", type="compact", key=f"kr_alinti_{i}",
                                     icon=":material/format_quote:"):
                        st.markdown(f"> {md(m.quote)}")
                        st.caption(f"Kaynak: {lab}, sayfa {_metric_pages(cmp, i)}")
    st.caption(METRIC_USE)


def _origin(w) -> str:
    return "otomatik kural" if w.source == "kural" else "yapay zekâ yorumu"


def _warning_text(w) -> str:
    """Modelin "makalede yok" uyarısı kural sonucu gibi okunmasın: sözü ona atfedilir, doğrulanmadığı yazılır."""
    text = _symbols(w.text)
    if w.source == "kural" or not (w.aspect == "eksik bilgi" or _claims_absence(text)):
        return text
    return f"Yapay zekâ şunu yazdı: “{text.strip()}” {ABSENCE_NOTE}"


ORIGIN_NOTE = ("“Otomatik kural” uygulamanın kendi denetimidir. “Yapay zekâ yorumu” modelin değerlendirmesidir; makaleden kontrol "
               "edin.")


def _warning_list(warnings) -> str:
    """Konuya göre gruplanmış liste. Her uyarı kendi metni, makaleleri ve kaynağıyla kalır; hiçbiri birleştirilmez."""
    out = []
    for aspect in dict.fromkeys(w.aspect for w in warnings):
        items = [f"{', '.join(w.papers)}: {_one_line(_warning_text(w))} _({_origin(w)})_" for w in warnings if w.aspect == aspect]
        name = f"- **{aspect.capitalize()}**"
        out += [f"{name} · {items[0]}"] if len(items) == 1 else [name, *(f"    - {i}" for i in items)]
    return "\n".join(out)


def _render_warnings(cmp: Comparison) -> None:
    """Karşılaştırılabilirlik uyarılarını çizer: önce `CRITICAL_ASPECTS`, kalanlar açılır bölümde.

    Kritik uyarı yoksa diğerleri doğrudan görünür. Uyarı olmaması, makalelerin karşılaştırılabilir olduğu anlamına gelmez.
    """
    st.header("Karşılaştırılabilirlik uyarıları", anchor=False)
    if not cmp.warnings:
        st.info(NO_WARNING, icon=":material/info:")
        return
    order = {a: i for i, a in enumerate(CRITICAL_ASPECTS)}
    critical = sorted((w for w in cmp.warnings if w.aspect in order), key=lambda w: order[w.aspect])
    rest = sorted((w for w in cmp.warnings if w.aspect not in order), key=lambda w: w.aspect)
    if any(w.source != "kural" for w in cmp.warnings):
        st.caption(ORIGIN_NOTE)
    st.warning(_warning_list(critical or rest), icon=":material/warning:")
    if critical and rest:
        papers = ", ".join(sorted({p for w in rest for p in w.papers}))
        with st.expander(f"{len(rest)} uyarı daha: {', '.join(dict.fromkeys(w.aspect for w in rest))} ({papers})",
                         icon=":material/warning:"):
            st.markdown(_warning_list(rest))


def _comparison_report(cmp: Comparison, plain: bool) -> str:
    """Kopyalanan (`plain`) ve indirilen metin tek yerden üretilir: ikisinde de aynı uyarı, not, değer ve kaynaklar bulunur."""
    t = _flat if plain else _one_line

    def head(level: int, text: str) -> str:
        return text if plain else f"{'#' * level} {text}"

    def bold(text: str) -> str:
        return text if plain else f"**{text}**"

    def quote(text: str, source: str) -> str:
        return f"Alıntı: \"{t(text)}\" ({source})" if plain else f"> {t(text)}\n>\n> {source}"

    parts = [head(1, "ResearchPilot: makale karşılaştırması")]
    if plain:
        parts.append("\n".join(f"{cmp.labels[d]}: {t(cmp.titles[d])}" + "".join(
            f" ({x})" for x in ("; ".join(y for y in (_cite(d), _source_url(d)) if y),) if x) for d in cmp.doc_ids))
    else:
        parts.append(_export_papers([(f"**{cmp.labels[d]}** · ", cmp.titles[d], d) for d in cmp.doc_ids]))
    parts.append("Bu karşılaştırma hangi makalenin daha iyi olduğunu söylemez.")
    if not cmp.warnings:
        parts.append(NO_WARNING)
    if any(w.source != "kural" for w in cmp.warnings):
        parts.append(ORIGIN_NOTE)
    for w in cmp.warnings:
        title = f"Uyarı ({', '.join(w.papers)}, {w.aspect}, {_origin(w)}):"
        parts.append(f"{bold(title)} {t(_warning_text(w))}")
    parts += [f"{bold('Not:')} {t(n)}" for n in cmp.notes]
    for r in cmp.rows:
        parts.append(head(2, r.label))
        for d in cmp.doc_ids:
            f = r.cells[d]
            parts.append(head(3, cmp.labels[d]))
            parts.append((_symbols(f.value) if plain else md(_symbols(f.value))) if f.status == "bulundu"
                         else f.status.capitalize() if plain else f"_{f.status.capitalize()}_")
            if note := _field_note(f):
                parts.append(f"Not: {note}")
            parts += [quote(c.quote, f"{t(c.doc_title)}, sayfa {c.page}") for c in f.citations]
    parts.append(head(2, "Makalelerin raporladığı sayısal sonuçlar"))
    if cmp.metric_values:
        parts += [f"{bold('Uyarı:')} {t(w)}" for w in (_metric_warning(cmp),) if w] + [f"{METRIC_NOTE} {METRIC_SCOPE}", METRIC_USE]
    for d in cmp.doc_ids:
        lab = cmp.labels[d]
        values = _values_of(cmp, lab)
        if not values:
            parts.append(f"{bold(lab)} · {NO_VALUE}")
        for i, m in values:
            unverified = " (kaynakta doğrulanamadı)" if m.setting and not m.setting_verified else ""
            parts.append(" · ".join([f"{bold(lab)} · {t(_metric_name(m))}: {t(m.value_text or str(m.value))}",
                                     f"Koşul: {t(m.setting) or 'belirtilmemiş'}{unverified}", *_value_notes(m)]))
            parts.append(quote(m.quote, f"Sayfa {_metric_pages(cmp, i)}"))
    if cmp.overview:
        parts += [head(2, "Karşılaştırma özeti (yapay zekâ taslağı)"), t(_symbols(cmp.overview)),
                  ABSENCE_NOTE if _claims_absence(cmp.overview) else ""]
    return "\n\n".join([*(p for p in parts if p), DRAFT_NOTE]) if plain else _export(*parts)


def _render_comparison(cmp: Comparison) -> None:
    """Karşılaştırma sonucunu uyarılar, tablo, sayısal sonuçlar ve özet sırasıyla çizer.

    Uyarılar bilerek tablodan öncedir. Makaleler ve sayılar başarıya göre dizilmez.
    """
    st.info("Bu karşılaştırma hangi makalenin daha iyi olduğunu söylemez.", icon=":material/info:")
    with st.container(border=True, key="kart_kr_makale"):
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            st.header("Karşılaştırılan makaleler", anchor=False, width="content")
            _result_actions(_comparison_report(cmp, plain=True), _comparison_report(cmp, plain=False), "karsilastirma", "copy_kr")
        for d in cmp.doc_ids:
            st.markdown(f":blue-badge[**{cmp.labels[d]}**] **{md(cmp.titles[d])}**"
                        + (f"  \n{md(_cite(d))}" if _cite(d) else ""))
    _render_warnings(cmp)
    for n in cmp.notes:
        if n.startswith(MODEL_FAILED_NOTE):  # yapay zekâ uyarıları eksik: gözden kaçmamalı
            st.warning(md(n), icon=":material/warning:")
        else:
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
                title = cmp.titles[d]
                col.markdown(f":blue-badge[**{cmp.labels[d]}**] "
                             f"{md(_cite(d) or (title if len(title) <= 60 else title[:57] + '...'))}")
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
                        if number_note := _field_note(f):  # analiz ekranındakiyle aynı not
                            st.caption(f":material/info: {md(number_note)}")
                        if f.citations:
                            with st.popover(f"{code} · sayfa {_pages(f.citations)}", icon=":material/format_quote:",
                                            type="tertiary", key=f"kr_kaynak_{r.dimension}_{code}"):
                                _quotes(f.citations)
    _render_metrics(cmp)
    if cmp.overview:
        with st.container(border=True, key="kart_kr_ozet"):
            st.header("Karşılaştırma özeti (Yapay zekâ taslağı)", anchor=False)
            st.markdown(md(_symbols(cmp.overview)))
            if _claims_absence(cmp.overview):
                st.caption(f":material/info: {ABSENCE_NOTE}")
            st.caption(DRAFT_NOTE)
    else:
        st.caption(DRAFT_NOTE)
    _usage_note(cmp.fallback_used)
    _producer(", ".join(cmp.providers), ", ".join(cmp.models))
    with st.expander("Teknik ayrıntılar"):
        st.caption(f"{cmp.llm_requests} istek ({cmp.failed_calls} sonuçsuz çağrı, "
                   f"{cmp.rate_limited} hız sınırı) · {_num(cmp.input_tokens)} girdi, {_num(cmp.output_tokens)} çıktı token · "
                   f"model süresi {_sec(cmp.latency_ms)} sn")


# ------------------------------------------------------------------ İzler ve Maliyet

TRACE_STATUS = {"başarılı": ":green-badge[:material/check_circle: Başarılı]",
                "eksik": ":orange-badge[:material/warning: Eksik]", "hata": ":red-badge[:material/error: Hata]"}
REQUEST_STATUS = {**TRACE_STATUS, "geçersiz çıktı": ":orange-badge[:material/warning: Kullanılamadı]"}
ERROR_KINDS = {"rate_limit": "Kota / hız sınırı", "timeout": "Zaman aşımı", "connection": "Bağlantı", "server": "Sunucu",
               "auth": "Yetki", "not_found": "Model bulunamadı", "length": "Çıktı sınırı", "validation": "Doğrulama",
               "bad_output": "Geçersiz çıktı", "bad_request": "Geçersiz istek", "empty": "Boş cevap",
               "quota": "Günlük uygulama sınırı", "analiz_hatası": "Analiz", "karşılaştırma_hatası": "Karşılaştırma",
               "beklenmeyen": "Beklenmeyen", "unknown": "Beklenmeyen"}
UNKNOWN = "Bilinmiyor"


def _requests_text(t: TraceRecord) -> str:
    """İstek sayısı; beklenmeyen hatada sayı ölçülemediyse 0 yerine "Bilinmiyor" yazılır."""
    return UNKNOWN if t.error_kind == "beklenmeyen" and not t.requests else str(t.requests)


def _measured(t: TraceRecord, value: int, fmt=_num) -> str:
    """Sıfır, 'ölçülemedi' demektir: istek gitmişse 'Bilinmiyor', kısmi toplamsa 'en az' yazılır."""
    if not value:
        return UNKNOWN if t.requests or t.error_kind == "beklenmeyen" else "—"
    partial = t.status != "başarılı" or fmt is _num and getattr(t, "unknown_usage", 0)
    return f"en az {fmt(value)}" if partial else fmt(value)


def _tr_time(t: TraceRecord | RequestRecord) -> str:
    """Kayıt UTC tutulur; yalnız gösterim Türkiye saatine çevrilir."""
    return datetime.fromisoformat(t.time_utc).astimezone(TR_TZ).strftime("%H:%M:%S")


def _render_traces() -> None:
    """"İzler ve Maliyet" sekmesini çizer; yalnız bu oturumun kayıtları görünür.

    Ölçülemeyen değer sıfır gibi gösterilmez: "Bilinmiyor" ya da "en az" diye yazılır, toplamların eksik olduğu belirtilir.
    """
    _page_header("İzler ve Maliyet",
                 "Bu oturumda yapay zekâya gönderdiğiniz işlemlerin süresi, token sayısı ve durumu. Soru, cevap, belge metni "
                 "ve makale adı kaydedilmez. Sayfayı yenilerseniz bu liste sıfırlanır.")
    traces, requests, embeds = st.session_state.traces, st.session_state.request_traces, st.session_state.embed_traces
    tokens_in, tokens_out = sum(t.input_tokens for t in traces), sum(t.output_tokens for t in traces)
    timed = [t.latency_ms for t in traces if t.status == "başarılı" and t.latency_ms]  # yalnız tam ölçülen işlemler
    grouped = {r.operation_id for r in requests}
    cost = (_cost_total([*requests, *embeds], all(getattr(t, "operation_id", "") in grouped for t in traces))
            if traces or embeds else "—")
    for col, (key, label, value, note) in zip(st.columns(4, gap="small"), (
            ("istek", "Model isteği", str(sum(t.requests for t in traces)), f"{len(traces)} işlemde" + (f" · ayrıca {len(embeds)} arama isteği" if embeds else "")),
            ("token", "Token", _num(tokens_in + tokens_out) if tokens_in + tokens_out else UNKNOWN if traces else "0",
             f"{_num(tokens_in)} girdi · {_num(tokens_out)} çıktı"),
            ("sure", "Ortalama model süresi", f"{_sec(sum(timed) // len(timed))} sn" if timed else "—",
             f"{len(timed)} başarılı işlem · tümünün toplamı {_sec(sum(t.latency_ms for t in traces))} sn" if traces
             else "henüz ölçüm yok"),
            ("maliyet", "Tahmini maliyet", *(("—", "hesaplanamadı; nedeni aşağıdaki tabloda") if cost == "Hesaplanamadı" else
                                              (cost.replace("en\u00a0az\u00a0", "en az "), "model ve makale arama; liste fiyatıyla" if embeds else
                                               "liste fiyatıyla; fatura değildir"))))):
        with col, st.container(border=True, key=f"kart_iz_{key}", height="stretch"):
            st.metric(label, value)
            st.caption(note)
    if not traces and not requests and not embeds:
        _empty("monitoring", "Henüz işlem yok", "Soru sorduğunuzda veya analiz yaptığınızda kayıtlar burada görünür. Her "
               "işlem için sağlayıcı, model, istem sürümü, süre, token, durum ve tahmini maliyet listelenir.")
        return
    unknown = [t for t in traces if UNKNOWN in (_requests_text(t), _measured(t, t.input_tokens),
                                                _measured(t, t.output_tokens), _measured(t, t.latency_ms))
               or t.requests and (t.status != "başarılı" or getattr(t, "unknown_usage", 0))]
    if unknown:
        st.caption(f":material/info: {len(unknown)} işlemde ölçümlerin bir kısmı bilinmiyor; toplamlar yalnız bilinen "
                   "değerleri içerir.")
    rows = list(enumerate(traces, start=1))[::-1]
    if rows or requests:
        _render_operations(rows, requests)
    if embeds:
        with st.container(border=True, key="kart_gomme"):
            _render_embeddings(rows, embeds)
    with st.container(border=True, key="kart_maliyet"):
        _render_costs(rows, requests, embeds)


def _render_operations(rows: list[tuple[int, TraceRecord]], requests: list[RequestRecord]) -> None:
    with st.container(border=True, key="kart_iz_tablo"):
        st.header("Model işlemleri", anchor=False)
        st.caption("Her satır, başlattığınız bir işlemin toplamıdır. Model süresi, model çağrılarında geçen süredir; makale "
                   "arama ve ekran hazırlama dahil olmadığı için sizin beklediğiniz süre daha uzundur.")
        st.table([{"No": str(no), "Türkiye saati": _tr_time(t), "İşlem": t.operation.capitalize(),
                   "Durum": TRACE_STATUS.get(t.status, md(t.status)), "Sağlayıcı": md(t.provider) or "—",
                   "Model": md(t.model) or "—",
                   "İstek": _requests_text(t), "Girdi token": _measured(t, t.input_tokens),
                   "Çıktı token": _measured(t, t.output_tokens), "Model süresi (sn)": _measured(t, t.latency_ms, _sec),
                   "Hata türü": ERROR_KINDS.get(t.error_kind, "Diğer") if t.error_kind else "—"} for no, t in rows],
                 hide_index=True, border="horizontal")
        with st.expander("Teknik ayrıntılar: tekil model istekleri"):
            _render_calls(rows, requests)
        st.caption("Makale arama istekleri bu tablolara dahil değildir, ayrı gösterilir. Saklanan analizi yeniden açmak "
                   "istek harcamaz ve kayıt oluşturmaz.")


EMBED_OPERATIONS = {"pdf yükleme": "PDF yükleme"}


def _embed_tokens(r: RequestRecord) -> str:
    return UNKNOWN if r.input_tokens is None else _num(r.input_tokens)


def _render_embeddings(rows: list[tuple[int, TraceRecord]], embeds: list[RequestRecord]) -> None:
    """Makale arama (gömme) istekleri: işlem başına özet ve tekil satırlar. Önbellekten gelen metin burada görünmez."""
    st.header("Makale arama istekleri", anchor=False)
    st.caption("PDF'leri ve soruları aranabilir hale getiren embedding istekleridir. Oturum hakkınızdan düşmez. Önbellekten "
               "karşılanan aramalar istek göndermez ve listelenmez.")
    numbers = {getattr(t, "operation_id", ""): str(no) for no, t in rows}
    groups: dict[str, list[RequestRecord]] = {}
    for r in embeds:
        groups.setdefault(r.operation_id, []).append(r)
    summary = []
    for op, group in reversed(groups.items()):
        known = [r.input_tokens for r in group if r.input_tokens is not None]
        partial = "en az " * (len(known) < len(group))
        failed = sum(r.status != "başarılı" for r in group)
        summary.append({"No": numbers.get(op, "—"), "Türkiye saati": _tr_time(group[0]),
                        "İşlem": EMBED_OPERATIONS.get(group[0].operation, group[0].operation.capitalize()),
                        "İstek": str(len(group)), "Hatalı": str(failed) if failed else "—",
                        "Girdi token": f"{partial}{_num(sum(known))}" if known else UNKNOWN,
                        "Süre (sn)": _sec(sum(r.latency_ms for r in group)), "Tahmini maliyet": _cost_total(group)})
    st.table(summary, hide_index=True, border="horizontal")
    with st.expander("Teknik ayrıntılar: tekil arama istekleri"):
        st.table([{"No": f"{numbers.get(r.operation_id, '—')}.{r.sequence}" if r.operation_id in numbers else "—",
                   "Türkiye saati": _tr_time(r),
                   "İşlem": EMBED_OPERATIONS.get(r.operation, r.operation.capitalize()), "Tür": _request_type(r),
                   "Sağlayıcı · model": f"{md(r.provider)} · {md(r.model)}", "Girdi token": _embed_tokens(r),
                   "Süre (sn)": _sec(r.latency_ms), "Durum": _request_status(r), "Tahmini maliyet": _request_cost(r)[1]}
                  for r in reversed(embeds)], hide_index=True, border="horizontal")
    if any(r.input_tokens is None and r.status == "başarılı" for r in embeds):
        st.caption(":material/info: Hizmet bazı isteklerde token sayısını bildirmedi; bu isteklerin maliyeti bilinmiyor.")


def _request_type(r: RequestRecord) -> str:
    parts = ["Düzeltme"] * r.correction + ["Yedek hizmet"] * r.fallback + [f"Yeniden deneme {r.retry}"] * bool(r.retry)
    return " · ".join(parts) or "İlk"


def _request_status(r: RequestRecord) -> str:
    return " ".join(x for x in (REQUEST_STATUS.get(r.status, md(r.status)),
                                ERROR_KINDS.get(r.error_kind, "Diğer") if r.error_kind else "") if x)


def _render_calls(rows: list[tuple[int, TraceRecord]], requests: list[RequestRecord]) -> None:
    """KK18 tekil istek tablosu. Tekil kaydı olmayan işlem tahminle bölünmez."""
    numbers = {getattr(t, "operation_id", ""): no for no, t in rows}
    if requests:
        ordered = sorted(requests, key=lambda r: (-numbers.get(r.operation_id, len(rows) + 1), r.sequence))
        st.table([{"No": f"{numbers.get(r.operation_id, '?')}.{r.sequence}", "Türkiye saati": _tr_time(r), "Aşama": md(r.stage),
                   "Tür": _request_type(r), "Sağlayıcı · model": f"{md(r.provider)} · {md(r.model)}",
                   "İstem sürümü": md(r.prompt_version).replace("_", r"\_") or "—",
                   "Girdi token": UNKNOWN if r.input_tokens is None else _num(r.input_tokens),
                   "Çıktı token": UNKNOWN if r.output_tokens is None else _num(r.output_tokens),
                   "Süre (sn)": _sec(r.latency_ms),
                   "Durum": _request_status(r),
                   "Tahmini maliyet": _request_cost(r)[1]} for r in ordered], hide_index=True, border="horizontal")
        st.caption("Her satır, hizmete gönderilen tek bir istektir; 2.3, 2 numaralı işlemin 3. isteği demektir. "
                   "“Kullanılamadı”: cevap geldi ama doğrulamadan geçmedi. Yeniden denemeler arasındaki bekleme süreye "
                   "dahil değildir.")
    if missing := sum(getattr(t, "operation_id", "") not in {r.operation_id for r in requests} for _, t in rows):
        st.caption(f":material/info: {missing} işlemin tekil istek kaydı yok; toplamları yukarıdaki tabloda.")


@st.cache_resource
def _pricing():
    """Fiyat dosyası ve ortak hesap: `scripts/maliyet_hesapla.py` (README tablosunu da o üretir). Okunamazsa None."""
    path = Path(__file__).resolve().parent / "scripts" / "maliyet_hesapla.py"
    try:
        spec = importlib.util.spec_from_file_location("maliyet_hesapla", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        prices = module.oku(path.with_name("fiyatlar.json"))
        checked = datetime.strptime(prices["kontrol_tarihi"], "%Y-%m-%d").strftime("%d.%m.%Y")
        return module, prices["modeller"], checked
    except (OSError, ValueError, KeyError) as exc:
        log.warning("Fiyat dosyası okunamadı: %s", type(exc).__name__)
        return None


def _request_cost(r: RequestRecord) -> tuple[float | None, str]:
    """Tek isteğin liste fiyatı karşılığı; hesaplanamıyorsa (None, neden). Bilinmeyen değer 0 $ gösterilmez."""
    pricing = _pricing()
    if pricing is None or r.model not in pricing[1]:
        return None, "Fiyat tanımlı değil"
    if not r.usage_known:
        return None, UNKNOWN
    cost = pricing[0].birim_maliyet({"girdi": r.input_tokens, "cikti": r.output_tokens or 0}, pricing[1][r.model])
    return cost, _cost_text(cost)


def _cost_text(cost: float, complete: bool = True) -> str:
    digits = 5 if cost >= 1e-4 or not cost else 7  # tek bir arama isteği 0,00000 $ görünmesin
    return f"{'≈' if complete else 'en az'} {_pricing()[0].usd(cost, digits)}".replace(" ", "\u00a0")  # satır bölünmesin


def _cost_total(requests: list[RequestRecord], complete: bool = True) -> str:
    """İsteklerin toplam liste fiyatı.

    `complete` False ise ya da bazı isteklerin maliyeti bilinmiyorsa tutar "en az" diye alt sınır olarak yazılır. Hiçbirinin
    maliyeti bilinmiyorsa "Hesaplanamadı" döner; bilinmeyen maliyet sıfır sayılmaz.
    """
    costs = [_request_cost(r)[0] for r in requests]
    known = [c for c in costs if c is not None]
    if not known:
        return "Hesaplanamadı"
    return _cost_text(sum(known), complete and len(known) == len(costs))


def _render_costs(rows: list[tuple[int, TraceRecord]], requests: list[RequestRecord],
                  embeds: list[RequestRecord]) -> None:
    """Tahmini maliyet bölümünü çizer: bildirilen token × `scripts/fiyatlar.json` liste fiyatı. Fatura değildir."""
    st.header("Tahmini maliyet", anchor=False)
    by_operation: dict[str, list[RequestRecord]] = {}
    for r in requests:
        by_operation.setdefault(r.operation_id, []).append(r)
    groups = [(no, t, by_operation.get(getattr(t, "operation_id", ""), [])) for no, t in rows]
    complete = all(g for _, _, g in groups)
    for col, label, value in zip(st.columns(3), (
            "Üretken model, liste fiyatıyla", "Makale arama (embedding)", "Toplam"),
            (_cost_total(requests, complete) if groups or requests else "—", _cost_total(embeds) if embeds else "—",
             _cost_total([*requests, *embeds], complete))):
        col.metric(label, value)
    st.caption("Tahmindir, fatura değildir: hizmetin bildirdiği token × ücretli liste fiyatı. Ücretsiz katman geçerliyse "
               "tutar 0 $ olur; uygulama, API anahtarının hangi katmanda olduğunu bilmez. Vergi ve kur farkı dahil değildir."
               + (" Aşağıdaki tablo yalnız üretken model maliyetidir." if embeds and groups else ""))
    if groups:
        st.table([{"No": str(no), "İşlem": t.operation.capitalize(),
                   "Tahmini maliyet": _cost_total(g), "Eksik bilgi": "Tekil kayıt yok" if not g else
                   f"{n} istek" if (n := sum(_request_cost(r)[0] is None for r in g)) else "—"} for no, t, g in groups],
                 hide_index=True, border="horizontal")
    pricing = _pricing()
    used = [m for m in dict.fromkeys(r.model for r in [*requests, *embeds]) if pricing and m in pricing[1]]
    if used:
        st.caption(f"Fiyatların doğrulandığı tarih: {pricing[2]}. Kaynak: "
                   + " · ".join(f"[{md(m)}]({pricing[1][m]['kaynak']})" for m in used))
    missing = [f"{n} {name}" for group, name in ((requests, "model isteği"), (embeds, "makale arama isteği"))
               if (n := sum(_request_cost(r)[0] is None for r in group))]
    if missing:
        st.caption(f":material/info: Toplam eksiktir: {' ve '.join(missing)} token bilgisi gelmediği veya fiyatı tanımlı "
                   "olmadığı için katılmadı; bunlar ücretsiz sayılmaz.")


try:
    settings = _settings()
except ConfigError as err:
    st.error(f"Yapılandırma hatası: {err}")
    st.stop()

for name, default in (("uploads", {}), ("uploader_round", 0), ("upload_msgs", []), ("requests", 0),
                      ("analyses", {}), ("partial_analyses", {}), ("traces", []), ("request_traces", []), ("embed_traces", []), ("last_answer_docs", []),
                      ("session_id", uuid.uuid4().hex[:8])):
    st.session_state.setdefault(name, default)


def _draw_quota() -> None:
    remaining = max(0, settings.max_requests_per_session - st.session_state.requests)
    quota_slot.progress(remaining / settings.max_requests_per_session,
                        f"Bu oturum: {remaining} / {settings.max_requests_per_session}")


def _connection_test() -> None:
    """Gerçek bir model isteği harcar; bu yüzden yalnız SHOW_CONNECTION_TEST=true iken görünür (varsayılan: gizli)."""
    if not st.button("Bağlantıyı sına (en az 1 istek)", key="connection_test"):
        return
    if st.session_state.requests >= settings.max_requests_per_session:
        st.error("Bu oturumun istek sınırına ulaşıldı.")
        return
    if not _daily_quota().allows(1):
        st.error(DAILY_LIMIT_MSG)
        return
    request_log = RequestLog(st.session_state.session_id, "bağlantı testi")
    try:  # bağlantı testi de gerçek bir model isteğidir; gerçek istek sayısı oturum sayacına işlenir
        with _observe(request_log):
            result = TracedLLM(_client(use_fallback_first), request_log, _Stages()).chat(
                [{"role": "user", "content": "Yalnızca 'Bağlantı başarılı.' yaz."}], max_tokens=300)
    except LLMError as err:
        _spend(_err_requests(err), request_log)
        _trace_error("bağlantı testi", err.usage, err.kind, active, request_log)
        st.error(str(err))
    else:
        _spend(result.http_requests, request_log)
        _trace("bağlantı testi", "başarılı", request_log, provider=result.provider, model=result.model,
               requests=result.http_requests, input_tokens=result.input_tokens, output_tokens=result.output_tokens,
               latency_ms=result.latency_ms, fallback_used=result.fallback_used)
        st.success(md(result.content))
        st.caption(f"{result.provider} · {result.latency_ms} ms")


with st.sidebar:
    with st.container(key="slogan"):
        st.caption("Kaynak destekli akademik makale analizi")
    st.subheader("Yapay zekâ sağlayıcısı", anchor=False)
    options = [settings.primary.name] + ([settings.fallback.name] if settings.fallback else [])
    with st.container(key="saglayici"):  # model adı, seçeneğin altında ikincil bilgi olarak durur
        chosen = st.radio("Etkin sağlayıcı", options, index=0, label_visibility="collapsed", width="stretch",
                          captions=[md(p.model) for p in (settings.primary, settings.fallback) if p])
    use_fallback_first = settings.fallback is not None and chosen == settings.fallback.name
    active = settings.fallback if use_fallback_first else settings.primary
    st.subheader("Kalan istek hakkı", anchor=False)
    quota_slot = st.empty()
    _draw_quota()
    with st.container(key="dogrulama_notu"):
        st.caption("Bu bir yapay zekâ asistanıdır. Çıktıları kaynaklardan doğrulayın.")
    backup = (settings.primary if use_fallback_first else settings.fallback) if settings.fallback else None
    providers_text = " veya ".join(md(o) for o in options)
    embed_text = md(settings.embed.name)
    with st.expander("Gizlilik ve veri aktarımı", icon=":material/lock:"):
        st.caption(f"**PDF yüklediğinizde**  \nAranabilir hale getirmek için PDF'in tüm metni parçalar halinde {embed_text} "
                   "hizmetine gider.")
        st.caption(f"**Soru sorduğunuzda**  \nSorunuzun metni de arama için {embed_text} hizmetine gider.")
        st.caption("**Cevap, analiz ve karşılaştırmada**  \nMakalenin tamamı değil, ilgili bölümler (soru sorduğunuzda "
                   f"sorunuzla birlikte) seçili hizmete ({md(active.name)}) gönderilir.")
        if backup:
            st.caption("**Yedek hizmet**  \nSeçili hizmet geçici hata verirse aynı içerik onay sorulmadan yedek hizmete "
                       f"({md(backup.name)}) gider.")
        st.caption("**Saklama**  \nDosyanız yalnız bu oturumun belleğinde durur; diske yazılmaz. İşlem kaydında soru, cevap "
                   "ve belge metni yoktur.")
        st.caption("**Kişisel veya gizli belge yüklemeyin.**")
    with st.expander("Teknik ayrıntılar", icon=":material/settings:"):
        st.caption(f"Gömme modeli: {md(settings.embed.model)}")
        st.caption("Yedek sağlayıcı: " + ("tanımlı, seçili hizmet geçici hata verirse otomatik devreye girer. Her sonucu gerçekte "
                                          "üreten model, sonuçla birlikte yazar." if settings.fallback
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

MODEL_LINE = f":material/smart_toy: Seçili model: {md(active.name)} · {md(active.model)}."
FALLBACK_LINE = " Geçici hatada yedek sağlayıcı devreye girer." if settings.fallback else ""

tab_docs, tab_qa, tab_an, tab_cmp, tab_trace = st.tabs(
    ["Makaleler", "Soru-Cevap", "Analiz", "Karşılaştır", "İzler ve Maliyet"])

with tab_docs:
    with st.container(key="karsilama"):
        _page_header("Akademik makaleleri kaynaklarıyla keşfedin",
                     "PDF'lerinize Türkçe sorular sorun, makaleleri analiz edin ve karşılaştırın. Her sonuç, dayandığı "
                     "alıntı ve sayfa numarasıyla gösterilir.")
        for i, (col, (step, text)) in enumerate(zip(st.columns(3, gap="medium"), (
                ("Makale seçin veya yükleyin", f"{len(_sample_documents())} örnek makale hazır; kendi PDF'inizi de "
                                               "ekleyebilirsiniz."),
                ("Sorun, analiz edin, karşılaştırın", "Yukarıdaki sekmelerden birini açıp makaleyi işaretleyin."),
                ("Sonucu kaynağından doğrulayın", "Sonuç bir taslaktır; alıntıyı makalenin aslıyla karşılaştırın."))), 1):
            with col, st.container(key=f"adim_{i}"):
                st.markdown(f"**{step}**")
                st.caption(text)
    with st.container(border=True, key="kart_yukle"), st.expander(
            f"**Kendi PDF'inizi ekleyin** :gray[· en fazla {settings.max_upload_mb} MB, {settings.max_pages} sayfa, "
            f"{settings.max_docs} makale]", type="compact", icon=":material/upload_file:"):
        left, right = st.columns([3, 2], gap="large")
        with left:
            with st.container(key="onay_kutusu"):
                st.markdown("**Yüklemeden önce: metniniz nereye gider?**")
                st.markdown(f"- PDF'in **tüm metni**, aranabilir hale getirilmek için parçalar halinde **{embed_text}** "
                            "hizmetine gönderilir.\n"
                            "- Sorunuz ve makalenin **ilgili bölümleri**, cevap, analiz ve karşılaştırma için "
                            f"**{providers_text}** hizmetine gönderilir.")
                consent = st.checkbox("Metnin bu hizmetlere gönderileceğini anlıyorum. Kişisel veya gizli bilgi içeren belge "
                                      "yüklemiyorum.", key="consent")
            quota_open = _daily_quota().allows(1)
            if not quota_open:
                st.caption(DAILY_LIMIT_MSG)
            elif not consent:
                st.caption(":material/arrow_upward: Yüklemek için önce yukarıdaki kutuyu işaretleyin.")
            st.file_uploader(f"Makale PDF'i (en fazla {settings.max_upload_mb} MB ve {settings.max_pages} sayfa)",
                             accept_multiple_files=True, disabled=not consent or not quota_open,
                             key=_uploader_key(), on_change=_on_upload,
                             args=(settings.max_upload_mb, settings.max_pages, settings.max_docs))
        with right:
            n_up = len(st.session_state.uploads)
            st.progress(min(1.0, n_up / settings.max_docs), f"Yüklediğiniz makale: {n_up} / {settings.max_docs}")
            st.caption("Örnek makaleler bu sınıra dahil değildir. Bir makaleyi kaldırdığınızda yeri açılır.")
            st.caption(":material/document_scanner: **Taranmış PDF okunamaz.** Dosyada seçilebilir metin bulunmalıdır.")
            st.caption(":material/lock: **Saklama:** Uygulama dosyalarınızı yalnız bu oturumun belleğinde tutar, diske yazmaz "
                       "ve oturum kapanınca siler.")
            st.caption(":material/policy: **Sağlayıcılar:** Onlara gönderilen metin için kendi veri koşulları geçerlidir.")
    for kind, msg in st.session_state.upload_msgs:
        getattr(st, kind)(msg, icon={"success": ":material/check_circle:", "error": ":material/error:"}.get(
            kind, ":material/info:"))
    st.session_state.upload_msgs = []
    _render_library(corpus)


def _clear_selection(prefix: str) -> None:
    for key in [k for k in st.session_state if str(k).startswith(prefix)]:
        st.session_state[key] = False


def _fill_question(text: str) -> None:
    st.session_state.question = text


with tab_qa:
    _page_header("Soru-Cevap", "Seçtiğiniz makalelere Türkçe soru sorun. Her soru bağımsız değerlendirilir.")
    left, right = st.columns([5, 6], gap="medium")
    with left, st.container(border=True, key="kart_qa_sec", height="stretch"):
        head = st.container(horizontal=True, vertical_alignment="center")
        head.subheader("1. Makaleleri seçin", anchor=False, width="content")
        selected = _paper_checkboxes("qa_sel_", corpus)
        head.badge(f"{len(selected)} makale seçili" if selected else "Makale seçilmedi",
                   color="blue" if selected else "orange")
        st.button("Seçimi temizle", key="qa_clear", type="tertiary", icon=":material/close:", disabled=not selected,
                  on_click=_clear_selection, args=("qa_sel_",))
    with right, st.container(border=True, key="kart_soru", height="stretch"):
        st.subheader("2. Sorunuzu yazın", anchor=False)
        st.caption("Her soruda tek konu sorarsanız ilgili bölümler daha kolay bulunur. Örnek sorular yalnız kutuyu doldurur, "
                   "istek göndermez.")
        with st.container(horizontal=True, gap="small"):
            for i, sample in enumerate(SAMPLE_QUESTIONS):
                st.button(sample, key=f"sample_{i}", on_click=_fill_question, args=(sample,))
        with st.container(key="sor_alani"), st.form("qa_form", border=False):
            question = st.text_area("Sorunuz", key="question", height=130, max_chars=MAX_QUESTION_CHARS,
                                    label_visibility="collapsed",
                                    placeholder="Örn. Bu çalışmada hangi veri seti kullanılmış ve kaç örnek içeriyor?")
            st.caption(f":material/shield: Sorunuz, arama için {embed_text} hizmetine; ilgili makale bölümleriyle birlikte "
                       f"cevap üretmek için {md(active.name)} hizmetine gönderilir"
                       + (f". Bu hizmet yanıt vermezse aynı içerik yedek hizmete ({md(backup.name)}) gider" if backup else "")
                       + ". Kişisel veya gizli bilgi yazmayın.")
            st.caption(MODEL_LINE)  # yedek sağlayıcı bilgisi yukarıdaki veri aktarımı notunda
            submitted = st.form_submit_button("Sor", type="primary", icon=":material/send:", width="stretch",
                                              disabled=not selected)
            if not selected:
                st.caption("Düğme, en az bir makale işaretlediğinizde açılır.")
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
            request_log = RequestLog(st.session_state.session_id, "soru-cevap")
            try:
                with progress_slot.status("**Cevap hazırlanıyor**", expanded=True):
                    st.markdown(":blue[:material/hourglass_top:] Seçili makalelerde ilgili bölümler aranıyor, cevap "
                                "yazılıyor ve alıntılar kaynakla karşılaştırılıyor")
                    st.caption("İşlem bitene kadar bu sayfayı açık tutun.")
                    with _observe(request_log):
                        st.session_state.last_answer = answer_question(
                            corpus, TracedLLM(_client(use_fallback_first), request_log, _Stages()), question, selected)
                    st.session_state.last_answer_docs = list(selected)
            except QAInputError as err:
                st.warning(str(err), icon=":material/warning:")  # model çağrılmadı: sayaç değişmez
            except LLMError as err:
                _spend(_err_requests(err), request_log)  # başarısız, yeniden denenen ve yedeğe giden istekler dahil
                _trace_error("soru-cevap", err.usage, err.kind, active, request_log, documents=len(selected),
                             prompt_version=QA_PROMPT)
                st.error(str(err), icon=":material/error:")
            else:
                ans = st.session_state.last_answer
                if ans.provider:  # getirme boşsa model çağrılmaz: istek de iz de yoktur
                    _spend(ans.http_requests, request_log)
                    _trace("soru-cevap", "başarılı", request_log, provider=ans.provider, model=ans.model, prompt_version=QA_PROMPT,
                           documents=len(selected), requests=ans.http_requests, input_tokens=ans.input_tokens,
                           output_tokens=ans.output_tokens, latency_ms=ans.latency_ms, fallback_used=ans.fallback_used)
            finally:
                progress_slot.empty()
    if "last_answer" in st.session_state:
        ans = st.session_state.last_answer
        with st.container(key="soru_satiri"):
            st.caption("Sorunuz")
            st.markdown(md(ans.question))
        _render_answer(ans, [corpus.documents[d].title for d in st.session_state.last_answer_docs if d in corpus.documents])
    elif not submitted:
        _empty("forum", "Henüz soru sormadınız", "Bir veya daha fazla makale seçip sorunuzu yazın. Cevap, dayandığı "
               "alıntılar ve sayfa numaralarıyla burada görünür.")

with tab_an:
    _page_header("Analiz", f"Seçtiğiniz makaleden {len(ANALYSIS_FIELDS)} alan çıkarılır. Her bilgi, sayfa numaralı "
                           "birebir alıntıyla gösterilir.")
    an_labels = {d.doc_id: _doc_label(d) for d in corpus.documents.values()}
    with st.container(border=True, key="kart_an_sec"), st.form("analysis_form", border=False):
        a, b = st.columns([5, 1], vertical_alignment="bottom")
        an_doc = a.selectbox("Makale", list(an_labels), format_func=an_labels.get, index=None,
                             placeholder="Analiz edilecek makaleyi seçin")
        an_submitted = b.form_submit_button("Analiz et", type="primary", width="stretch")
        st.caption(f"Makale seçilmeden istek gönderilmez. Genellikle {len(ANALYSIS_GROUPS)} istek harcar; düzeltme, yeniden deneme veya yedek hizmet gerekirse "
                   "sayı artar. Tamamlanan analiz bu oturumda saklanır ve yeniden istek harcamadan açılır.")
        st.caption(MODEL_LINE + FALLBACK_LINE)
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
        _empty("lab_profile", "Henüz analiz yok", "Yukarıdan bir makale seçip Analiz et düğmesine basın. Rapor burada görünür.")
        with st.expander("Raporda neler olacak?", icon=":material/list_alt:"):
            _preview([(s, "\n".join(f"- {ANALYSIS_FIELDS[k]}" for k in keys)) for s, (_, keys) in SECTIONS.items()], "an")
            st.caption("Makalede bulunamayan ya da alıntısı doğrulanamayan alanlar boş bırakılmaz; durumu açıkça yazılır.")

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
                       f"Genellikle analizi olmayan her makale için {len(ANALYSIS_GROUPS)}, karşılaştırma için 1 istek "
                       "harcanır; düzeltme veya yeniden deneme gerekirse sayı artar.", width="content")
        st.caption(MODEL_LINE + FALLBACK_LINE)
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
            if st.button("Model uyarılarını yeniden dene (en az 1 istek)", key="cmp_model_retry", icon=":material/refresh:"):
                st.session_state.cmp_retry = list(cmp_last.doc_ids)
                st.rerun()
        _render_comparison(cmp_last)
    elif cmp_last:
        _empty("compare_arrows", "Seçim değişti",
               "Son karşılaştırma başka makalelere ait olduğu için gizlendi. Yeni seçim için Karşılaştır düğmesine basın "
               "ya da önceki seçime dönün: " + " · ".join(md(cmp_last.titles[d]) for d in cmp_last.doc_ids))
    elif run_docs is None:
        _empty("compare_arrows", "Henüz karşılaştırma yok", f"En az {MIN_COMPARE} makale seçip Karşılaştır düğmesine basın. "
               "Sonuç burada görünür.")
        st.header("Sonuçta neler olacak?", anchor=False)
        _preview([("Karşılaştırılabilirlik uyarıları", "- Farklı veri seti, metrik veya deney düzeni\n- Doğrudan "
                   "karşılaştırmayı engelleyen farklar"),
                  ("Yan yana tablo", "\n".join(f"- {v}" for v in COMPARISON_DIMENSIONS.values())),
                  ("Sayısal sonuçlar", "- Makalede yazdığı haliyle, alıntısı ve sayfasıyla\n- Büyüklüğe göre dizilmez, "
                   "kazanan seçilmez")], "kr")

with tab_trace:
    _render_traces()

_draw_quota()  # en sonda yeniden çizilir: bu çalıştırmada yapılan istek de sayılmış olur
