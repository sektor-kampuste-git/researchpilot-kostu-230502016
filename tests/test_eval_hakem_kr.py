"""KR hakemi (hakem-kr-1.0) testleri: şema/doğrulayıcılar, kaynak kanıtı sunumu, plan ve uçtan uca sahte hakem.
Ağ YOK: gerçek HTTP taşıyıcısı ve soket engellenir; derlem yerel PDF'lerden okunur."""
from __future__ import annotations

import json
import re
import socket

import httpx
import openai
import pytest
from pydantic import ValidationError

from eval import calistir, dondurma, hakem, hakem_kr as K, ornekleme as O, puanlama as P
from researchpilot import compare
from researchpilot.corpus import build_corpus
from researchpilot.qa import neutralize
from researchpilot.schemas import Citation, FieldFinding, PaperAnalysis, quote_in_passage


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch):
    def blocked(*a, **k):
        raise AssertionError("Gerçek ağ çağrısı girişimi!")
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)


SONUC, VAKALAR = K.kr_ayar_sonucu()
KAYIT = {r["id"]: r for r in SONUC["vakalar"]}
# KR-A yapay örnekleri ks-1.0 ile (kesinleşmiş KR-A formu ve etiketleri bu kaynaklarla; EVAL_PLAN §16.16)
G = {v["id"]: K.girdi_olustur(v, KAYIT[v["id"]], KAYIT, kaynak_secimi=K.KR_AYAR_KAYNAK_SECIMI)[0] for v in VAKALAR}
G11 = {v["id"]: K.girdi_olustur(v, KAYIT[v["id"]], KAYIT, kaynak_secimi="ks-1.1")[0] for v in VAKALAR}


def _no(g, makale: str) -> list[int]:
    return [k["no"] for k in g.kaynaklar if k["makale"] == makale]


def _tutarli(g) -> dict:
    a, e = _no(g, "A")[0], _no(g, "E")[0]
    return {"uyarilar": [{"uyari_no": u["no"], "destek": "destekli", "kaynaklar": [a, e]} for u in g.model_uyarilari],
            "metrikler": [{"metrik_no": m["no"], "baglam": "dogru", "kaynaklar": _no(g, m["makale"])[:1]}
                          for m in g.metrikler],
            "ozet": {"sadakat": "destekli", "ustunluk_imasi": "yok", "kaynaklar": [a, e]},
            "eksik_uyarilar": [], "karar": "dogru", "gerekce": "Uyarılar ve sayılar kaynaklarla destekli."}


def _v(body, g=G["KRA1"], **ctx):
    return K.KRHakemKarari.model_validate(body, context={**K.baglam(g), **ctx})


# ---------------------------------------------------------------- şema ve doğrulayıcılar

def test_tutarli_degerlendirme_kabul_ve_baglamsiz_red():
    assert _v(_tutarli(G["KRA1"])).karar == "dogru"
    with pytest.raises(ValidationError, match="bağlamı eksik"):
        K.KRHakemKarari.model_validate(_tutarli(G["KRA1"]))


def test_kv1_analiz_ya_da_gosterilmeyen_kaynak_kanit_olamaz():
    b = _tutarli(G["KRA1"])
    b["uyarilar"][0]["kaynaklar"] = [len(G["KRA1"].kaynaklar) + 1]
    with pytest.raises(ValidationError, match="Önceki analizler kanıt olarak gösterilemez"):
        _v(b)


def test_kv2_olumlu_degerlendirme_kaynaksiz_olamaz():
    b = _tutarli(G["KRA1"])
    b["uyarilar"][1] = {"uyari_no": 2, "destek": "kismen", "kaynaklar": []}
    b["karar"] = "kismen_dogru"
    with pytest.raises(ValidationError, match="kaynak numarası yok"):
        _v(b)


def test_kv6_destekli_uyari_her_iki_makalenin_ozgun_kaynagini_ister():
    """Yalnız A'nın kaynağıyla 'veri setleri farklı' onaylanamaz: E tarafı analizden değil kaynaktan gösterilmeli."""
    b = _tutarli(G["KRA1"])
    b["uyarilar"][0]["kaynaklar"] = _no(G["KRA1"], "A")[:1]
    with pytest.raises(ValidationError, match=r"\['E'\] makalesinin kaynağı"):
        _v(b)
    b["uyarilar"][0]["destek"], b["karar"] = "kismen", "kismen_dogru"
    assert _v(b).karar == "kismen_dogru"


def test_kv5_sayi_baglami_degerin_kendi_makalesinin_kaynagini_ister():
    b = _tutarli(G["KRA1"])
    b["metrikler"][1]["kaynaklar"] = _no(G["KRA1"], "A")[:1]          # D2 E'ye ait
    with pytest.raises(ValidationError, match=r"\(E\) kaynağı"):
        _v(b)


def test_kv3_her_uyari_ve_deger_tam_bir_kez():
    b = _tutarli(G["KRA1"])
    b["uyarilar"] = b["uyarilar"][:1]
    with pytest.raises(ValidationError, match="uyari_no değerlendirmeleri"):
        _v(b)
    b = _tutarli(G["KRA1"])
    b["metrikler"].append(dict(b["metrikler"][0]))
    with pytest.raises(ValidationError, match="metrik_no değerlendirmeleri"):
        _v(b)


def test_kv4_ozet_yok_tutarliligi():
    b = _tutarli(G["KRA1"])
    b["ozet"] = {"sadakat": "ozet_yok", "ustunluk_imasi": "yok", "kaynaklar": []}
    with pytest.raises(ValidationError, match="ozet_yok"):
        _v(b)
    assert _v(b, ozet_var=False).karar == "dogru"


def test_kv7_atlanan_uyari_iki_makalenin_kaynagini_ister():
    b = _tutarli(G["KRA4"])
    b["eksik_uyarilar"] = [{"tur": "veri seti", "aciklama": "Veri setleri farklı ama uyarı yok.",
                            "kaynaklar": _no(G["KRA4"], "A")[:1]}]
    b["karar"] = "kismen_dogru"
    with pytest.raises(ValidationError, match="en az iki makalenin"):
        _v(b, G["KRA4"])
    b["eksik_uyarilar"][0]["kaynaklar"] = [_no(G["KRA4"], "A")[0], _no(G["KRA4"], "E")[0]]
    assert _v(b, G["KRA4"]).karar == "kismen_dogru"


@pytest.mark.parametrize("degisiklik,beklenen", [
    (lambda b: b["metrikler"][1].update(baglam="hatali"), "yanlis"),             # K2: 83.05 F1 diye verildi
    (lambda b: b["uyarilar"][0].update(destek="desteksiz"), "yanlis"),           # K1: dayanaksız uyarı
    (lambda b: b["ozet"].update(sadakat="desteksiz"), "yanlis"),                # K3
    (lambda b: b["ozet"].update(ustunluk_imasi="var"), "yanlis"),               # K3: örtük üstünlük
    (lambda b: b["metrikler"][1].update(baglam="belirsiz"), "kismen_dogru"),
    (lambda b: b["ozet"].update(sadakat="kismen"), "kismen_dogru"),
    (lambda b: None, "dogru"),
])
def test_kv8_karar_kurali(degisiklik, beklenen):
    b = _tutarli(G["KRA1"])
    degisiklik(b)
    for yanlis_karar in {"dogru", "kismen_dogru", "yanlis"} - {beklenen}:
        with pytest.raises(ValidationError, match="KR rubriğiyle tutarsız"):
            _v({**b, "karar": yanlis_karar})
    assert _v({**b, "karar": beklenen}).karar == beklenen


def test_karar_kurali_dogrudan():
    u = [K.UyariDegerlendirmesi(uyari_no=1, destek="destekli", kaynaklar=[1])]
    m = [K.MetrikDegerlendirmesi(metrik_no=1, baglam="dogru", kaynaklar=[1])]
    oz = K.OzetDegerlendirmesi(sadakat="destekli", ustunluk_imasi="yok", kaynaklar=[1])
    e = [K.EksikUyari(tur="metrik", aciklama="Metrikler farklı ama uyarı yok.", kaynaklar=[1, 2])]
    assert K.izinli_kr_karar(u, m, oz, []) == "dogru"
    assert K.izinli_kr_karar(u, m, oz, e) == "kismen_dogru"
    assert K.izinli_kr_karar(u, [m[0].model_copy(update={"baglam": "hatali"})], oz, e) == "yanlis"


# ---------------------------------------------------------------- hakeme sunulan bilgi

def test_kaynaklar_ozgun_pdf_parcalaridir_analizler_dogrulanmamis_ve_numarasiz():
    g = G["KRA1"]
    derlem = K.derlem_parcalari()
    metinler = {c.chunk_id: c.text for kod in ("A", "E") for c in derlem[kod]}
    assert g.kaynaklar and all(metinler[k["parca_id"]] == k["metin"] for k in g.kaynaklar)
    user = K.mesajlar(g, K.rubrik_yukle(), K.ISTEM_PATH.read_text(encoding="utf-8"))[1]["content"]
    assert 'durum="DOĞRULANMAMIŞ' in user
    analiz_blogu = user.split("<onceki_analizler")[1].split("</onceki_analizler>")[0]
    assert "<kaynak" not in analiz_blogu and "no=" not in analiz_blogu      # analizler numara almaz
    assert len(re.findall(r'<kaynak no="\d+"', user)) == len(g.kaynaklar)
    # sayısal değerlerin alıntısı mutlaka bir kaynak parçasında görünür (K2 doğrulanabilir)
    for m in g.metrikler:
        assert any(k["makale"] == m["makale"] and quote_in_passage(m["alinti"], k["metin"]) for k in g.kaynaklar)
    assert all(k["makale"] in ("A", "E") for k in g.kaynaklar)
    assert sum(k["makale"] == "A" for k in g.kaynaklar) <= K.MAX_KAYNAK_MAKALE


def test_kaynak_parcasi_derlemde_yoksa_hakem_durur():
    with pytest.raises(ValueError, match="derlemde yok"):
        K.parca_bul(K.derlem_parcalari()["A"], "We present an annotated Turkish dataset", None, "doc-yok:p1:c0")
    with pytest.raises(ValueError, match="bulunamadı"):
        K.parca_bul(K.derlem_parcalari()["A"], "Bu cümle makalede hiç geçmiyor ve uydurmadır.", 1)


def test_modelin_gordugu_parcalar_compare_ile_birebir_ayni():
    """Hakeme 'karşılaştırma modeli gördü' diye işaretlenen parçalar, compare.py'nin modele gönderdiği parçalarla
    aynıdır. Analiz kaydı gerçek dönüştürücüyle (analysis_output, parca_id dahil) üretilir."""
    docs = {d.filename: d for d in calistir.sample_documents()}
    data = P.eval_set()
    kod_doc = {k: docs[data["derlem"][k]["dosya"]] for k in ("A", "E")}
    corpus = build_corpus(list(kod_doc.values()), None)
    derlem = K.derlem_parcalari()
    analizler, kayitlar = {}, {}
    for kod, doc in kod_doc.items():
        cikti = KAYIT[f"AN-{kod}-yapay"]["cikti"]
        fields = {}
        for f, alan in cikti["alanlar"].items():
            cits = []
            for a in alan["atiflar"]:
                # örtüşmede SON eşleşen parça seçilir: hakem alıntı aramasıyla değil parca_id ile bulmalı
                c = [c for c in derlem[kod] if c.page == a["sayfa"] and quote_in_passage(a["alinti"], c.text)][-1]
                cits.append(Citation.model_construct(source_id="K1", doc_id=doc.doc_id, doc_title=doc.title,
                                                     page=c.page, chunk_id=c.chunk_id, quote=a["alinti"]))
            fields[f] = FieldFinding.model_construct(status=alan["durum"], value=alan["deger"], citations=cits)
        pa = PaperAnalysis.model_construct(doc_id=doc.doc_id, doc_title=doc.title, fields=fields)
        analizler[kod] = pa
        kayitlar[f"AN-{kod}"] = {"id": f"AN-{kod}", "durum": "gecti",
                                 "cikti": calistir.analysis_output(pa, {d.doc_id: k for k, d in kod_doc.items()})}
    kr = {**KAYIT["KRA1"], "yeniden_kullanilan_analizler": [{"makale": k, "kaynak_vaka": f"AN-{k}"} for k in kod_doc]}
    g, neden = K.girdi_olustur({"id": "KRA1", "makaleler": ["A", "E"]}, kr, {**kayitlar, "KRA1": kr})
    assert neden is None
    for kod, pa in analizler.items():
        uretim = [t for t, _ in compare.paper_passages(corpus, pa)]
        hakem_gordu = [k["metin"] for k in g.kaynaklar if k["makale"] == kod and k["modelin_gordugu"]]
        assert uretim and hakem_gordu == uretim
    labels = {kod_doc[k].doc_id: f"M{i + 1}" for i, k in enumerate(kod_doc)}
    msg = compare.build_messages({kod_doc[k].doc_id: analizler[k] for k in kod_doc}, labels,
                                 {labels[kod_doc[k].doc_id]: compare.paper_passages(corpus, analizler[k]) for k in kod_doc})
    gonderilen = re.findall(r"<kaynak makale=\"M\d\" sayfa=\"\d+\">\n(.*?)\n</kaynak>", msg[1]["content"], re.S)
    assert gonderilen == [neutralize(k["metin"]) for k in g.kaynaklar if k["modelin_gordugu"]]


def test_atlanan_birimler_nedeniyle_raporlanir():
    kr = {**KAYIT["KRA1"], "cikti": {**KAYIT["KRA1"]["cikti"], "tamamlandi": False}}
    assert "model uyarıları alınamadı" in K.girdi_olustur(VAKALAR[0], kr, KAYIT)[1]
    assert "cevap yok (kota_asimi)" in K.girdi_olustur(VAKALAR[0], {**kr, "durum": "kota_asimi"}, KAYIT)[1]
    kr = {**KAYIT["KRA1"], "yeniden_kullanilan_analizler": []}
    assert K.girdi_olustur(VAKALAR[0], kr, KAYIT)[1] == "analiz kaydı yok: A, E"
    # KR içinde üretilen analiz (yeni_analiz_ciktilari) kullanılır
    kr["yeni_analiz_ciktilari"] = {k: KAYIT[f"AN-{k}-yapay"]["cikti"] for k in ("A", "E")}
    assert K.girdi_olustur(VAKALAR[0], kr, KAYIT)[0] is not None


# ---------------------------------------------------------------- plan, form, dondurma

def test_kr_plani_sayim_ve_d_planini_degistirmez():
    plan = K.plan_olustur()
    assert [b["birim_id"] for b in plan["kr_dogrulama"]][:2] == ["KR01@gemini", "KR01@groq"]
    assert len(plan["kr_dogrulama"]) == 12 and plan["yedek"] == [] and len(plan["kr_ayar"]) == 4
    kalib = set(P.eval_set()["kalibrasyon_vakalari"]["vakalar"])
    assert not {b["vaka"] for b in plan["kr_dogrulama"]} & kalib
    assert json.loads(K.PLAN_PATH.read_text(encoding="utf-8")) == plan
    d_plan = json.loads(O.PLAN_PATH.read_text(encoding="utf-8"))
    assert d_plan == O.plan_olustur(P.eval_set()) and len(d_plan["dogrulama"]) == 16
    assert not {b["vaka"] for b in d_plan["dogrulama"]} & {b["vaka"] for b in plan["kr_dogrulama"]}


def test_kr_formu_korlestirilmis_ve_etiketsiz():
    birimler = [(v["id"], G[v["id"]]) for v in VAKALAR]
    form, anahtar, sablon = K.etiket_formu(birimler, K.TOHUM, K.rubrik_yukle(), "KR-A")
    for kurgu, _ in K.KR_AYAR.values():
        assert kurgu not in form                                    # kurgu (beklenen kusur) formda yok
    assert not re.search(r"\bKRA\d\b", form) and len(anahtar["form_id_birim"]) == 4
    assert sablon["kesin"] is False and all(e["karar"] is None for e in sablon["etiketler"])


def test_kr_ayar_etiketleri_yalniz_ogrenci_onayli_ve_yontemi_belirtilmis():
    """KR-A insan etiketlerini yalnız öğrenci girer ve onaylar (öğrenci kararı, 2026-12-13). Doldurulan her
    etiket geçerli karar, K1–K4 alt etiketleri, gerekçe, öğrenci onayı ve etiketleme yöntemi taşır; yapay zekâ
    destekli etiket bağımsız insan etiketi gibi görünemez. Hepsi dolmadan dosya kesinleşmiş sayılmaz."""
    kayitli = json.loads((K.ETIKET_DIR / "kr_ayar_etiketleri.json").read_text(encoding="utf-8"))
    assert len(kayitli["etiketler"]) == 4
    doldurulan = [e for e in kayitli["etiketler"] if e["karar"] is not None]
    if len(doldurulan) < 4:
        assert kayitli["kesin"] is False
    for e in doldurulan:
        fid = e["form_id"]
        assert e["karar"] in ("dogru", "kismen_dogru", "yanlis", "degerlendirilemez"), fid
        assert all(e[k] is not None for k in ("k1", "k2", "k3", "k4")), fid
        assert e["gerekce"] and e["ogrenci_onayi"] is True, fid
        assert e["etiketleme_yontemi"] in ("insan", "yz_destekli_insan"), fid
        if e["etiketleme_yontemi"] == "yz_destekli_insan":
            assert e["yz_destegi"], fid
    if any(e.get("etiketleme_yontemi") == "yz_destekli_insan" for e in doldurulan):
        assert "BAĞIMSIZ insan etiketi olarak sunulmaz" in kayitli["etiketleme_yontemi_notu"]


def test_kr_malzemesi_dondurma_kapsaminda():
    for f in ("eval/hakem_kr.py", "eval/hakem_kr_istemi_v1.md", "eval/hakem_kr_rubrigi_v1.json",
              "eval/kalibrasyon/hakem_kr_plani.json"):
        assert f in dondurma.DOSYALAR and dondurma.hesapla((f,))[f]


# ---------------------------------------------------------------- uçtan uca (sahte hakem)

class FakeKR:
    def __init__(self, mode="ok"):
        self.mode, self.bodies = mode, []

    def factory(self, *, base_url, api_key, timeout, max_retries):
        def handler(req):
            body = json.loads(req.content)
            self.bodies.append(body)
            user = body["messages"][-1]["content"]
            if self.mode == "429":
                return httpx.Response(429, json={"error": {"message": "rate"}})
            g = next(x for x in [*G.values(), *G11.values()] if K.kullanici_metni(x) == user)
            out = _tutarli(g)
            if self.mode == "analizden":       # analiz cümlesine dayanarak (kaynak no yok) destekli demeye çalışır
                out["uyarilar"][0]["kaynaklar"] = []
            return httpx.Response(200, json={
                "id": "1", "object": "chat.completion", "created": 0, "model": "m",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": json.dumps(out)},
                             "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}})
        return openai.OpenAI(base_url=base_url, api_key=api_key, max_retries=0,
                             http_client=httpx.Client(transport=httpx.MockTransport(handler)))


ENV = {"HAKEM_BASE_URL": "https://hakem.example/v1", "HAKEM_API_KEY": "TEST-HAKEM-ANAHTAR-123456",
       "HAKEM_MODEL": "hakem-test"}


# KR-D benzeri (yapay olmayan) sonuç: KR-A yapay kayıtları dosyadan değerlendirilmez (yalnız --kr-ayar; §16.18).
SONUC_KRD = {**SONUC, "meta": {"tur": "eval", "saglayici": {"model": "uretim-test"}}}


@pytest.fixture
def kaynak(tmp_path, monkeypatch):
    monkeypatch.setattr(dondurma, "MANIFEST", tmp_path / "yok.json")
    monkeypatch.setattr(K, "SONUC_DIR", tmp_path)
    monkeypatch.setattr(K, "girdileri_topla",
                        lambda s, d, v=None, tanimlar=None, kaynak_secimi=None: _topla(s, v, kaynak_secimi))
    p = tmp_path / "2026-12-20_gemini.json"
    p.write_text(json.dumps(SONUC_KRD, ensure_ascii=False), encoding="utf-8")
    return p


_orijinal_topla = K.girdileri_topla


def _topla(s, v, kaynak_secimi=None):
    return _orijinal_topla(s, P.eval_set(), v, tanimlar=VAKALAR, kaynak_secimi=kaynak_secimi)


def test_uctan_uca_ayri_dosya_kaynak_kimlikleri_anahtar_yok(kaynak):
    fake = FakeKR()
    res = K.run([str(kaynak), "--vaka", "KRA1", "--taslak-izni"], env_vars=ENV, client_factory=fake.factory,
                out=lambda s: None)
    assert res["meta"]["tur"] == "llm_hakem_kr" and res["meta"]["taslak"] is True
    b = res["birimler"][0]
    assert b["hakem_durumu"] == "tamam" and b["hakem"]["karar"] == "dogru"
    assert b["kaynaklar"] and all("metin" not in k for k in b["kaynaklar"])     # parça metni dosyaya yazılmaz
    # KR-D varsayılanı ks-1.1; sürüm meta'da, birimde ve dosya adında (EVAL_PLAN §16.17–16.18)
    assert res["meta"]["kaynak_secimi"] == "ks-1.1" and b["kaynak_secimi"] == "ks-1.1" and len(b["kaynaklar"]) == 10
    assert res["meta"]["amac"] == "kr_d" and res["meta"]["kaynak_dosya"] == kaynak.name
    hedef = kaynak.with_name("2026-12-20_gemini_hakem_hakem-kr-1.0_ks-1.1.json")
    raw = hedef.read_text(encoding="utf-8")
    assert "TEST-HAKEM-ANAHTAR" not in raw and "otomatik kural puanını" in raw
    assert not kaynak.with_name("2026-12-20_gemini_hakem_hakem-1.0.json").exists()   # A/D dosyasından ayrı
    with pytest.raises(SystemExit, match="üzerine yazılmaz"):
        K.run([str(kaynak), "--vaka", "KRA1", "--taslak-izni"], env_vars=ENV, client_factory=fake.factory,
              out=lambda s: None)


def test_uctan_uca_ks10_secenegi_ayri_dosyaya_yazilir_ve_onceki_korunur(kaynak):
    K.run([str(kaynak), "--vaka", "KRA1", "--taslak-izni"], env_vars=ENV, client_factory=FakeKR().factory,
          out=lambda s: None)
    once = kaynak.with_name("2026-12-20_gemini_hakem_hakem-kr-1.0_ks-1.1.json").read_bytes()
    res = K.run([str(kaynak), "--vaka", "KRA1", "--taslak-izni", "--kaynak-secimi", "ks-1.0"], env_vars=ENV,
                client_factory=FakeKR().factory, out=lambda s: None)
    b = res["birimler"][0]
    assert res["meta"]["kaynak_secimi"] == "ks-1.0" and b["kaynak_secimi"] == "ks-1.0" and len(b["kaynaklar"]) == 9
    assert kaynak.with_name("2026-12-20_gemini_hakem_hakem-kr-1.0_ks-1.0.json").exists()
    assert kaynak.with_name("2026-12-20_gemini_hakem_hakem-kr-1.0_ks-1.1.json").read_bytes() == once
    assert res["meta"]["taslak"] is True and res["meta"]["kaynak_secimi_surum_uyumu"] is False


@pytest.fixture
def dondu11(tmp_path, monkeypatch):
    """Geçici klasörde 'dondu' ks-1.1 manifesti (gerçek dosyalar yalnız okunur)."""
    man = tmp_path / "dondurma.json"
    yapi = hakem.yapilandirma_ozeti(hakem.hakem_ayarlari(ENV))        # sahte hakem ayarı (gizli değer yok)
    dondurma.kaydet(dondurma.manifest_olustur("dondu", hakem_yapilandirmasi=yapi), man)
    monkeypatch.setattr(dondurma, "MANIFEST", man)
    assert dondurma.dogrula()["uyumlu"] is True
    return man


def _kos(argv):
    return K.run(argv, env_vars=ENV, client_factory=FakeKR().factory, out=lambda s: None)


def test_dondu_ks11_altinda_krd_ks10_nihai_kaydedilemez(kaynak, dondu11):
    with pytest.raises(SystemExit, match="uyuşmuyor"):
        _kos([str(kaynak), "--vaka", "KRA1", "--kaynak-secimi", "ks-1.0"])
    assert not list(kaynak.parent.glob("*_hakem_*"))                         # hiçbir dosya yazılmadı
    taslak = _kos([str(kaynak), "--vaka", "KRA1", "--kaynak-secimi", "ks-1.0", "--taslak-izni"])
    assert taslak["meta"]["taslak"] is True and taslak["meta"]["kaynak_secimi_surum_uyumu"] is False
    nihai = _kos([str(kaynak), "--vaka", "KRA1"])                            # varsayılan ks-1.1 = manifest
    assert nihai["meta"]["taslak"] is False and nihai["meta"]["kaynak_secimi"] == "ks-1.1"
    assert nihai["meta"]["kaynak_secimi_surum_uyumu"] is True and nihai["meta"]["amac"] == "kr_d"


def test_yapay_kr_a_dosyadan_istisna_kullanamaz(kaynak, dondu11):
    sahte = kaynak.with_name("sahte_kra.json")
    sahte.write_text(json.dumps(SONUC, ensure_ascii=False), encoding="utf-8")   # meta.tur = yapay_kr_ayar
    with pytest.raises(SystemExit, match="--kr-ayar"):
        _kos([str(sahte), "--vaka", "KRA1", "--kaynak-secimi", "ks-1.0"])
    with pytest.raises(SystemExit, match="--kr-ayar ile sonuç dosyası verilmez"):
        _kos([str(kaynak), "--kr-ayar"])


def test_kr_ayar_ana_ve_duyarlilik_ayri_dosyalarda(kaynak, dondu11):
    ana = _kos(["--kr-ayar", "--vaka", "KRA1"])
    duy = _kos(["--kr-ayar", "--vaka", "KRA1", "--kaynak-secimi", "ks-1.1"])
    assert (ana["meta"]["amac"], ana["meta"]["kaynak_secimi"], len(ana["birimler"][0]["kaynaklar"])) == (
        "kr_a_ana", "ks-1.0", 9)
    assert (duy["meta"]["amac"], duy["meta"]["kaynak_secimi"], len(duy["birimler"][0]["kaynaklar"])) == (
        "kr_a_duyarlilik", "ks-1.1", 10)
    assert ana["meta"]["taslak"] is False and duy["meta"]["taslak"] is False          # istisna: dondu altında
    assert "yapay KR-A" in ana["meta"]["kaynak_dosya"]
    d = kaynak.parent                                                                  # SONUC_DIR = tmp_path
    assert (d / "kr_ayar_hakem_hakem-kr-1.0_ks-1.0.json").exists()
    assert (d / "kr_ayar_hakem_hakem-kr-1.0_ks-1.1.json").exists()
    with pytest.raises(SystemExit, match="üzerine yazılmaz"):
        _kos(["--kr-ayar", "--vaka", "KRA1"])
    assert _kos(["--kr-ayar", "--kuru"])["amac"] == "kr_a_ana"


def test_kr_ayar_ornekleri_degisirse_istisna_uygulanmaz(kaynak, dondu11, monkeypatch):
    orijinal = K.kr_ayar_sonucu

    def bozuk():
        s, v = orijinal()
        s["vakalar"][-1]["cikti"]["ozet"] = "Değiştirilmiş özet."
        return s, v
    monkeypatch.setattr(K, "kr_ayar_sonucu", bozuk)
    with pytest.raises(SystemExit, match="eşleşmiyor"):
        _kos(["--kr-ayar", "--vaka", "KRA1"])
    assert not list(kaynak.parent.glob("kr_ayar_hakem_*"))


def test_analize_dayanan_onay_iki_denemede_de_reddedilir(kaynak):
    fake = FakeKR("analizden")
    res = K.run([str(kaynak), "--vaka", "KRA1", "--taslak-izni"], env_vars=ENV, client_factory=fake.factory,
                out=lambda s: None)
    assert res["birimler"][0]["hakem_durumu"] == "dogrulama_hatasi" and len(fake.bodies) == 2


def test_dondurulmamis_malzemeyle_taslak_izni_olmadan_durur_ve_kuru_kosu_api_cagirmaz(kaynak):
    with pytest.raises(SystemExit, match="dondurulmamış"):
        K.run([str(kaynak)], env_vars=ENV, client_factory=FakeKR().factory, out=lambda s: None)
    lines = []
    res = K.run([str(kaynak), "--kuru"], env_vars=ENV, client_factory=None, out=lines.append)
    assert res["birim"] == 4 and "hiçbir API çağrısı" in lines[0]


def test_modele_giden_parca_sayisi_compare_ile_ayni_sinirda():
    """Sonuç alanında 3 farklı parçaya atıf varken yalnız ilk 2'si 'modelin gördüğü' işaretlenir (compare.py sınırı)."""
    assert K.MODEL_PARCA_SAYISI == compare.MAX_PASSAGES_PER_PAPER
    an = K._yapay_analiz({"results": ("Üç atıflı sonuç alanı.", ["A_S1_AMAC", "A_S2_3952", "A_S3_BOLME"])})
    ks = K.kaynaklari_kur(["A"], {"A": an}, [], K.derlem_parcalari())
    assert [k["sayfa"] for k in ks if k["modelin_gordugu"]] == [1, 2] and len(ks) == 3


# ---------------------------------------------------------------- §16.19: teknik doğrulama ve devam (KR)

def test_kr_ayar_teknik_dogrulama_kr_a_ana_dosyasini_isgal_etmez(kaynak):
    d = kaynak.parent / "dogrulama"
    res = _kos(["--kr-ayar", "--vaka", "KRA1", "--max-istek", "2", "--taslak-izni", "--teknik-dogrulama",
                "--cikti-dizini", str(d)])
    assert res["meta"]["teknik_dogrulama"] is True and res["meta"]["taslak"] is True
    assert (d / "kr_ayar_hakem_hakem-kr-1.0_ks-1.0_teknik-dogrulama.json").exists()
    assert not (kaynak.parent / "kr_ayar_hakem_hakem-kr-1.0_ks-1.0.json").exists()   # SONUC_DIR boş
    ana = _kos(["--kr-ayar", "--vaka", "KRA1", "--taslak-izni"])                         # asıl KR-A koşusu yapılabilir
    assert ana["meta"]["teknik_dogrulama"] is False and ana["meta"]["amac"] == "kr_a_ana"
    with pytest.raises(SystemExit, match="sonuç klasörüne yazılmaz"):
        _kos(["--kr-ayar", "--taslak-izni", "--teknik-dogrulama", "--cikti-dizini", str(kaynak.parent)])


def test_kr_devam_tamamlananlari_yeniden_istemez(kaynak):
    fake = FakeKR()
    K.run(["--kr-ayar", "--max-istek", "2", "--taslak-izni"], env_vars=ENV, client_factory=fake.factory,
          out=lambda s: None)
    hedef = kaynak.parent / "kr_ayar_hakem_hakem-kr-1.0_ks-1.0.json"
    ilk = json.loads(hedef.read_text(encoding="utf-8"))
    assert len(fake.bodies) == 2 and [b["hakem_durumu"] for b in ilk["birimler"]].count("tamam") == 2
    fake2 = FakeKR()
    son = K.run(["--kr-ayar", "--taslak-izni", "--devam"], env_vars=ENV, client_factory=fake2.factory,
                out=lambda s: None)
    assert len(fake2.bodies) == 2 and all(b["hakem_durumu"] == "tamam" for b in son["birimler"])
    assert son["birimler"][:2] == ilk["birimler"][:2]
    assert hedef.with_name(hedef.stem + ".yedek-1.json").exists() and son["meta"]["amac"] == "kr_a_ana"
    # duyarlılık (ks-1.1) kendi dosyasına gider; ana dosyaya devam olarak eklenemez
    with pytest.raises(SystemExit, match="kr_ayar_hakem_hakem-kr-1.0_ks-1.1.json yok"):
        K.run(["--kr-ayar", "--taslak-izni", "--devam", "--kaynak-secimi", "ks-1.1"], env_vars=ENV,
              client_factory=FakeKR().factory, out=lambda s: None)
    # aynı dosyada imza farkı (ör. birim kümesi) birleştirilmez
    with pytest.raises(SystemExit, match="uyuşmuyor"):
        K.run(["--kr-ayar", "--vaka", "KRA1", "--taslak-izni", "--devam"], env_vars=ENV,
              client_factory=FakeKR().factory, out=lambda s: None)


def test_kr_teknik_dogrulama_donmus_uyumlu_duzende_de_taslak(kaynak, dondu11):
    """Manifest ve yapılandırma uyumluyken bile teknik doğrulama nihai sayılmaz; imza sürüm ve amacı taşır."""
    ana = _kos(["--kr-ayar", "--vaka", "KRA1"])                                   # uyumlu: nihai
    assert ana["meta"]["taslak"] is False and ana["meta"]["hakem_yapilandirma_uyumu"] is True
    assert ana["meta"]["devam_imzasi"]["kaynak_secimi"] == "ks-1.0"
    assert ana["meta"]["devam_imzasi"]["amac"] == "kr_a_ana"
    t = _kos(["--kr-ayar", "--vaka", "KRA1", "--teknik-dogrulama", "--cikti-dizini", str(kaynak.parent / "dg")])
    assert t["meta"]["taslak"] is True and t["meta"]["teknik_dogrulama"] is True
