"""ResearchPilot — Streamlit arayüzü (yalnızca arayüz; iş mantığı `researchpilot/` paketinde).

Faz 2a: iskelet. Sağlayıcı seçimi ve bağlantı testi. RAG özellikleri sonraki fazlarda eklenecek.
Çalıştırma: streamlit run app.py
"""
from __future__ import annotations

import os

import streamlit as st

from researchpilot.config import ConfigError, Settings, load_settings
from researchpilot.llm import LLMClient, LLMError

st.set_page_config(page_title="ResearchPilot", page_icon="📚", layout="wide")


def _secrets_to_env() -> None:
    """Streamlit Cloud'da sırlar st.secrets içindedir; paket ortam değişkeni okuduğu için aktarılır."""
    try:
        for key, value in st.secrets.items():
            if isinstance(value, str) and key not in os.environ:
                os.environ[key] = value
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        pass  # Yerelde secrets.toml yok: .env kullanılır.


@st.cache_resource
def _settings() -> Settings:
    _secrets_to_env()
    return load_settings()


@st.cache_resource
def _client(use_fallback_first: bool) -> LLMClient:
    s = _settings()
    first, second = (s.fallback, s.primary) if use_fallback_first and s.fallback else (s.primary, s.fallback)
    return LLMClient(first, second, timeout_s=s.timeout_s, max_retries=s.max_retries, max_tokens=s.max_tokens)


st.title("📚 ResearchPilot")
st.caption("RAG tabanlı akademik makale analizi ve karşılaştırma sistemi")

try:
    settings = _settings()
except ConfigError as err:
    st.error(f"Yapılandırma hatası: {err}")
    st.stop()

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

st.subheader("Bağlantı testi")
st.write("Makale özellikleri geliştirme aşamasındadır. Şimdilik seçili sağlayıcıya kısa bir test isteği gönderebilirsiniz.")
if st.button("Sağlayıcıyı sına"):
    with st.spinner("Model yanıtı bekleniyor..."):
        try:
            result = _client(use_fallback_first).chat(
                [{"role": "user", "content": "Yalnızca 'Bağlantı başarılı.' yaz."}], max_tokens=300
            )
        except LLMError as err:
            st.error(str(err))
        else:
            st.success(result.content or "(boş yanıt)")
            note = " · yedek sağlayıcı kullanıldı" if result.fallback_used else ""
            st.caption(f"{result.provider} · {result.model} · girdi {result.input_tokens} tok · "
                       f"çıktı {result.output_tokens} tok · {result.latency_ms} ms{note}")
