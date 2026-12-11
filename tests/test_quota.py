"""Günlük genel kota ve Streamlit Secrets aktarımı için ağsız testler (bulut dağıtımı hazırlığı).

İstemci testleri gerçek openai istemcisi + sahte HTTP katmanıyla (httpx.MockTransport) çalışır: kota
kancası gerçek gönderim yolunda sınanır (SDK yeniden denemeleri, Instructor düzeltmeleri, yedek sağlayıcı,
zaman aşımı, gömme çağrıları).
"""
import json
import threading
from datetime import date

import httpx
import openai
import pytest
from pydantic import BaseModel, field_validator

from researchpilot.config import ConfigError, ProviderConfig, load_settings, secrets_to_env
from researchpilot.embeddings import Embedder, EmbeddingError
from researchpilot.llm import LLMClient, LLMError
from researchpilot.quota import DAILY_LIMIT_MSG, DailyQuota

TEMEL = {"LLM_BASE_URL": "https://b.example/v1", "LLM_API_KEY": "k", "LLM_MODEL": "m", "EMBED_MODEL": "e"}
BIRINCIL = ProviderConfig("Gemini", "https://g.example/v1", "model-g", "gizli-g")
IKINCIL = ProviderConfig("Groq", "https://q.example/v1", "model-q", "gizli-q")
MESAJ = [{"role": "user", "content": "x"}]
HEMEN = {"retry-after-ms": "1"}  # SDK'nın yeniden deneme beklemesini kısaltır


def _tamamlama(icerik: str):
    return {"id": "1", "object": "chat.completion", "created": 0, "model": "m",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": icerik}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12}}


def _fabrika(yanitlar: dict[str, list], gonderilen: list):
    """base_url → sırayla (durum, gövde) ya da fırlatılacak istisna; gönderilen her isteği kaydeder."""
    def fabrika(*, base_url, api_key, timeout, max_retries):
        kuyruk = list(yanitlar[base_url])

        def isleyici(req):
            gonderilen.append(base_url)
            sonraki = kuyruk.pop(0)
            if isinstance(sonraki, Exception):
                raise sonraki
            kod, govde = sonraki
            return httpx.Response(kod, json=govde, headers=HEMEN)
        return openai.OpenAI(base_url=base_url, api_key=api_key, max_retries=max_retries, timeout=timeout,
                             http_client=httpx.Client(transport=httpx.MockTransport(isleyici)))
    return fabrika


# --- Sayaç -----------------------------------------------------------------------------------------

def test_gunluk_sinir_dolunca_izin_vermez_ve_ertesi_gun_sifirlanir():
    gun = [date(2026, 12, 11)]
    q = DailyQuota(5, today=lambda: gun[0])
    assert q.allows(5) and not q.allows(6)
    assert q.try_acquire(4) and q.remaining == 1
    assert not q.try_acquire(2) and q.used == 4  # yer yoksa hiçbir şey düşülmez
    assert q.try_acquire(1) and q.remaining == 0 and not q.allows(1)
    gun[0] = date(2026, 12, 12)  # Türkiye saatiyle gece yarısı geçti
    assert q.remaining == 5 and q.allows(5)


def test_sinir_sifirsa_kapali():
    q = DailyQuota(0)
    assert all(q.try_acquire(1) for _ in range(1000))
    assert q.allows(10_000) and q.remaining is None and not q.enabled


def test_es_zamanli_isteklerde_sinir_asilmaz():
    """Atomik kontrol + düşme: 8 iş parçacığı × 500 deneme, sınır 1000 → tam 1000 izin, aşım yok."""
    q = DailyQuota(1000)
    izinler = []
    kilit = threading.Lock()

    def calis():
        n = sum(q.try_acquire(1) for _ in range(500))
        with kilit:
            izinler.append(n)
    isler = [threading.Thread(target=calis) for _ in range(8)]
    for t in isler:
        t.start()
    for t in isler:
        t.join()
    assert sum(izinler) == 1000 and q.used == 1000


# --- LLM istemcisi: her HTTP isteği kotadan düşer -------------------------------------------------

def test_sdk_yeniden_denemesi_her_http_istegi_olarak_sayilir():
    q, gonderilen = DailyQuota(10), []
    f = _fabrika({BIRINCIL.base_url: [(500, {"error": {"message": "x"}}), (200, _tamamlama("Tamam"))]}, gonderilen)
    s = LLMClient(BIRINCIL, client_factory=f, max_retries=1, quota=q).chat(MESAJ)
    assert s.content == "Tamam" and s.http_requests == 2 and q.used == 2 and len(gonderilen) == 2


def test_yedek_saglayici_ve_basarisiz_istekler_sayilir():
    q, gonderilen = DailyQuota(10), []
    f = _fabrika({BIRINCIL.base_url: [(429, {"error": {"message": "kota"}})],
                  IKINCIL.base_url: [(200, _tamamlama("Yedekten"))]}, gonderilen)
    s = LLMClient(BIRINCIL, IKINCIL, client_factory=f, max_retries=0, quota=q).chat(MESAJ)
    assert s.fallback_used and q.used == 2 and gonderilen == [BIRINCIL.base_url, IKINCIL.base_url]

    q2 = DailyQuota(10)
    f2 = _fabrika({BIRINCIL.base_url: [(400, {"error": {"message": "geçersiz"}})]}, [])
    with pytest.raises(LLMError):
        LLMClient(BIRINCIL, client_factory=f2, max_retries=0, quota=q2).chat(MESAJ)
    assert q2.used == 1  # başarısız istek de kotadan düşer


def test_cevabi_gelmeyen_zaman_asimi_istekleri_de_sayilir():
    q = DailyQuota(10)
    zaman_asimi = httpx.ReadTimeout("zaman aşımı")
    f = _fabrika({BIRINCIL.base_url: [zaman_asimi, zaman_asimi]}, [])
    with pytest.raises(LLMError):
        LLMClient(BIRINCIL, client_factory=f, max_retries=1, quota=q).chat(MESAJ)
    assert q.used == 2


def test_kota_yeniden_deneme_ortasinda_dolarsa_istek_gonderilmez_ve_yedege_gecilmez():
    q, gonderilen = DailyQuota(1), []
    f = _fabrika({BIRINCIL.base_url: [(500, {"error": {"message": "x"}}), (200, _tamamlama("asla"))],
                  IKINCIL.base_url: [(200, _tamamlama("asla"))]}, gonderilen)
    with pytest.raises(LLMError) as hata:
        LLMClient(BIRINCIL, IKINCIL, client_factory=f, max_retries=2, quota=q).chat(MESAJ)
    assert hata.value.kind == "quota" and str(hata.value) == DAILY_LIMIT_MSG
    assert gonderilen == [BIRINCIL.base_url] and q.used == 1  # 2. deneme ve yedek gönderilmedi


class _Cevap(BaseModel):
    sayi: int

    @field_validator("sayi")
    @classmethod
    def iki_olmali(cls, v):
        if v != 2:
            raise ValueError("sayi 2 olmalı")
        return v


def test_instructor_duzeltme_denemesi_sayilir_ve_kota_dolunca_durur():
    gonderilen = []
    yanit = [(200, _tamamlama(json.dumps({"sayi": 1}))), (200, _tamamlama(json.dumps({"sayi": 2})))]
    q = DailyQuota(5)
    cikti, sonuc = LLMClient(BIRINCIL, client_factory=_fabrika({BIRINCIL.base_url: yanit}, gonderilen),
                             max_retries=0, quota=q).structured(MESAJ, _Cevap, context={}, validation_retries=1)
    assert cikti.sayi == 2 and sonuc.http_requests == 2 and q.used == 2

    q1, gonderilen1 = DailyQuota(1), []
    with pytest.raises(LLMError) as hata:
        LLMClient(BIRINCIL, client_factory=_fabrika({BIRINCIL.base_url: list(yanit)}, gonderilen1),
                  max_retries=0, quota=q1).structured(MESAJ, _Cevap, context={}, validation_retries=1)
    assert hata.value.kind == "quota" and len(gonderilen1) == 1 and q1.used == 1


# --- Gömme istemcisi -------------------------------------------------------------------------------

def _gomme_fabrika(yanitlar: list, gonderilen: list):
    def fabrika(*, base_url, api_key, timeout, max_retries):
        def isleyici(req):
            gonderilen.append(len(json.loads(req.content)["input"]))
            kod, govde = yanitlar.pop(0)
            return httpx.Response(kod, json=govde, headers=HEMEN)
        return openai.OpenAI(base_url=base_url, api_key=api_key, max_retries=max_retries, timeout=timeout,
                             http_client=httpx.Client(transport=httpx.MockTransport(isleyici)))
    return fabrika


def _gomme_yaniti(n):
    return {"object": "list", "model": "e", "usage": {"prompt_tokens": 1, "total_tokens": 1},
            "data": [{"object": "embedding", "index": i, "embedding": [1.0, float(i)]} for i in range(n)]}


def test_gomme_cagrilari_ve_yeniden_denemeleri_sayilir_kota_dolunca_gonderilmez():
    cfg = ProviderConfig("Gemini", "https://g.example/v1", "gomme", "gizli")
    q, gonderilen = DailyQuota(3), []
    e = Embedder(cfg, batch_size=2, max_retries=1, quota=q,
                 client_factory=_gomme_fabrika([(500, {"error": {"message": "x"}}), (200, _gomme_yaniti(2))],
                                               gonderilen))
    assert e.embed(["a", "b"]).shape == (2, 2)
    assert q.used == 2 and gonderilen == [2, 2]  # 1 başarısız + 1 yeniden deneme

    e2 = Embedder(cfg, batch_size=2, max_retries=0, quota=q,
                  client_factory=_gomme_fabrika([(200, _gomme_yaniti(2)), (200, _gomme_yaniti(1))], gonderilen))
    with pytest.raises(EmbeddingError, match="genel istek sınırına ulaşıldı"):
        e2.embed(["c", "d", "e"])  # 1. parti sığar (3/3), 2. parti gönderilmez
    assert q.used == 3 and gonderilen == [2, 2, 2]


# --- Yapılandırma ve sırlar ------------------------------------------------------------------------

def test_gunluk_sinir_ayari_varsayilan_kapatma_ve_hatali_deger():
    assert load_settings(TEMEL).max_requests_per_day == 300
    assert load_settings({**TEMEL, "MAX_REQUESTS_PER_DAY": "0"}).max_requests_per_day == 0
    with pytest.raises(ConfigError, match="MAX_REQUESTS_PER_DAY"):
        load_settings({**TEMEL, "MAX_REQUESTS_PER_DAY": "-1"})


def test_sirlar_tirnaksiz_sayi_ve_mantiksal_degerlerle_aktarilir_var_olan_ezilmez():
    ortam = {"LLM_MODEL": "yereldeki-model"}
    tasinan = secrets_to_env({"LLM_MODEL": "buluttaki-model", "MAX_PAGES": 60, "LLM_TIMEOUT_S": 45.5,
                              "BAYRAK": True, "LLM_API_KEY": "anahtar", "bolum": {"ic": "x"}, "liste": [1]},
                             ortam)
    assert ortam == {"LLM_MODEL": "yereldeki-model", "MAX_PAGES": "60", "LLM_TIMEOUT_S": "45.5",
                     "BAYRAK": "true", "LLM_API_KEY": "anahtar"}
    assert sorted(tasinan) == ["BAYRAK", "LLM_API_KEY", "LLM_TIMEOUT_S", "MAX_PAGES"]
    assert load_settings({**TEMEL, **{k: ortam[k] for k in ("MAX_PAGES", "LLM_TIMEOUT_S")}}).max_pages == 60


def test_varsayilan_openai_istemcisine_kancalar_kurulur():
    """Regresyon: openai 3.x'in varsayılan HTTP istemcisi `httpx2.Client` (httpx.Client'ın alt sınıfı değil).

    Önceden kanca yalnızca `httpx.Client` için kuruluyordu; testler kendi httpx istemcisini verdiği için geçiyor,
    ama gerçek uygulamada ne kota düşülüyor ne de gerçek istek / 429 sayılıyordu (yerel canlı denemede bulundu).
    """
    q = DailyQuota(5)
    llm = LLMClient(BIRINCIL, IKINCIL, quota=q)  # varsayılan fabrika: openai.OpenAI, ağ çağrısı yok
    for istemci in llm._clients.values():
        kancalar = istemci._client.event_hooks
        assert len(kancalar["request"]) == 1 and len(kancalar["response"]) == 1
    e = Embedder(ProviderConfig("Gemini", "https://g.example/v1", "gomme", "gizli"), quota=q)
    assert len(e._client._client.event_hooks["request"]) == 1
