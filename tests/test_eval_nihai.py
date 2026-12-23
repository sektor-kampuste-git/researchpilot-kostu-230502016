"""Kesintiye dayanıklı nihai koşu (eval/nihai_kosu.py) ve D etiket formu (eval/etiket_dogrulama.py). Gerçek ağ YOK."""
from __future__ import annotations

import copy
import json

import httpx
import openai
import pytest

from eval import calistir as C
from eval import etiket_dogrulama as E
from eval import hakem_kosu as HK
from eval import nihai_kosu as N
from eval import ornekleme, puanlama
from tests.test_eval_calistir import ENV, GEMINI_KEY, GROQ_KEY, FakeEmbedClient, FakeLLM, _completion, no_real_network  # noqa: F401,E501


HAKEM_ENV = {"HAKEM_BASE_URL": "https://generativelanguage.googleapis.com/v1beta/openai/",
             "HAKEM_API_KEY": "TEST-HAKEM-ANAHTAR-5555555555", "HAKEM_MODEL": "hakem-test-modeli"}


class Kesilen(FakeLLM):
    """`kes`. istekte (1'den) verilen kipte bozulur; sonrakiler sağlamdır."""

    def __init__(self, kes=0, kip="503"):
        super().__init__()
        self.kes, self.kip = kes, kip

    def factory(self, **kw):
        c = super().factory(**kw)
        asil = c._client._transport.handler

        def handler(req):
            if len(self.hosts) + 1 == self.kes:
                self.hosts.append(req.url.host)
                if self.kip == "baglanti":
                    raise httpx.ConnectError("koptu", request=req)
                if self.kip == "zaman":
                    raise httpx.ReadTimeout("gec", request=req)
                if self.kip == "oldur":
                    raise KeyboardInterrupt
                return httpx.Response(int(self.kip), json={"error": {"message": "x"}})
            return asil(req)
        return openai.OpenAI(base_url=kw["base_url"], api_key=kw["api_key"], max_retries=kw["max_retries"],
                             http_client=httpx.Client(transport=httpx.MockTransport(handler)))


def kos(tmp, ad, fake, sinir=200, saglayici="groq", ek=()):
    a = N.parse_args(["--saglayici", saglayici, "--gunluk", ad, "--sinir", str(sinir), "--aralik", "0", "--bm25",
                      "--taslak-izni", "--dizin", str(tmp / "parcalar"), "--sonuc-dizini", str(tmp / "sonuc"), *ek])
    (tmp / "sonuc").mkdir(exist_ok=True)
    return N.kos(a, istemci=fake.factory, out=lambda s: None, env_vars=ENV, sleep=lambda s: None)


def gunluk(tmp, ad, s="groq"):
    return (tmp / "parcalar" / s / f"istek_gunlugu_{ad}.jsonl").read_text(encoding="utf-8")


def icerik(r):
    """Süre dışında kalan kayıt."""
    out = copy.deepcopy(r["vakalar"])
    for v in out:
        v.pop("sure_ms"), v["kullanim"].pop("llm_gecikme_ms")
    return out


@pytest.fixture(scope="module")
def duz(tmp_path_factory):
    """Sarmalayıcısız normal koşu: karşılaştırma ölçütü."""
    f = FakeLLM()
    return C.run(C.parse_args(["--saglayici", "groq", "--bm25"]), env_vars=ENV, client_factory=f.factory,
                 out_dir=tmp_path_factory.mktemp("duz"), out=lambda s: None), len(f.hosts)


@pytest.mark.parametrize("kip", ["503", "429", "baglanti", "zaman"])
def test_kesinti_sonrasi_devam_kesintisiz_kosuyla_ayni_sonucu_verir(tmp_path, duz, kip):
    ilk = Kesilen(kes=30, kip=kip)                       # analizlerin ortasında bozulur
    r1 = kos(tmp_path, "1", ilk)
    assert len(ilk.hosts) == 30 and "nihai_dosya" not in r1 and r1["meta"]["durdurma_sebebi"]
    assert not list((tmp_path / "sonuc").iterdir())      # yarım koşu nihai sonuç gibi yazılmaz
    ikinci = FakeLLM()
    ek = []
    if kip in ("baglanti", "zaman"):                     # cevabı gelmeyen istek onaysız tekrarlanmaz
        with pytest.raises(SystemExit, match="belirsiz"):
            kos(tmp_path, "onaysiz", FakeLLM())
        ek = ["--belirsiz-onay", ",".join(N.belirsizler(tmp_path / "parcalar" / "groq"))]
    r2 = kos(tmp_path, "2", ikinci, ek=ek)
    assert icerik(r2) == icerik(duz[0]) and r2["nihai_dosya"]
    assert len(ikinci.hosts) < duz[1] - 20               # biten vakalar yeniden istenmedi
    assert gunluk(tmp_path, "1").count("gonderiliyor") == 30


def test_surec_olurse_biten_vakalar_ve_istek_kaydi_kalir(tmp_path):
    with pytest.raises(KeyboardInterrupt):
        kos(tmp_path, "1", Kesilen(kes=5, kip="oldur"))
    biten = {y.stem for y in (tmp_path / "parcalar" / "groq").glob("*.pkl")}
    assert len(biten - {"GA01", "GA02", "GA03", "GA04", "ZR02"}) == 4    # LLM'li 4 vaka bitti, 5. istekte kesildi
    assert gunluk(tmp_path, "1").count("gonderiliyor") == 5
    f = FakeLLM()
    with pytest.raises(SystemExit, match="belirsiz"):
        kos(tmp_path, "2", f)
    assert not f.hosts


class Ariza(FakeLLM):
    """Verilen sıradaki istekler belirtilen kodla bozulur."""

    def __init__(self, bozuk: dict[int, int]):
        super().__init__()
        self.bozuk = bozuk

    def factory(self, **kw):
        asil = super().factory(**kw)._client._transport.handler

        def handler(req):
            if kod := self.bozuk.get(len(self.hosts) + 1):
                self.hosts.append(req.url.host)
                return httpx.Response(kod, json={"error": {"message": "x"}})
            return asil(req)
        return openai.OpenAI(base_url=kw["base_url"], api_key=kw["api_key"], max_retries=kw["max_retries"],
                             http_client=httpx.Client(transport=httpx.MockTransport(handler)))


def surdur(tmp, fake, *ek, sinir=200):
    a = N.parse_args(["--saglayici", "groq", "--gunluk", "1", "--sinir", str(sinir), "--aralik", "0", "--bm25",
                      "--taslak-izni", "--dizin", str(tmp / "parcalar"), "--sonuc-dizini", str(tmp / "sonuc"), *ek])
    (tmp / "sonuc").mkdir(exist_ok=True)
    uyku = []
    return N.surdur(a, uyu=uyku.append, istemci=fake.factory, out=lambda s: None, env_vars=ENV,
                    sleep=lambda s: None), uyku


def test_503_sonrasi_bekleyip_ayni_sonucla_tamamlar(tmp_path, duz):
    f = Ariza({3: 503, 4: 503, 30: 503})
    r, uyku = surdur(tmp_path, f, "--tekrar", "5")
    assert r["nihai_dosya"] and icerik(r) == icerik(duz[0]) and uyku == [60.0] * 3


def test_503_surdurme_toplam_siniri_asmaz_ve_varsayilan_kapali(tmp_path):
    f = Ariza({3: 503, 6: 503})
    (tmp_path / "a").mkdir()
    r, _ = surdur(tmp_path / "a", f, "--tekrar", "9", sinir=8)
    assert len(f.hosts) == 8 and "nihai_dosya" not in r
    f = Ariza({3: 503})
    (tmp_path / "b").mkdir()
    _, uyku = surdur(tmp_path / "b", f)
    assert len(f.hosts) == 3 and not uyku


@pytest.mark.parametrize("kod", [429, 500])
def test_503_disindaki_hatada_surdurmez(tmp_path, kod):
    f = Ariza({3: kod})
    _, uyku = surdur(tmp_path, f, "--tekrar", "5")
    assert len(f.hosts) == 3 and not uyku


def test_istek_siniri_kesindir_ve_gunluk_yeniden_kullanilmaz(tmp_path):
    f = FakeLLM()
    r = kos(tmp_path, "1", f, sinir=7)
    assert len(f.hosts) == 7 and "nihai_dosya" not in r
    with pytest.raises(SystemExit, match="zaten var"):
        kos(tmp_path, "1", FakeLLM())


def test_parcali_kosu_karsilastirmada_analizleri_yeniden_kullanir(tmp_path, duz):
    kos(tmp_path, "1", FakeLLM(), ek=["--kategori", "soru_cevap,zorlayici,getirme"])
    r = kos(tmp_path, "2", FakeLLM())
    kr = next(v for v in r["vakalar"] if v["id"] == "KR05")
    assert {a["makale"] for a in kr["yeniden_kullanilan_analizler"]} == {"A", "B", "D", "E"}
    assert icerik(r) == icerik(duz[0])


def test_dogrulama_hatasi_sonuctur_yeniden_denenmez(tmp_path):
    r = kos(tmp_path, "1", FakeLLM("bozuk"), ek=["--vaka", "SC01"])
    assert r["vakalar"][0]["durum"] == "dogrulama_hatasi"
    f = FakeLLM()
    assert kos(tmp_path, "2", f, ek=["--vaka", "SC01"])["vakalar"][0]["durum"] == "dogrulama_hatasi" and not f.hosts


def test_farkli_ayarla_uretilen_kayit_karistirilmaz(tmp_path):
    kos(tmp_path, "1", FakeLLM(), ek=["--vaka", "SC01"])
    a = N.parse_args(["--saglayici", "groq", "--gunluk", "2", "--sinir", "9", "--aralik", "0", "--bm25", "--vaka",
                      "SC01", "--taslak-izni", "--dizin", str(tmp_path / "parcalar")])
    with pytest.raises(SystemExit, match="farklı ayar"):
        N.kos(a, istemci=FakeLLM().factory, out=lambda s: None, env_vars={**ENV, "LLM_FALLBACK_MODEL": "baska"})


def test_dondurma_olmadan_baslamaz(tmp_path, monkeypatch):
    monkeypatch.setattr(N.dondurma, "dogrula", lambda: {"durum": "yok", "uyumlu": False})
    a = N.parse_args(["--saglayici", "groq", "--gunluk", "1", "--sinir", "9", "--aralik", "0", "--dizin", str(tmp_path)])
    f = FakeLLM()
    with pytest.raises(SystemExit, match="dondurulmamış"):
        N.kos(a, istemci=f.factory, env_vars=ENV)
    assert not f.hosts


def test_diske_anahtar_yazilmaz(tmp_path):
    kos(tmp_path, "1", FakeLLM(), ek=["--vaka", "SC01"])
    for y in tmp_path.rglob("*"):
        if y.is_file():
            assert GROQ_KEY.encode() not in y.read_bytes() and GEMINI_KEY.encode() not in y.read_bytes()


# ---------------------------------------------------------------- etiket formu

@pytest.fixture()
def sonuclar(duz):
    return {"groq": copy.deepcopy(duz[0]), "gemini": copy.deepcopy(duz[0])}


def test_form_ilk_parca_iki_saglayicidan_on_birim_ve_kor(tmp_path, sonuclar):
    dosyalar, cozum = E.olustur(1, sonuclar, tmp_path)
    form, anahtar, sablon = (y.read_text(encoding="utf-8") for y in dosyalar)
    birimler = list(json.loads(anahtar)["form_id_birim"].values())
    assert len(birimler) == 10 and sum(b.endswith("@groq") for b in birimler) == 5
    for gizli in ("groq", "gemini", "gecti", "yanlis_cevap", "@groq", "@gemini", "sc08", "birim_cozumu"):
        assert gizli not in form.lower()
    assert "Bağımsız etiketleme" in form and all(e["etiket"] is None for e in json.loads(sablon)["etiketler"])
    with pytest.raises(SystemExit, match="zaten var"):
        E.olustur(1, sonuclar, tmp_path)


def test_parcalar_plani_tam_ve_cakismasiz_kaplar(tmp_path, sonuclar):
    hepsi = []
    for p in (1, 2, 3):
        hepsi += json.loads(E.olustur(p, sonuclar, tmp_path)[0][1].read_text(encoding="utf-8"))["form_id_birim"].values()
    plan = json.loads(ornekleme.PLAN_PATH.read_text(encoding="utf-8"))
    assert sorted(hepsi) == sorted(b["birim_id"] for b in plan["dogrulama"]) and len(hepsi) == 16


def test_yarim_kosuda_form_yedege_kaymaz(tmp_path, sonuclar):
    next(v for v in sonuclar["groq"]["vakalar"] if v["id"] == "SC07")["durum"] = "calistirilmadi"
    with pytest.raises(SystemExit, match="SC07@groq"):
        E.olustur(1, sonuclar, tmp_path)


def test_groq_ilk_parcasi_ilk_formu_uretmeye_yeter(tmp_path, sonuclar):
    sonuclar["groq"]["vakalar"] = [v for v in sonuclar["groq"]["vakalar"] if v["kategori"] not in ("analiz", "karsilastirma")]
    assert all(c["sonuc"] == "kullanildi" for c in E.olustur(1, sonuclar, tmp_path)[1])
    with pytest.raises(SystemExit, match="AN05@groq"):
        E.olustur(3, sonuclar, tmp_path)


def test_denetle_eksikleri_soyler(tmp_path, sonuclar):
    y = E.olustur(1, sonuclar, tmp_path)[0][2]
    assert len(E.denetle(1, tmp_path)) >= 10
    d = json.loads(y.read_text(encoding="utf-8"))
    d.update(etiketleyen="Öğrenci", tarih="2026-12-23", kesin=True)
    for e in d["etiketler"]:
        e.update(etiket="dogru", gerekce="x", etiketleme_yontemi="bagimsiz_insan")
    y.write_text(json.dumps(d), encoding="utf-8")
    assert E.denetle(1, tmp_path) == []
    d["etiketler"][0]["etiketleme_yontemi"] = "yz_destekli_insan"
    y.write_text(json.dumps(d), encoding="utf-8")
    assert len(E.denetle(1, tmp_path)) == 1


def test_sarmalayici_calistir_modulunu_eski_haline_dondurur(tmp_path):
    asil = C.classify
    kos(tmp_path, "1", FakeLLM(), ek=["--vaka", "SC01"])
    assert C.classify is asil and puanlama.EVAL_PATH.exists()


def test_gomme_hatasi_vakayi_bitmis_saymaz_ve_devamda_hibrit_tamamlanir(tmp_path, monkeypatch):
    monkeypatch.setattr(C, "embed_cache_status", lambda *a: {"uyumlu": True, "eksik": 0})
    monkeypatch.setattr(C, "EMBED_CACHE", tmp_path / "onbellek.npz")
    gercek = C.build_corpus
    monkeypatch.setattr(C, "build_corpus", lambda belgeler, e: gercek(belgeler, None))
    r = {"kalan": 1}
    asil = C.qa_mod.retrieve

    def retrieve(corpus, soru, ids):
        if r["kalan"]:
            r["kalan"] -= 1
            raise C.EmbeddingError("gömme yok")
        return asil(corpus, soru, ids)
    monkeypatch.setattr(C.qa_mod, "retrieve", retrieve)
    a = ["--saglayici", "groq", "--sinir", "9", "--aralik", "0", "--vaka", "SC01,SC02", "--taslak-izni",
         "--dizin", str(tmp_path / "p")]
    kw = dict(out=lambda s: None, env_vars=ENV, sleep=lambda s: None, embed_client_factory=lambda **k: FakeEmbedClient())
    f = FakeLLM()
    ilk = N.kos(N.parse_args([*a, "--gunluk", "1"]), istemci=f.factory, **kw)
    assert [v["durum"] for v in ilk["vakalar"]][0] == "api_hatasi" and not f.hosts     # SC02'ye geçilmedi
    son = N.kos(N.parse_args([*a, "--gunluk", "2"]), istemci=f.factory, **kw)
    assert not any(N.altyapi_hatasi(v) for v in son["vakalar"]) and len(f.hosts) == 1   # SC02 gömmesiz eşleşme bulmaz


# ---------------------------------------------------------------- hakem koşusu

class SahteHakem:
    """KR-A/A girdisine geçersiz ({}) cevap döner; `kes`. istekte bozulur."""

    def __init__(self, kes=0, kip="503"):
        self.n, self.kes, self.kip = 0, kes, kip

    def factory(self, **kw):
        def handler(req):
            self.n += 1
            if self.n == self.kes:
                if self.kip == "oldur":
                    raise KeyboardInterrupt
                if self.kip == "zaman":
                    raise httpx.ReadTimeout("gec", request=req)
                return httpx.Response(503, json={"error": {"message": "x"}})
            return httpx.Response(200, json=_completion({}))
        return openai.OpenAI(base_url=kw["base_url"], api_key=kw["api_key"], max_retries=0,
                             http_client=httpx.Client(transport=httpx.MockTransport(handler)))


def hakem_kos(tmp, ad, fake, sinir=40):
    satir = []
    kod = HK.calistir(HK.ayar_plani(tmp), tmp / f"{ad}.jsonl", sinir, env=HAKEM_ENV, aralik=0, taslak=True,
                      istemci=fake.factory, out=satir.append)
    return kod, satir


def test_hakem_nihai_plan_dokuz_birimi_bos_klasorden_tamamlar(tmp_path):
    f = SahteHakem()
    assert hakem_kos(tmp_path, "1", f)[0] == 0 and f.n == 18          # birim başına 1 çağrı + 1 şema düzeltmesi
    durum = [b["hakem_durumu"] for _, _, y, bs in HK.ayar_plani(tmp_path) for b in HK.durumlar(y, bs).values()]
    assert durum == ["dogrulama_hatasi"] * 9
    g = SahteHakem()
    assert hakem_kos(tmp_path, "2", g)[0] == 0 and g.n == 0           # biten birim yeniden istenmez


@pytest.mark.parametrize("kip", ["503", "zaman"])
def test_hakem_hatada_durur_ayni_gunlukle_istek_gondermez_yeni_onayla_surer(tmp_path, kip):
    f = SahteHakem(kes=5, kip=kip)
    assert hakem_kos(tmp_path, "1", f)[0] == 1 and f.n == 5
    g = SahteHakem()
    assert hakem_kos(tmp_path, "1", g)[0] == 1 and g.n == 0
    assert hakem_kos(tmp_path, "2", g)[0] == 0 and g.n == 14          # biten 2 birim korunur, 7 birim x 2


def test_hakem_istek_sirasinda_olurse_sonucu_belirsiz_istek_tekrarlanmaz(tmp_path, monkeypatch):
    monkeypatch.setattr(HK.Bekci, "kapat", lambda self: None)         # süreç öldü: kapanış kodu çalışmaz
    with pytest.raises(KeyboardInterrupt):
        hakem_kos(tmp_path, "1", SahteHakem(kes=3, kip="oldur"))
    g = SahteHakem()
    kod, satir = hakem_kos(tmp_path, "1", g)
    assert kod == 1 and g.n == 0 and "belirsiz" in satir[-1]


def test_hakem_siniri_duzeltme_isteklerini_de_sayar(tmp_path):
    f = SahteHakem()
    assert hakem_kos(tmp_path, "1", f, sinir=5)[0] == 1 and f.n == 5


def test_d_hakemi_etiketler_kesinlesmeden_calismaz(tmp_path, sonuclar):
    y = E.olustur(1, sonuclar, tmp_path)[0][2]
    with pytest.raises(SystemExit, match="kesinleşmedi"):
        HK.dogrulama_plani("gemini", tmp_path / "s.json", [1], tmp_path, tmp_path)
    d = json.loads(y.read_text(encoding="utf-8"))
    d.update(etiketleyen="Öğrenci", tarih="2026-12-23", kesin=True)
    for e in d["etiketler"]:
        e.update(etiket="dogru", gerekce="x", etiketleme_yontemi="bagimsiz_insan")
    y.write_text(json.dumps(d), encoding="utf-8")
    assert HK.dogrulama_plani("gemini", tmp_path / "s.json", [1], tmp_path, tmp_path)[0][3] == \
        ["SC04", "SC05", "SC06", "SC08", "SC09"]
