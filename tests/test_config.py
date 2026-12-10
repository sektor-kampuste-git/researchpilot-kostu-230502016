"""config.py için ağsız testler (SPEC KK12, KK21)."""
import pytest

from researchpilot.config import ConfigError, load_settings

TEMEL = {
    "LLM_BASE_URL": "https://birincil.example/v1",
    "LLM_API_KEY": "gizli-birincil",
    "LLM_MODEL": "model-a",
    "EMBED_MODEL": "gomme-a",
}


def test_eksik_birincil_ayar_anlasilir_hata_verir():
    with pytest.raises(ConfigError, match="LLM_API_KEY"):
        load_settings({"LLM_BASE_URL": "x", "LLM_MODEL": "y", "EMBED_MODEL": "z"})


def test_gomme_ayarlari_bossa_birincil_saglayici_kullanilir():
    s = load_settings(TEMEL)
    assert s.embed.base_url == TEMEL["LLM_BASE_URL"]
    assert s.embed.api_key == TEMEL["LLM_API_KEY"]
    assert s.embed.model == "gomme-a"


def test_ikincil_saglayici_yoksa_none_yarim_kalmissa_hata():
    assert load_settings(TEMEL).fallback is None
    with pytest.raises(ConfigError, match="LLM_FALLBACK_MODEL"):
        load_settings({**TEMEL, "LLM_FALLBACK_BASE_URL": "u", "LLM_FALLBACK_API_KEY": "k"})


def test_api_anahtari_repr_ciktisinda_gorunmez():
    s = load_settings({**TEMEL, "LLM_FALLBACK_BASE_URL": "u", "LLM_FALLBACK_API_KEY": "gizli-ikincil",
                       "LLM_FALLBACK_MODEL": "model-b"})
    metin = repr(s)
    assert "gizli-birincil" not in metin and "gizli-ikincil" not in metin


def test_sayisal_sinirlar_dogrulanir():
    assert load_settings({**TEMEL, "MAX_PAGES": "80"}).max_pages == 80
    with pytest.raises(ConfigError, match="MAX_PAGES"):
        load_settings({**TEMEL, "MAX_PAGES": "çok"})
    with pytest.raises(ConfigError, match="LLM_TIMEOUT_S"):
        load_settings({**TEMEL, "LLM_TIMEOUT_S": "0"})
