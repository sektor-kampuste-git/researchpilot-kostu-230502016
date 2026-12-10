"""Arayüz duman testi: Streamlit AppTest ile, ağ çağrısı yapmadan (düğmeye basılmaz)."""
from streamlit.testing.v1 import AppTest

SAHTE_ORTAM = {
    "LLM_PROVIDER_NAME": "Sahte Birincil",
    "LLM_BASE_URL": "https://birincil.example/v1",
    "LLM_API_KEY": "gizli-anahtar",
    "LLM_MODEL": "model-a",
    "LLM_FALLBACK_PROVIDER_NAME": "Sahte İkincil",
    "LLM_FALLBACK_BASE_URL": "https://ikincil.example/v1",
    "LLM_FALLBACK_API_KEY": "gizli-anahtar-2",
    "LLM_FALLBACK_MODEL": "model-b",
    "EMBED_MODEL": "gomme-a",
}


def test_arayuz_etkin_saglayiciyi_gosterir_ve_anahtari_gostermez(monkeypatch):
    for k, v in SAHTE_ORTAM.items():
        monkeypatch.setenv(k, v)
    at = AppTest.from_file("../app.py").run(timeout=30)
    assert not at.exception
    assert at.sidebar.radio[0].options == ["Sahte Birincil", "Sahte İkincil"]
    sayfa = " ".join(m.value for m in at.sidebar.markdown) + " ".join(m.value for m in at.markdown)
    assert "model-a" in sayfa
    assert "gizli-anahtar" not in sayfa
