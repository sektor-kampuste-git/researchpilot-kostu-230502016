"""Tekil istek izleme ve tahmini maliyet (ağsız): gerçek openai istemcisi + sahte HTTP katmanı (httpx.MockTransport)."""
from __future__ import annotations

import json
import threading

import httpx
import openai
import pytest
import streamlit as st

from researchpilot import tracing
from researchpilot.analysis import GROUPS
from researchpilot.config import ProviderConfig
from researchpilot.llm import LLMClient, LLMError
from researchpilot.quota import DailyQuota
from researchpilot.schemas import ANALYSIS_FIELDS, QADraft
from researchpilot.tracing import RequestLog, TracedLLM, TraceRecord, collect_requests, watch_llm
from test_app import _calistir, _hak, _metin, _sec, _sor, ortam  # noqa: F401

E, A = "doc-c601e7ea1989", "doc-b6788b54e92b"
LITE, OSS = "gemini-3.5-flash-lite", "openai/gpt-oss-120b"
GIZLI, NBSP = "GIZLIMETIN", "\u00a0"
QA_CIKTI = {"answer": f"{GIZLI} cevap.", "evidence_status": "yetersiz", "citations": [], "interpretation": None}


def _cevap(icerik, girdi=100, cikti=10, usage=True):
    govde = {"id": "x", "object": "chat.completion", "created": 1, "model": "m", "choices": [
        {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content":
         icerik if isinstance(icerik, str) else json.dumps(icerik, ensure_ascii=False)}}]}
    if usage:
        govde["usage"] = {"prompt_tokens": girdi, "completion_tokens": cikti, "total_tokens": girdi + cikti}
    return httpx.Response(200, json=govde)


def _hata(kod):
    return httpx.Response(kod, json={"error": {"message": f"{GIZLI} sağlayıcı ayrıntısı gizli-anahtar"}})


def _oynat(*adimlar):
    """Sırayla cevap veren (ya da istisna fırlatan) sahte sunucu."""
    kalan = list(adimlar)

    def isle(request):
        adim = kalan.pop(0)
        if isinstance(adim, type) and issubclass(adim, Exception):
            raise adim(f"{GIZLI} ağ ayrıntısı", request=request)
        return adim
    return isle


@pytest.fixture(autouse=True)
def beklemesiz(monkeypatch, tmp_path):
    monkeypatch.setattr("openai._base_client.BaseClient._calculate_retry_timeout", lambda *a, **k: 0)
    monkeypatch.setattr(tracing, "TRACE_DIR", tmp_path / "izler")


def _fabrika(isle):
    return lambda **k: openai.OpenAI(**k, http_client=httpx.Client(transport=httpx.MockTransport(isle)))


def _istemci(isle, kota=None, yedek=True, deneme=2):
    p = [ProviderConfig(name=n, base_url=f"https://{n}.example/v1", api_key="gizli-anahtar", model=m)
         for n, m in (("bir", LITE), ("iki", OSS))]
    llm = LLMClient(p[0], p[1] if yedek else None, max_retries=deneme, client_factory=_fabrika(isle), quota=kota)
    watch_llm(llm)
    return llm


def _cagir(llm, oturum="o1"):
    gunluk, hata, sonuc = RequestLog(oturum, "soru-cevap"), None, None
    sarili = TracedLLM(llm, gunluk, lambda _: ("Cevap", "qa_v2", False))
    try:
        with collect_requests(gunluk):
            sonuc = sarili.structured([{"role": "user", "content": GIZLI}], QADraft, context={"passages": {}})
    except LLMError as err:
        hata = err
    return gunluk, sonuc, hata


def _satirlar(tmp_path):
    return [json.loads(x) for d in sorted((tmp_path / "izler").glob("*.jsonl"))
            for x in d.read_text(encoding="utf-8").splitlines()]


# ---------------------------------------------------------------- tekil kayıt

def test_tek_istek_tum_alanlariyla_kaydedilir_ve_metin_sizmaz(tmp_path):
    g, sonuc, _ = _cagir(_istemci(_oynat(_cevap(QA_CIKTI, 3137, 911))))
    r, = g.records
    assert (r.provider, r.model, r.stage, r.prompt_version, r.status, r.http_status) == (
        "bir", LITE, "Cevap", "qa_v2", "başarılı", 200)
    assert (r.input_tokens, r.output_tokens, r.retry, r.correction, r.fallback, r.error_kind) == (3137, 911, 0, False, False, "")
    satir, = _satirlar(tmp_path)
    assert satir["kind"] == "istek" and satir["operation_id"] == g.operation_id and satir["time_utc"]
    ham = json.dumps(satir, ensure_ascii=False)
    assert GIZLI not in ham and "gizli-anahtar" not in ham and "example" not in ham
    assert sonuc[1].input_tokens == 3137  # model cevabı değişmeden geçti


def test_yeniden_deneme_ayri_satirdir_ve_tokeni_bilinmiyor_kalir(tmp_path):
    g, _, _ = _cagir(_istemci(_oynat(_hata(503), _hata(429), _cevap(QA_CIKTI))))
    assert [(r.retry, r.status, r.error_kind, r.http_status) for r in g.records] == [
        (0, "hata", "server", 503), (1, "hata", "rate_limit", 429), (2, "başarılı", "", 200)]
    assert [r.input_tokens for r in g.records] == [None, None, 100] and g.unknown_usage == 2
    assert not any(r.correction or r.fallback for r in g.records)
    ham = json.dumps(_satirlar(tmp_path), ensure_ascii=False)
    assert GIZLI not in ham and "ayrıntısı" not in ham and "gizli-anahtar" not in ham


@pytest.mark.parametrize("istisna, tur", [(httpx.ReadTimeout, "timeout"), (httpx.ConnectTimeout, "timeout"),
                                          (httpx.ConnectError, "connection")])
def test_cevap_gelmeyen_istek_de_kaydedilir(tmp_path, istisna, tur):
    g, _, hata = _cagir(_istemci(_oynat(istisna, istisna), yedek=False, deneme=1))
    assert [(r.retry, r.status, r.error_kind, r.http_status, r.input_tokens) for r in g.records] == [
        (0, "hata", tur, None, None), (1, "hata", tur, None, None)]
    assert hata.kind == tur and hata.usage.http_requests == 0  # llm.py yalnız gelen cevapları sayar
    assert GIZLI not in json.dumps(_satirlar(tmp_path), ensure_ascii=False)


def test_duzeltme_istegi_ayri_satirdir_ilk_cevap_kullanilamadi_olur():
    g, sonuc, _ = _cagir(_istemci(_oynat(_cevap("{bozuk", 100, 10), _cevap(QA_CIKTI, 200, 20))))
    assert [(r.status, r.error_kind, r.correction, r.retry) for r in g.records] == [
        ("geçersiz çıktı", "validation", False, 0), ("başarılı", "", True, 0)]
    assert [(r.input_tokens, r.output_tokens) for r in g.records] == [(100, 10), (200, 20)]  # ikisi de tüketimdir
    assert (sonuc[1].input_tokens, sonuc[1].output_tokens) == (300, 30)  # tekil toplam = llm.py toplamı


def test_duzeltme_de_gecmezse_son_istek_basarili_gorunmez():
    g, _, hata = _cagir(_istemci(_oynat(_cevap("{bozuk"), _cevap("{bozuk"))))
    assert hata.kind == "validation" and [r.status for r in g.records] == ["geçersiz çıktı"] * 2


def test_yedege_geciste_gercek_saglayici_ve_model_yazilir():
    g, sonuc, _ = _cagir(_istemci(_oynat(_hata(503), httpx.ReadTimeout, _cevap(QA_CIKTI)), deneme=1))
    assert [(r.provider, r.model, r.fallback, r.retry, r.status, r.correction) for r in g.records] == [
        ("bir", LITE, False, 0, "hata", False), ("bir", LITE, False, 1, "hata", False), ("iki", OSS, True, 0, "başarılı", False)]
    assert sonuc[1].fallback_used


def test_kota_doluysa_gonderilmeyen_istek_kaydedilmez():
    kota = DailyQuota(1)
    llm = _istemci(_oynat(_hata(503), _cevap(QA_CIKTI)), kota=kota)
    g, _, hata = _cagir(llm)
    assert hata.kind == "quota" and [r.http_status for r in g.records] == [503]


def test_usage_yoksa_sifir_degil_bilinmiyor():
    g, _, _ = _cagir(_istemci(_oynat(_cevap(QA_CIKTI, usage=False))))
    assert g.records[0].status == "başarılı" and g.records[0].input_tokens is None and g.unknown_usage == 1


def test_ortak_istemcide_es_zamanli_oturumlar_karismaz():
    bariyer = threading.Barrier(2, timeout=10)

    def isle(request):
        bariyer.wait()  # iki istek de aynı anda uçuşta
        return _cevap(QA_CIKTI)
    llm, gunlukler = _istemci(isle), {}
    isler = [threading.Thread(target=lambda o=o: gunlukler.update({o: _cagir(llm, o)[0]})) for o in ("o1", "o2")]
    [t.start() for t in isler], [t.join() for t in isler]
    assert {o: [r.session for r in g.records] for o, g in gunlukler.items()} == {"o1": ["o1"], "o2": ["o2"]}


def test_gunluk_disinda_istemci_aynen_calisir(tmp_path):
    llm = _istemci(_oynat(_cevap("merhaba")))
    assert llm.chat([{"role": "user", "content": "x"}]).content == "merhaba" and not (tmp_path / "izler").exists()


def test_eski_toplu_satirlar_okunur_ve_degismez(tmp_path):
    eski = {"session": "a", "operation": "analiz", "status": "başarılı", "provider": "Google Gemini, Groq", "model": f"{LITE}, {OSS}",
            "prompt_version": "analysis_v3", "documents": 1, "requests": 9, "input_tokens": 5, "output_tokens": 6,
            "latency_ms": 7, "fallback_used": True, "error_kind": "", "time_utc": "2026-12-23T18:29:31+00:00"}
    dosya = tmp_path / "izler" / "2026-12-23.jsonl"
    dosya.parent.mkdir()
    dosya.write_text(json.dumps(eski) + "\n", encoding="utf-8")
    kayit = TraceRecord(**eski)
    assert kayit.operation_id == "" and kayit.unknown_usage == 0
    tracing.write_trace(kayit)
    satirlar = dosya.read_text(encoding="utf-8").splitlines()
    assert json.loads(satirlar[0]) == eski and "kind" not in json.loads(satirlar[1])


# ---------------------------------------------------------------- uygulama uçtan uca

@pytest.fixture
def uygulama(ortam):
    """Gerçek app.py + gerçek LLMClient; yalnız HTTP katmanı sahte. `isle` testte değiştirilir."""
    kutu = {"isle": None}
    ortam.setitem(LLMClient.__init__.__kwdefaults__, "client_factory", _fabrika(lambda r: kutu["isle"](r)))
    ortam.setenv("LLM_MODEL", LITE)
    ortam.setenv("LLM_FALLBACK_MODEL", OSS)
    st.cache_resource.clear()
    yield kutu
    st.cache_resource.clear()


def _model(hatali_alan=None, usage=True):
    """Şemaya göre cevap veren sahte model; `hatali_alan` ilk istendiğinde kaynakta olmayan bir alıntı verir."""
    durum = {"hatali": hatali_alan}

    def isle(request):
        metin = json.loads(request.content)["messages"][0]["content"]
        if "AnalizTaslagi" in metin:
            adlar = [n for _, ks, _ in GROUPS for n in ks if f'"{n}": {{' in metin]
            cikti = {n: {"status": "bulunamadı", "value": None, "citations": []} for n in adlar}
            if durum["hatali"] in adlar:
                cikti[durum["hatali"]] = {"status": "bulundu", "value": f"{GIZLI}", "citations": [
                    {"source_id": "K1", "quote": "bu alıntı kaynakta hiç geçmiyor"}]}
                durum["hatali"] = None
            return _cevap(cikti, 1000, 100, usage)
        if "metric_values" in metin:
            return _cevap({"warnings": [], "metric_values": [], "overview": None}, 3000, 300, usage)
        return _cevap(QA_CIKTI, 3137, 911, usage)
    return isle


def _soru(at):
    at.checkbox(key=f"qa_sel_{E}").check()
    at.text_area[0].input(f"{GIZLI} soru?")
    _sor(at)


def _analiz(at):
    at.selectbox[0].set_value(E)
    next(b for b in at.button if b.label == "Analiz et").click().run()


def _karsilastir(at):
    _sec(at, E, A)
    at.button(key="cmp_submit").click().run()


def _maliyet(girdi, cikti, model=LITE):
    from test_maliyet import m
    return m.usd(m.birim_maliyet({"girdi": girdi, "cikti": cikti}, m.oku(m.KOK / "fiyatlar.json")["modeller"][model])).replace(" ", NBSP)


def test_uc_islemin_her_istegi_ayri_gorunur_ve_toplamlar_tutar(uygulama, tmp_path):
    uygulama["isle"] = _model(hatali_alan="datasets")
    at = _calistir()
    _soru(at), _analiz(at), _karsilastir(at)
    assert not at.exception
    izler, istekler = at.session_state["traces"], at.session_state["request_traces"]
    assert [(t.operation, t.requests) for t in izler] == [("soru-cevap", 1), ("analiz", 4), ("karşılaştırma", 4)]
    # karşılaştırma önbellekteki analizi kullandı: yalnız öbür makale (3) + karşılaştırma (1)
    assert [r.stage for r in istekler] == [
        "Cevap", "Analiz: Amaç", "Analiz: Yöntem", "Analiz: Yöntem", "Analiz: Metrikler",
        *[f"{m} · Analiz: {g}" for m in [istekler[5].stage[:2]] for g in ("Amaç", "Yöntem", "Metrikler")], "Karşılaştırma"]
    assert [r.correction for r in istekler] == [False] * 3 + [True] + [False] * 5
    assert {r.prompt_version for r in istekler} == {"qa_v2", "analysis_v3", "compare_v2"}
    for t in izler:  # tekil = toplam, çift sayım yok
        kendi = [r for r in istekler if r.operation_id == t.operation_id]
        assert (t.requests, t.input_tokens, t.output_tokens) == (
            len(kendi), sum(r.input_tokens for r in kendi), sum(r.output_tokens for r in kendi))
    assert _hak(at) == "31 / 40" and next(m.value for m in at.metric if m.label == "Model isteği") == "9"
    ozet, tekil, maliyet = (t.value for t in at.table)
    assert list(tekil["No"]) == ["3.1", "3.2", "3.3", "3.4", "2.1", "2.2", "2.3", "2.4", "1.1"]
    assert tekil["Tür"].iloc[6] == "Düzeltme" and tekil["Girdi token"].iloc[8] == "3.137"
    # maliyet: ortak fonksiyonla aynı
    assert tekil["Tahmini maliyet"].iloc[8] == f"≈{NBSP}{_maliyet(3137, 911)}"
    assert list(maliyet["Tahmini maliyet"]) == [f"≈{NBSP}{_maliyet(6000, 600)}", f"≈{NBSP}{_maliyet(4000, 400)}", f"≈{NBSP}{_maliyet(3137, 911)}"]
    assert next(m.value for m in at.metric if "liste fiyatıyla" in m.label) == f"≈{NBSP}{_maliyet(13137, 1911)}"
    assert "fatura değildir" in _metin(at) and "embedding" in _metin(at) and "23.12.2026" in _metin(at)
    satirlar = _satirlar(tmp_path)
    assert sum(s.get("kind") == "istek" for s in satirlar) == 9 and sum("kind" not in s for s in satirlar) == 3
    ham = json.dumps(satirlar, ensure_ascii=False)
    assert not any(x in ham for x in (GIZLI, "gizli-anahtar", "doc-", "BERT", "example"))
    baska = _calistir()  # başka oturum bu kayıtları görmez
    assert baska.session_state["request_traces"] == [] and not baska.table


def test_yedege_geciste_maliyet_modele_gore_ve_en_az_yazilir(uygulama):
    model = _model()

    def isle(request):
        if "birincil" in str(request.url):
            return _hata(503)
        return model(request)
    uygulama["isle"] = isle
    at = _calistir()
    _soru(at)
    t, = at.session_state["traces"]
    assert t.provider == "Sahte Birincil, Sahte İkincil" and t.model == f"{LITE}, {OSS}" and t.fallback_used
    tekil = at.table[1].value
    assert t.requests == len(tekil) >= 2 and list(tekil["Tahmini maliyet"])[-1] == f"≈{NBSP}{_maliyet(3137, 911, OSS)}"
    assert set(tekil["Tahmini maliyet"][:-1]) == {"Bilinmiyor"} and set(tekil["Girdi token"][:-1]) == {"Bilinmiyor"}
    assert next(m.value for m in at.metric if "liste fiyatıyla" in m.label) == f"en{NBSP}az{NBSP}{_maliyet(3137, 911, OSS)}"
    assert at.table[0].value["Girdi token"].iloc[0] == "en az 3.137" and "ücretsiz sayılmaz" in _metin(at)


def test_zaman_asimi_uygulamada_gorunur_ve_haktan_duser(uygulama, tmp_path):
    def isle(request):
        raise httpx.ReadTimeout(GIZLI, request=request)
    uygulama["isle"] = isle
    at = _calistir()
    _soru(at)
    t, = at.session_state["traces"]
    assert t.status == "hata" and t.requests == len(at.session_state["request_traces"]) == t.unknown_usage > 0
    assert _hak(at) == f"{40 - t.requests} / 40"
    assert all("Zaman aşımı" in d for d in at.table[1].value["Durum"])
    assert next(m.value for m in at.metric if "liste fiyatıyla" in m.label) == "Hesaplanamadı"
    assert GIZLI not in json.dumps(_satirlar(tmp_path), ensure_ascii=False)


def test_fiyati_olmayan_model_sifir_gosterilmez(uygulama, ortam):
    ortam.setenv("LLM_MODEL", "fiyatsiz-model")
    st.cache_resource.clear()
    uygulama["isle"] = _model()
    at = _calistir()
    _soru(at)
    assert list(at.table[1].value["Tahmini maliyet"]) == ["Fiyat tanımlı değil"]
    assert list(at.table[2].value["Tahmini maliyet"]) == ["Hesaplanamadı"] and not at.exception


def test_eski_toplu_kayit_icin_maliyet_ve_tekil_istek_uydurulmaz(uygulama):
    uygulama["isle"] = _model()
    at = _calistir()
    at.session_state["traces"] = [TraceRecord(session="x", operation="analiz", status="başarılı", provider="A, B", requests=9,
                                              model=f"{LITE}, {OSS}", input_tokens=500, output_tokens=50, latency_ms=10)]
    at.run()
    assert len(at.table) == 2 and any("1 işlemin tekil istek kaydı yok" in c.value for c in at.caption)
    assert at.table[1].value.iloc[0][["Tahmini maliyet", "Eksik bilgi"]].tolist() == ["Hesaplanamadı", "Tekil kayıt yok"]
    _soru(at)
    assert next(m.value for m in at.metric if "liste fiyatıyla" in m.label).startswith("en az".replace(" ", NBSP))


def test_metinler_kesin_sinir_vermez_ve_model_suresini_ayirir(uygulama):
    uygulama["isle"] = _model()
    at = _calistir()
    _soru(at)
    metin = _metin(at)
    assert "en fazla 6" not in metin and "Genellikle 3 istek harcar" in metin and "sayı artar" in metin
    assert [m.label for m in at.metric][:4] == ["Model isteği", "Token", "Ortalama model süresi", "Tahmini maliyet"]
    assert "sizin beklediğiniz süre daha uzundur" in metin and "Toplam süre" not in metin


def test_asama_adlari_butun_analiz_alanlarini_kapsar():
    assert {n for _, ks, _ in GROUPS for n in ks} == set(ANALYSIS_FIELDS)
    assert len({label.split(",")[0] for label, _, _ in GROUPS}) == len(GROUPS)
