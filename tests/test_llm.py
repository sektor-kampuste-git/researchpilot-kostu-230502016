"""llm.py için ağsız testler: model çağrıları taklit edilir (SPEC KK13, KK14)."""
from unittest.mock import MagicMock

import httpx
import openai
import pytest

from researchpilot.config import ProviderConfig
from researchpilot.llm import LLMClient, LLMError

BIRINCIL = ProviderConfig(name="Gemini", base_url="https://g.example/v1", model="model-g", api_key="gizli-g")
IKINCIL = ProviderConfig(name="Groq", base_url="https://q.example/v1", model="model-q", api_key="gizli-q")
ISTEK = httpx.Request("POST", "https://g.example/v1/chat/completions")


def _yanit(metin="Tamam", girdi=12, cikti=3):
    y = MagicMock()
    y.choices = [MagicMock(message=MagicMock(content=f"  {metin}  "))]
    y.usage = MagicMock(prompt_tokens=girdi, completion_tokens=cikti)
    return y


def _hata(sinif, kod):
    return sinif("hata", response=httpx.Response(kod, request=ISTEK), body=None)


def _istemci_kur(davranislar: dict):
    """base_url → create() davranışı (dönüş değeri ya da fırlatılacak istisna)."""
    olusturulan = {}

    def fabrika(*, base_url, api_key, timeout, max_retries):
        sahte = MagicMock()
        davranis = davranislar[base_url]
        if isinstance(davranis, Exception):
            sahte.chat.completions.create.side_effect = davranis
        else:
            sahte.chat.completions.create.return_value = davranis
        olusturulan[base_url] = sahte
        return sahte

    return fabrika, olusturulan


def test_basarili_cagri_token_ve_icerigi_doldurur():
    fabrika, _ = _istemci_kur({BIRINCIL.base_url: _yanit("Merhaba", 42, 7)})
    s = LLMClient(BIRINCIL, client_factory=fabrika).chat([{"role": "user", "content": "x"}])
    assert (s.content, s.input_tokens, s.output_tokens, s.provider, s.fallback_used) == ("Merhaba", 42, 7, "Gemini", False)


def test_kota_hatasinda_ikincil_saglayiciya_gecer():
    fabrika, istemciler = _istemci_kur({
        BIRINCIL.base_url: _hata(openai.RateLimitError, 429),
        IKINCIL.base_url: _yanit("Yedekten"),
    })
    s = LLMClient(BIRINCIL, IKINCIL, client_factory=fabrika).chat([{"role": "user", "content": "x"}])
    assert s.fallback_used and s.provider == "Groq" and s.content == "Yedekten"
    assert istemciler[IKINCIL.base_url].chat.completions.create.call_args.kwargs["model"] == "model-q"


def test_yanlis_anahtarda_yedege_gecmez_ve_anahtari_sizdirmaz():
    fabrika, istemciler = _istemci_kur({
        BIRINCIL.base_url: _hata(openai.AuthenticationError, 401),
        IKINCIL.base_url: _yanit(),
    })
    with pytest.raises(LLMError) as bilgi:
        LLMClient(BIRINCIL, IKINCIL, client_factory=fabrika).chat([{"role": "user", "content": "x"}])
    assert bilgi.value.kind == "auth"
    assert "gizli-g" not in str(bilgi.value)
    istemciler[IKINCIL.base_url].chat.completions.create.assert_not_called()


def test_yedek_yoksa_kota_hatasi_turkce_mesajla_doner():
    fabrika, _ = _istemci_kur({BIRINCIL.base_url: _hata(openai.RateLimitError, 429)})
    with pytest.raises(LLMError, match="kota") as bilgi:
        LLMClient(BIRINCIL, client_factory=fabrika).chat([{"role": "user", "content": "x"}])
    assert bilgi.value.kind == "rate_limit"


def test_iki_saglayici_da_basarisizsa_iki_hata_da_bildirilir():
    fabrika, _ = _istemci_kur({
        BIRINCIL.base_url: openai.APITimeoutError(request=ISTEK),
        IKINCIL.base_url: _hata(openai.InternalServerError, 503),
    })
    with pytest.raises(LLMError) as bilgi:
        LLMClient(BIRINCIL, IKINCIL, client_factory=fabrika).chat([{"role": "user", "content": "x"}])
    mesaj = str(bilgi.value)
    assert "zaman aşımı" in mesaj and "Yedek sağlayıcı da başarısız" in mesaj and bilgi.value.kind == "server"


def test_bos_cevap_basarili_sayilmaz():
    """Canlı testte bulundu: gpt-oss düşük max_tokens'ta bütçeyi akıl yürütmeye harcayıp boş cevap verdi."""
    bos = _yanit("")
    bos.choices[0].finish_reason = "length"
    fabrika, _ = _istemci_kur({BIRINCIL.base_url: bos})
    with pytest.raises(LLMError, match="boş cevap") as bilgi:
        LLMClient(BIRINCIL, client_factory=fabrika).chat([{"role": "user", "content": "x"}])
    assert bilgi.value.kind == "empty"


def test_max_tokens_ve_zaman_asimi_istemciye_iletilir():
    alinan = {}
    sahte = MagicMock()
    sahte.chat.completions.create.return_value = _yanit()

    def fabrika(**kw):
        alinan.update(kw)
        return sahte

    istemci = LLMClient(BIRINCIL, timeout_s=15, max_retries=1, max_tokens=300, client_factory=fabrika)
    istemci.chat([{"role": "user", "content": "x"}])
    assert alinan["timeout"] == 15 and alinan["max_retries"] == 1
    assert sahte.chat.completions.create.call_args.kwargs["max_tokens"] == 300
