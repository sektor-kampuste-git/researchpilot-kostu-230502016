"""Makale arama (gömme) isteklerinin izlenmesi (KK18, ağsız): gerçek Embedder ve app.py, yalnız HTTP katmanı sahte."""
from __future__ import annotations

import json
import re
import threading

import httpx
import numpy as np
import openai
import pytest
import streamlit as st

from conftest import SAYFA_1, make_pdf
from researchpilot import tracing
from researchpilot.config import ProviderConfig
from researchpilot.embeddings import Embedder, EmbeddingError
from researchpilot.llm import LLMClient
from researchpilot.quota import DailyQuota
from researchpilot.tracing import RequestLog, collect_requests, watch_embedder
from test_app import _calistir, _hak, _metin, _sor, ortam  # noqa: F401
from test_izleme import E, LITE, OSS, QA_CIKTI, _cevap, _fabrika, _hata, _maliyet, _oynat, _satirlar, beklemesiz  # noqa: F401

GERCEK_EMBED = Embedder.embed  # `ortam` bunu sahte vektörle değiştirir; burada gerçek yol sınanır
MODEL, GIZLI = "gemini-embedding-001", "GIZLIMETIN"


def _vektorler(request, usage=None):
    n = len(json.loads(request.content)["input"])
    govde = {"object": "list", "model": MODEL,
             "data": [{"object": "embedding", "index": i, "embedding": [0.125] * 767 + [1.0 + i]} for i in range(n)]}
    if usage is not None:
        govde["usage"] = usage
    return httpx.Response(200, json=govde)


def _usage(n):
    return {"prompt_tokens": n, "total_tokens": n}


def _gomucu(isle, izle=True, **kw):
    e = Embedder(ProviderConfig(name="Sahte", base_url="https://gomme.example/v1", api_key="gizli-anahtar", model=MODEL),
                 client_factory=_fabrika(isle), **kw)
    if izle:
        watch_embedder(e)
    return e


def _calis(e, metinler, oturum="o1"):
    gunluk, hata = RequestLog(oturum, "soru-cevap"), None
    try:
        with collect_requests(gunluk):
            e.embed(metinler)
    except EmbeddingError as err:
        hata = err
    return gunluk, hata


# ---------------------------------------------------------------- kayıt

def test_gomme_istegi_ayri_turde_kaydedilir_ve_icerik_sizmaz(tmp_path):
    g, _ = _calis(_gomucu(lambda r: _vektorler(r, _usage(7))), [f"{GIZLI} soru?"])
    assert g.records == [] and g.unknown_usage == 0  # model toplamlarına karışmaz
    r, = g.embeddings
    assert (r.kind, r.provider, r.model, r.operation, r.stage, r.status, r.http_status, r.input_tokens, r.output_tokens) == (
        "gömme", "Sahte", MODEL, "soru-cevap", "Makale arama", "başarılı", 200, 7, None) and r.usage_known
    satir, = _satirlar(tmp_path)
    assert satir["kind"] == "gömme" and satir["operation_id"] == g.operation_id
    ham = json.dumps(satir, ensure_ascii=False)
    assert not any(x in ham for x in (GIZLI, "gizli-anahtar", "example", "0.125", "embedding\""))
    assert not any(isinstance(v, (list, dict)) for v in satir.values())  # vektör saklanacak alan yok


@pytest.mark.parametrize("usage", [None, {}, _usage(0), {"prompt_tokens": None}, {"prompt_tokens": "7"}, {"prompt_tokens": -1}])
def test_bildirilmeyen_token_bilinmiyor_kalir(usage):
    g, _ = _calis(_gomucu(lambda r: _vektorler(r, usage)), ["a"])
    assert g.embeddings[0].status == "başarılı" and g.embeddings[0].input_tokens is None and not g.embeddings[0].usage_known


def test_onbellekten_gelen_metin_istek_sayilmaz_parti_basina_tek_kayit():
    e = _gomucu(lambda r: _vektorler(r, _usage(5)), batch_size=2)
    assert [r.sequence for r in _calis(e, ["a", "b", "c", "a"])[0].embeddings] == [1, 2]  # 3 farklı metin, 2 parti
    assert _calis(e, ["a", "c"])[0].embeddings == []
    assert len(_calis(e, ["a", "d"])[0].embeddings) == 1


def test_yeniden_deneme_ve_hata_ayri_satirdir(tmp_path):
    adim = _oynat(_hata(429), _hata(503))
    kalan = {"n": 0}

    def isle(request):
        kalan["n"] += 1
        return adim(request) if kalan["n"] < 3 else _vektorler(request, _usage(9))
    g, hata = _calis(_gomucu(isle), ["a"])
    assert hata is None and [(r.retry, r.status, r.error_kind, r.input_tokens) for r in g.embeddings] == [
        (0, "hata", "rate_limit", None), (1, "hata", "server", None), (2, "başarılı", "", 9)]
    ham = json.dumps(_satirlar(tmp_path), ensure_ascii=False)
    assert GIZLI not in ham and "gizli-anahtar" not in ham  # sağlayıcı hata metni yazılmaz


@pytest.mark.parametrize("istisna, tur", [(httpx.ReadTimeout, "timeout"), (httpx.ConnectError, "connection")])
def test_cevap_gelmeyen_gomme_istegi_kaydedilir(istisna, tur):
    g, hata = _calis(_gomucu(_oynat(istisna), max_retries=0), ["a"])
    assert hata and [(r.status, r.error_kind, r.http_status, r.input_tokens) for r in g.embeddings] == [("hata", tur, None, None)]


def test_kota_doluysa_gonderilmeyen_gomme_istegi_kaydedilmez():
    kota = DailyQuota(1)
    e = _gomucu(lambda r: _vektorler(r, _usage(5)), quota=kota, batch_size=1)
    g, hata = _calis(e, ["a", "b"])
    assert hata and [r.status for r in g.embeddings] == ["başarılı"] and not kota.allows(1)


def test_izleme_vektorleri_ve_islem_disi_kullanimi_degistirmez(tmp_path):
    isle = lambda r: _vektorler(r, _usage(5))  # noqa: E731
    izlenen, duz = _gomucu(isle), _gomucu(isle, izle=False)
    assert np.array_equal(izlenen.embed(["a", "b"]), duz.embed(["a", "b"])) and izlenen.api_calls == duz.api_calls == 1
    assert not (tmp_path / "izler").exists()  # etkin işlem yoksa (ör. değerlendirme koşucusu) kayıt da yok


def test_es_zamanli_oturumlarin_gomme_kayitlari_karismaz():
    bariyer, gunlukler = threading.Barrier(2, timeout=10), {}

    def isle(request):
        bariyer.wait()
        return _vektorler(request, _usage(5))
    e = _gomucu(isle)
    isler = [threading.Thread(target=lambda o=o: gunlukler.update({o: _calis(e, [o], o)[0]})) for o in ("o1", "o2")]
    [t.start() for t in isler], [t.join() for t in isler]
    assert {o: [r.session for r in g.embeddings] for o, g in gunlukler.items()} == {"o1": ["o1"], "o2": ["o2"]}


# ---------------------------------------------------------------- uygulama uçtan uca

@pytest.fixture
def uygulama(ortam):
    kutu = {"gomme": lambda r: _vektorler(r, _usage(1000)), "llm": lambda r: _cevap(QA_CIKTI, 3137, 911), "gonderilen": 0}

    def isle(request):
        if not request.url.path.endswith("/embeddings"):
            return kutu["llm"](request)
        kutu["gonderilen"] += 1
        return kutu["gomme"](request)
    ortam.setattr(Embedder, "embed", GERCEK_EMBED)
    for sinif in (LLMClient, Embedder):
        ortam.setitem(sinif.__init__.__kwdefaults__, "client_factory", _fabrika(isle))
    ortam.setenv("LLM_MODEL", LITE)
    ortam.setenv("LLM_FALLBACK_MODEL", OSS)
    st.cache_resource.clear()
    yield kutu
    st.cache_resource.clear()


def _soru(at, metin=f"{GIZLI} soru?"):
    at.checkbox(key=f"qa_sel_{E}").check()
    at.text_area[0].input(metin)
    _sor(at)


def _yukle(at):
    at.checkbox(key="consent").check().run()
    at.file_uploader[0].upload(f"{GIZLI}.pdf", make_pdf([SAYFA_1 * 3, SAYFA_1 * 2])).run()


def _olcu(at):
    return {m.label: m.value.replace("\u00a0", " ") for m in at.metric}


def _usd(token):
    return _maliyet(token, 0, MODEL).replace("\u00a0", " ")


def test_soru_istegi_ayri_gorunur_oturum_hakkindan_dusmez(uygulama, tmp_path):
    at = _calistir()
    assert at.session_state["embed_traces"] == [] and uygulama["gonderilen"] == 0  # örnek derlem önbellekten
    _soru(at)
    assert not at.exception and _hak(at) == "39 / 40"  # yalnız model isteği
    g, = at.session_state["embed_traces"]
    t, = at.session_state["traces"]
    assert g.operation_id == t.operation_id and (t.requests, t.input_tokens, t.provider, t.model) == (1, 3137, "Sahte Birincil", LITE)
    assert len(at.session_state["request_traces"]) == 1
    o = _olcu(at)
    assert (o["Model isteği"], o["Token"]) == ("1", "4.048") and "ayrıca 1 arama isteği" in _metin(at)
    model = _maliyet(3137, 911).replace("\u00a0", " ")
    from test_maliyet import m
    fiyat = m.oku(m.KOK / "fiyatlar.json")["modeller"]
    toplam = m.usd(m.birim_maliyet({"girdi": 3137, "cikti": 911}, fiyat[LITE]) + m.birim_maliyet({"girdi": 1000, "cikti": 0}, fiyat[MODEL]))
    assert (o["Üretken model, liste fiyatıyla"], o["Makale arama (embedding)"], o["Toplam"]) == (f"≈ {model}", f"≈ {_usd(1000)}", f"≈ {toplam}")
    assert o["Tahmini maliyet"] == o["Toplam"] and "Toplam eksiktir" not in _metin(at)
    satirlar = _satirlar(tmp_path)
    assert sorted(s.get("kind", "işlem") for s in satirlar) == ["gömme", "istek", "işlem"]
    assert GIZLI not in json.dumps(satirlar, ensure_ascii=False)
    at.run()
    assert len(at.session_state["embed_traces"]) == 1 and len(_satirlar(tmp_path)) == 3  # yeniden çizim kayıt eklemez
    _soru(at)
    assert len(at.session_state["embed_traces"]) == 1 == uygulama["gonderilen"]  # aynı soru önbellekten
    assert _hak(at) == "38 / 40"


def test_pdf_yukleme_kaydi_model_islemi_olmadan_gorunur(uygulama, tmp_path):
    at = _calistir()
    _yukle(at)
    assert not at.exception and _hak(at) == "40 / 40" and at.session_state["traces"] == []
    kayit = at.session_state["embed_traces"]
    assert len(kayit) == uygulama["gonderilen"] >= 1 and {r.operation for r in kayit} == {"pdf yükleme"}
    ozet, tekil, *kalan = (t.value for t in at.table)
    assert not kalan and ozet["İşlem"].iloc[0] == "PDF yükleme" and ozet["No"].iloc[0] == "—" and len(tekil) == len(kayit)
    o = _olcu(at)
    assert (o["Model isteği"], o["Üretken model, liste fiyatıyla"]) == ("0", "—") and o["Toplam"] == o["Makale arama (embedding)"] != "—"
    assert GIZLI not in json.dumps(_satirlar(tmp_path), ensure_ascii=False) and not any("Henüz işlem yok" in x.value for x in at.markdown)
    n = len(kayit)
    at.run()
    assert len(at.session_state["embed_traces"]) == n


def test_token_bildirilmezse_maliyet_sifir_degil_bilinmiyor(uygulama):
    uygulama["gomme"] = lambda r: _vektorler(r)
    at = _calistir()
    _soru(at)
    o, metin = _olcu(at), _metin(at)
    model = _maliyet(3137, 911).replace("\u00a0", " ")
    assert o["Makale arama (embedding)"] == "Hesaplanamadı" and o["Üretken model, liste fiyatıyla"] == f"≈ {model}"
    assert o["Toplam"] == o["Tahmini maliyet"] == f"en az {model}"
    assert "Toplam eksiktir: 1 makale arama isteği" in metin and "ücretsiz sayılmaz" in metin and "token sayısını bildirmedi" in metin
    gomme = at.table[2].value
    assert gomme["Girdi token"].iloc[0] == "Bilinmiyor" and gomme["Tahmini maliyet"].iloc[0] == "Hesaplanamadı"
    assert "tahmini token" not in metin.lower()


def test_kucuk_maliyet_sifir_gibi_yuvarlanmaz(uygulama):
    uygulama["gomme"] = lambda r: _vektorler(r, _usage(7))
    at = _calistir()
    _soru(at)
    deger = _olcu(at)["Makale arama (embedding)"]
    assert re.fullmatch(r"≈ 0,0000010\d* \$|≈ 0,0000011 \$", deger), deger


def test_gomme_hatasi_kaydedilir_soru_anahtar_kelimeyle_surer(uygulama):
    uygulama["gomme"] = lambda r: _hata(400)
    at = _calistir()
    _yukle(at)
    assert not at.exception and any("yalnızca anahtar kelime" in w.value for w in at.warning)
    r, = at.session_state["embed_traces"]
    assert (r.status, r.error_kind) == ("hata", "bad_request")
    assert at.table[0].value["Hatalı"].iloc[0] == "1" and _olcu(at)["Toplam"] == "Hesaplanamadı"
    assert "sağlayıcı ayrıntısı" not in _metin(at) and "gizli-anahtar" not in _metin(at)


def test_model_hata_verse_de_gomme_kaydi_kalir_ve_cift_sayilmaz(uygulama):
    uygulama["llm"] = lambda r: _hata(400)
    at = _calistir()
    _soru(at)
    t, = at.session_state["traces"]
    assert t.status == "hata" and t.requests == len(at.session_state["request_traces"])
    assert len(at.session_state["embed_traces"]) == 1 and _hak(at) == f"{40 - t.requests} / 40"


def test_baska_oturum_gomme_kayitlarini_gormez(uygulama):
    _soru(_calistir())
    assert _calistir().session_state["embed_traces"] == []
