"""KR hakemi kaynak seçimi ks-1.0 / ks-1.1 regresyon testleri (EVAL_PLAN §16.16). Ağsız.

Eval setindeki doğru cevap bilgisi (`iliskiler`, `kanitlar`) YALNIZ burada, testte kâhin olarak kullanılır;
çalışma zamanındaki kaynak seçimi onu kullanmaz (ayrı test denetliyor).
"""
from __future__ import annotations

import inspect
import json
import re
import socket
from dataclasses import dataclass

import httpx
import pytest

from eval import dondurma, hakem_kr as K, puanlama as P
from researchpilot.schemas import quote_in_passage


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch):
    def blocked(*a, **k):
        raise AssertionError("Gerçek ağ çağrısı girişimi!")
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)


SONUC, VAKALAR = K.kr_ayar_sonucu()
ETIKET_DIR = K.ETIKET_DIR

# KR-A formundaki [1]–[9]: E4a (ks-1.0) çıktısı, kesinleşmiş KR-A etiketleri bu parçalarla verildi (2026-12-13).
KS10_KRA = ["doc-b6788b54e92b:p4:c2", "doc-b6788b54e92b:p2:c2", "doc-b6788b54e92b:p3:c0", "doc-b6788b54e92b:p1:c1",
            "doc-c601e7ea1989:p5:c1", "doc-c601e7ea1989:p3:c2", "doc-c601e7ea1989:p2:c5", "doc-c601e7ea1989:p3:c0",
            "doc-c601e7ea1989:p1:c1"]


def _girdiler(ks):
    return K.girdileri_topla(SONUC, P.eval_set(), tanimlar=VAKALAR, kaynak_secimi=ks)[0]


@dataclass(frozen=True)
class Parca:
    chunk_id: str
    text: str
    page: int
    doc_id: str = "doc-x"


TABLO = "Sistem c1 c2 c3 c4 X 1.11 1.12 1.13 1.14 Y 2.11 2.12 2.13 2.14"     # ≥ 6 ondalıklı sayı, metrik adı yok


# ---------------------------------------------------------------- 1–2. ks-1.0 birebir, ks-1.1 yalnız sonda ekler

def test_ks10_kra_kaynaklari_birebir_ayni():
    for g in _girdiler("ks-1.0"):
        assert [k["parca_id"] for k in g.kaynaklar] == KS10_KRA, g.vaka_id
        assert [k["no"] for k in g.kaynaklar] == list(range(1, 10)) and g.kaynak_secimi == "ks-1.0"


def test_kra_formu_ks10_ile_diskteki_kesin_formla_birebir_ayni(tmp_path):
    """ayar_formu_yaz ks-1.0 kullanır: yeniden üretilen form ve anahtar, kesinleşmiş dosyalarla aynı (dosyalar
    değiştirilmez; üretim geçici klasöre)."""
    yollar = K.ayar_formu_yaz(tmp_path)
    for y in yollar[:2]:
        assert y.read_bytes().replace(b"\r\n", b"\n") == (ETIKET_DIR / y.name).read_bytes().replace(b"\r\n", b"\n")
    with pytest.raises(FileExistsError):                                   # asıl klasörde üzerine yazılmaz
        K.ayar_formu_yaz(ETIKET_DIR)


def test_kesin_etiketler_degismedi_ve_kesin():
    for ad in ("ayar_pilot_etiketleri.json", "kr_ayar_etiketleri.json"):
        d = json.loads((ETIKET_DIR / ad).read_text(encoding="utf-8"))
        assert d["kesin"] is True and d["tarih"] == "2026-12-13"


def test_ks11_onek_ks10_ile_ayni_ekler_sonda():
    eski, yeni = {g.vaka_id: g for g in _girdiler("ks-1.0")}, {g.vaka_id: g for g in _girdiler("ks-1.1")}
    for vid, g in yeni.items():
        n = len(eski[vid].kaynaklar)
        assert list(g.kaynaklar[:n]) == list(eski[vid].kaynaklar), vid
        ekler = g.kaynaklar[n:]
        assert ekler and [k["no"] for k in ekler] == list(range(n + 1, n + 1 + len(ekler)))
        assert all(not k["modelin_gordugu"] and k["dayanak"].startswith("sayısal değer D") for k in ekler)
        assert g.kaynak_secimi == "ks-1.1"


def test_varsayilan_surumler():
    assert K.varsayilan_kaynak_secimi(kr_ayar=True) == "ks-1.0"             # yalnız --kr-ayar yolu
    assert K.varsayilan_kaynak_secimi(kr_ayar=False) == "ks-1.1"            # KR-D (dosyadan okunan her sonuç)
    assert K.girdileri_topla(SONUC, P.eval_set(), tanimlar=VAKALAR)[0][0].kaynak_secimi == "ks-1.1"
    assert [K.kosu_amaci(True, "ks-1.0"), K.kosu_amaci(True, "ks-1.1"), K.kosu_amaci(False, "ks-1.0")] == [
        "kr_a_ana", "kr_a_duyarlilik", "kr_d"]
    assert K.KAYNAK_SECIMI_SURUMU == "ks-1.1" and K.KR_AYAR_KAYNAK_SECIMI == "ks-1.0"
    with pytest.raises(ValueError):
        K.kaynaklari_kur([], {}, [], {}, "ks-9")


# ---------------------------------------------------------------- 3–4. doğru tablo parçası (kâhin: eval seti)

def test_kra_d2_tablo_parcasi_secilir():
    g = next(g for g in _girdiler("ks-1.1") if g.vaka_id == "KRA1")
    son = g.kaynaklar[-1]
    assert son["parca_id"] == "doc-c601e7ea1989:p5:c2" and son["makale"] == "E" and son["dayanak"] == "sayısal değer D2: tablo"
    for parca in ("Ön İşlemeli", "Doğruluk", "ConvBERTurk mC4 (uncased)", "83.05"):
        assert parca in son["metin"]


def _iliski_degeri(r: dict) -> dict:
    b = r["baglam"]
    return {"makale": r["makale"], "deger": r["deger"], "metrik": (b.get("metrik") or [""])[0],
            "kosul": ", ".join([(b.get("model") or [""])[0]] + (b.get("kosul") or [])[:1])}


def test_kahin_tablo_hucresi_iliskileri():
    """Eval setindeki tablo hücresi ilişkileri: seçilen parça satırı içerir; sütun adı da seçilen parçada ya da
    başlık komşusunda bulunur. Tam sayılı hücreli tablo (D, TABLE I) bilinçli olarak kapsam dışı (sınırlılık)."""
    es, derlem = P.eval_set(), K.derlem_parcalari()
    secilen, kapsam_disi = 0, []
    for rid, r in es["iliskiler"].items():
        dg = r.get("dogrulama", {})
        if dg.get("tur") != "tablo_hucresi":
            continue
        m = _iliski_degeri(r)
        bulunan, neden = K.deger_parcalari(derlem[r["makale"]], m)
        if not bulunan:
            kapsam_disi.append(rid)
            continue
        secilen += 1
        c = bulunan[0]
        assert quote_in_passage(es["kanitlar"][dg["kanit"]]["alinti"], c.text), rid
        komsu = K.baslik_komsusu(derlem[r["makale"]], c, m["metrik"])
        metin = K._bosluksuz(c.text + " " + (komsu.text if komsu else ""))
        sutun = dg["sutun_basliklari"][dg["sutun"]]
        assert any(K._icinde(s, metin) for s in sutun.replace("(", " ").split() if len(s) > 2), (rid, sutun)
    assert secilen == 7 and sorted(kapsam_disi) == ["R_D_BERT_VAL", "R_D_SVM", "R_D_XGB_VAL"]


# ---------------------------------------------------------------- 5. sayı sınırları

@pytest.mark.parametrize("deger,metin,beklenen", [
    ("83.05", "oranı 83.05 ile", True), ("83.05", "oranı 83,05 ile", True), ("83.05", "x 183.05 y", False),
    ("83.05", "x 83.051 y", False), ("83.05", "x 83.05.1 y", False), ("83,05", "x 83.05 y", True),
    ("0.75", "Binary .75 .78", True), ("0.75", "x 10.75 y", False), ("67", "with 67% F1", True),
    ("67", "yüzde %67 ile", True), ("67", "x 67 (%) y", True), ("67", "Table 67 shows", False),
    ("67", "0.67 F1", False), ("67", "x 167% y", False), ("67", "0.669", False), ("83.05%", "83.05 (%)", True),
])
def test_deger_deseni_sayi_sinirlari(deger, metin, beklenen):
    assert bool(K.deger_deseni(deger).search(metin)) is beklenen


def test_sayi_olmayan_deger_secilmez():
    assert K.deger_deseni("yüksek") is None and K.deger_deseni("") is None and K.deger_deseni(".5") is None
    assert K.deger_parcalari([Parca("x:p1:c0", TABLO, 1)], {"deger": "yüksek"}) == ([], "değer sayı değil")


# ---------------------------------------------------------------- ilgisiz parça riski

def test_ayni_deger_farkli_tablolarda_ilgili_olani_secer_ya_da_hicbirini():
    t_model = Parca("x:p1:c0", "Tablo 1 Doğruluk ModelA 83.05 " + TABLO, 1)
    t_baska = Parca("x:p2:c0", "Tablo 2 Doğruluk ModelB 83.05 " + TABLO, 2)
    m = {"deger": "83.05", "metrik": "doğruluk", "kosul": "ModelA"}
    assert K.deger_parcalari([t_baska, t_model], m)[0] == [t_model]                  # model adı ayırıyor
    secim, neden = K.deger_parcalari([t_baska, t_model], {**m, "kosul": "ModelC"})   # ayıran bilgi yok
    assert secim == [] and neden.startswith("belirsiz")


def test_ayni_deger_farkli_metrik_sutunlarinda_metrik_adi_ayirir():
    acc = Parca("x:p1:c0", "Accuracy ModelA 83.05 " + TABLO, 1)
    f1 = Parca("x:p1:c1", "F1 ModelA 83.05 " + TABLO, 1)
    assert K.deger_parcalari([acc, f1], {"deger": "83.05", "metrik": "F1", "kosul": "ModelA"})[0] == [f1]
    assert K.deger_parcalari([acc, f1], {"deger": "83.05", "metrik": "doğruluk", "kosul": "ModelA"})[0] == [acc]


def test_ilgisiz_tek_tablo_ya_da_duz_metin_secilmez():
    ilgisiz = Parca("x:p1:c0", "Tablo 9 ModelZ 83.05 " + TABLO, 1)
    assert K.deger_parcalari([ilgisiz], {"deger": "83.05", "metrik": "F1", "kosul": "ModelA"})[0] == []
    duz = Parca("x:p1:c1", "ModelA F1 83.05 elde etti.", 1)                          # tablo değil
    assert K.deger_parcalari([duz], {"deger": "83.05", "metrik": "F1", "kosul": "ModelA"})[0] == []


# ---------------------------------------------------------------- 6. sınırlar ve başlık komşusu

def _derlem(*parcalar):
    return {"X": tuple(parcalar)}


def test_baslik_komsusu_onceki_parcada_ve_ayni_sayfada():
    baslik = Parca("x:p3:c0", "Tablo 4. Sonuçlar Doğruluk", 3)
    govde = Parca("x:p3:c1", "ModelA F1 83.05 " + TABLO, 3)
    assert K.baslik_komsusu([baslik, govde], govde, "kesinlik") == baslik
    assert K.baslik_komsusu([baslik, govde], govde, "F1") is None                   # metrik adı parçada var
    tablo_adli = Parca("x:p3:c1", "Table 4 ModelA 83.05 " + TABLO, 3)
    assert K.baslik_komsusu([baslik, tablo_adli], tablo_adli, "kesinlik") is None
    baska_sayfa = Parca("x:p2:c9", "Tablo 4.", 2)
    assert K.baslik_komsusu([baska_sayfa, govde], govde, "kesinlik") is None


def test_ek_sinirlari_tablo_once_komsu_sonra_makale_basina_iki():
    """İki D'nin tablo parçaları (başlıksız) payı doldurur; başlık komşuları ikinci geçişte yer bulamaz."""
    govde = "ModelA 83.05 ModelB 71.20 1.11 1.12 1.13 1.14 2.11 2.12"
    p = [Parca("x:p1:c0", "başlık 1", 1), Parca("x:p1:c1", govde, 1),
         Parca("x:p2:c0", "başlık 2", 2), Parca("x:p2:c1", govde.replace("83.05", "90.10").replace("71.20", "64.30"), 2)]
    m = [{"no": 1, "makale": "X", "deger": "83.05", "metrik": "kesinlik", "kosul": "ModelA"},
         {"no": 2, "makale": "X", "deger": "64.30", "metrik": "kesinlik", "kosul": "ModelB"},
         {"no": 3, "makale": "X", "deger": "71.20", "metrik": "kesinlik", "kosul": "ModelB"}]
    ek = K.tablo_ekleri(["X"], m, _derlem(*p), set(), 1)
    assert [e["parca_id"] for e in ek] == ["x:p1:c1", "x:p2:c1"]                    # D3 aynı parçayı tekrar eklemez
    assert [e["dayanak"] for e in ek] == ["sayısal değer D1: tablo", "sayısal değer D2: tablo"]
    tek = K.tablo_ekleri(["X"], m[:1], _derlem(*p), set(), 5)
    assert [(e["no"], e["parca_id"], e["dayanak"]) for e in tek] == [
        (5, "x:p1:c1", "sayısal değer D1: tablo"), (6, "x:p1:c0", "sayısal değer D1: tablo başlığı komşusu")]


def test_zaten_secili_parca_eklenmez_ama_komsusu_eklenebilir():
    p = [Parca("x:p1:c0", "Tablo 3 başlık", 1), Parca("x:p1:c1", "ModelA 83.05 1.11 1.12 1.13 1.14 2.11 2.12", 1)]
    m = [{"no": 1, "makale": "X", "deger": "83.05", "metrik": "kesinlik", "kosul": "ModelA"}]
    ek = K.tablo_ekleri(["X"], m, _derlem(*p), {("X", "x:p1:c1")}, 10)
    assert [e["parca_id"] for e in ek] == ["x:p1:c0"]
    assert K.tablo_ekleri(["X"], m, _derlem(*p), {("X", "x:p1:c1"), ("X", "x:p1:c0")}, 10) == []


def test_secili_parcalar_makale_ve_parca_kimligi_ciftiyle_izlenir():
    """Aynı parça kimliği iki makale kodunda olsa bile biri diğerinin ekini engellemez (ks-1.0'daki makale başına
    yineleme denetimiyle aynı anlam). Gerçek derlemde bu durum derlem_dogrula ile zaten hata verir."""
    p = (Parca("x:p1:c0", "Tablo 3 başlık", 1), Parca("x:p1:c1", "ModelA 83.05 1.11 1.12 1.13 1.14 2.11 2.12", 1))
    m = [{"no": 1, "makale": "X", "deger": "83.05", "metrik": "kesinlik", "kosul": "ModelA"},
         {"no": 2, "makale": "Y", "deger": "83.05", "metrik": "kesinlik", "kosul": "ModelA"}]
    ek = K.tablo_ekleri(["X", "Y"], m, {"X": p, "Y": p}, {("X", "x:p1:c1")}, 1)
    assert [(e["makale"], e["parca_id"]) for e in ek] == [("X", "x:p1:c0"), ("Y", "x:p1:c1"), ("Y", "x:p1:c0")]


def test_derlem_belge_kimlikleri_makaleler_arasi_benzersiz():
    derlem = K.derlem_parcalari()                    # derlem_dogrula içeride çağrılır
    ids = [c.chunk_id for v in derlem.values() for c in v]
    assert len(ids) == len(set(ids)) == 279
    assert len({c.doc_id for v in derlem.values() for c in v}) == len(derlem) == 6
    assert all(c.chunk_id.startswith(c.doc_id + ":") for v in derlem.values() for c in v)
    with pytest.raises(ValueError, match="aynı belge kimliğini"):
        K.derlem_dogrula({"X": (Parca("doc-1:p1:c0", "a", 1, "doc-1"),), "Y": (Parca("doc-1:p1:c0", "a", 1, "doc-1"),)})
    K.derlem_dogrula({"X": (Parca("doc-1:p1:c0", "a", 1, "doc-1"),), "Y": (Parca("doc-2:p1:c0", "a", 1, "doc-2"),)})


def test_ks10_tablo_eki_uretmez():
    for g in _girdiler("ks-1.0"):
        assert not any("tablo" in k["dayanak"] for k in g.kaynaklar)


# ---------------------------------------------------------------- doğru cevap bilgisi çalışma zamanında yok

def test_kaynak_seciminde_eval_seti_dogru_cevap_bilgisi_kullanilmaz():
    for f in (K.deger_deseni, K.tablo_mu, K.deger_parcalari, K.baslik_komsusu, K.tablo_ekleri, K.kaynaklari_kur,
              K.varsayilan_kaynak_secimi):
        kod = inspect.getsource(f)
        for yasak in ("eval_set", "iliskiler", "kanitlar", "evaller", "dogrulama", r"KR_AYAR\b", "kr_ayar_sonucu"):
            assert not re.search(yasak, kod), (f.__name__, yasak)


# ---------------------------------------------------------------- KR-D: insan formu ve hakem aynı ks-1.1 parçaları

def test_krd_insan_formu_ve_hakem_ayni_ks11_kaynaklarini_gorur():
    sonuc_d = {**SONUC, "meta": {"tur": "eval", "saglayici": "gemini"}}                 # yapay değil → ks-1.1
    girdiler, _ = K.girdileri_topla(sonuc_d, P.eval_set(), tanimlar=VAKALAR)
    assert {g.kaynak_secimi for g in girdiler} == {"ks-1.1"}
    form, _, _ = K.etiket_formu([(g.vaka_id, g) for g in girdiler], K.TOHUM, K.rubrik_yukle(), "KR-D")
    for g in girdiler:
        hakeme = K.mesajlar(g, K.rubrik_yukle(), K.ISTEM_PATH.read_text(encoding="utf-8"))[1]["content"]
        assert K.kullanici_metni(g) == hakeme
        assert hakeme.replace("‹", "<").replace("›", ">") in form
        assert 'no="10" makale="E"' in hakeme


# ---------------------------------------------------------------- 7. sürüm kaydı ve dondurma manifesti

def test_degerlendirme_kaydinda_kaynak_secimi():
    from researchpilot.llm import LLMError

    class Hatali:
        def structured(self, *a, **k):
            raise LLMError("x", kind="timeout")
    for ks in ("ks-1.0", "ks-1.1"):
        kayit = K.degerlendir(_girdiler(ks)[:1], Hatali(), K.rubrik_yukle(), "")[0]
        assert kayit["kaynak_secimi"] == ks


def test_manifest_kaynak_secimi_surumunu_kaydeder_ve_dogrular(tmp_path, monkeypatch):
    kok = tmp_path
    for d in dondurma.DOSYALAR:
        (kok / d).parent.mkdir(parents=True, exist_ok=True)
        (kok / d).write_bytes((dondurma.ROOT / d).read_bytes())
    man = tmp_path / "dondurma.json"
    yapi = {"base_url_host": "h", "model": "m", "reasoning_effort": "low", "max_tokens": 4000, "sicaklik": 0.0,
            "sema_duzeltme": 1}
    m = dondurma.manifest_olustur("taslak", root=kok, hakem_yapilandirmasi=yapi)
    assert m["kaynak_secimi_surumu"] == "ks-1.1"
    dondurma.kaydet(m, man)
    r = dondurma.dogrula(man, kok)
    assert r["uyumlu"] is True and r["kaynak_secimi_surumu"] == "ks-1.1"
    monkeypatch.setattr(K, "KAYNAK_SECIMI_SURUMU", "ks-1.0")
    r = dondurma.dogrula(man, kok)
    assert r["uyumlu"] is False and "kaynak_secimi_surumu" in r["farkli"]
    monkeypatch.undo()
    eksik = {k: v for k, v in m.items() if k != "kaynak_secimi_surumu"}        # alanı olmayan manifest uyumsuz
    man2 = tmp_path / "eski.json"
    man2.write_text(json.dumps(eksik), encoding="utf-8")
    r = dondurma.dogrula(man2, kok)
    assert r["uyumlu"] is False and r["kaynak_secimi_surumu"] is None and "kaynak_secimi_surumu" in r["farkli"]
    assert dondurma.dogrula(tmp_path / "yok.json", kok)["kaynak_secimi_surumu"] is None


def test_surum_uyumu_ve_kontrolu():
    d11 = {"durum": "dondu", "uyumlu": True, "kaynak_secimi_surumu": "ks-1.1"}
    assert K.surum_uyumu(d11, "ks-1.1", False) is True
    assert K.surum_uyumu(d11, "ks-1.0", False) is False
    assert K.surum_uyumu({"kaynak_secimi_surumu": None}, "ks-1.1", False) is False        # manifest yok
    assert K.surum_uyumu(d11, "ks-1.0", True) is True and K.surum_uyumu(d11, "ks-1.1", True) is True   # KR-A
    with pytest.raises(SystemExit, match="uyuşmuyor"):
        K.surum_kontrol(d11, "ks-1.0", False, taslak_izni=False)
    assert K.surum_kontrol(d11, "ks-1.0", False, taslak_izni=True) is False                # taslak olarak
    assert K.surum_kontrol(d11, "ks-1.1", False, taslak_izni=False) is True


def test_kr_ayar_dogrulamasi_kesin_form_ve_anahtarla(tmp_path, monkeypatch):
    K.kr_ayar_dogrula()                                                             # gerçek kesin dosyalar: geçer
    for ad in ("kr_ayar_formu.md", "kr_ayar_anahtar.json"):
        (tmp_path / ad).write_bytes((ETIKET_DIR / ad).read_bytes())
    K.kr_ayar_dogrula(tmp_path)
    f = tmp_path / "kr_ayar_formu.md"
    f.write_text(f.read_text(encoding="utf-8").replace("83.05", "83.06", 1), encoding="utf-8")
    with pytest.raises(SystemExit, match="eşleşmiyor"):
        K.kr_ayar_dogrula(tmp_path)
    (tmp_path / "kr_ayar_anahtar.json").unlink()
    with pytest.raises(SystemExit, match="yok"):
        K.kr_ayar_dogrula(tmp_path)


def test_cikti_yolu_ad_hakemi_degismedi_kr_surumlu():
    from pathlib import Path
    from eval import hakem as H
    k = Path("x/2026-12-20_gemini.json")
    assert H.cikti_yolu(k, "hakem-1.0").name == "2026-12-20_gemini_hakem_hakem-1.0.json"
    assert H.cikti_yolu(k, "hakem-kr-1.0", ek="ks-1.1").name == "2026-12-20_gemini_hakem_hakem-kr-1.0_ks-1.1.json"
    assert H.cikti_yolu(k, "hakem-kr-1.0", ek="ks-1.0") != H.cikti_yolu(k, "hakem-kr-1.0", ek="ks-1.1")


def test_parse_args_kaynak_secimi():
    assert K.parse_args(["x.json", "--kaynak-secimi", "ks-1.0"]).kaynak_secimi == "ks-1.0"
    assert K.parse_args(["x.json"]).kaynak_secimi is None
    assert K.parse_args(["--kr-ayar"]).kr_ayar is True and K.parse_args(["--kr-ayar"]).dosya is None
    with pytest.raises(SystemExit):
        K.parse_args(["x.json", "--kaynak-secimi", "ks-2"])


def test_kosul_eslesmesi_kelime_sinirli_bosluk_silinmez():
    """"Model Acc" içinde "ModelA" aranmaz (boşluk silerek eşleştirme ilgisiz parçayı ilgili sanırdı)."""
    t = K._bosluksuz("Model Acc  F1\n ConvBERTurk mC4 (uncased) 83.05")
    assert not K._icinde("ModelA", t) and not K._icinde("F", t)
    assert K._icinde("F1", t) and K._icinde("convberturk mc4 (uncased)", t) and K._icinde("ConvBERTurk  mC4", t)
    yaniltici = Parca("x:p1:c0", "Model Acc 83.05 " + TABLO, 1)
    assert K.deger_parcalari([yaniltici], {"deger": "83.05", "metrik": "kesinlik", "kosul": "ModelA"})[0] == []


def test_kaynaklari_kur_makaleler_arasi_ayni_parca_kimligi_karismaz():
    """ks-1.0'da X'in seçtiği parça, aynı kimliği taşıyan Y parçasının ks-1.1 tablo ekini engellemez."""
    tablo = Parca("x:p1:c1", "ModelA 83.05 1.11 1.12 1.13 1.14 2.11 2.12", 1)
    baslik = Parca("x:p1:c0", "Tablo 3 ModelA kesinlik sonuçları", 1)
    derlem = {"X": (baslik, tablo), "Y": (baslik, tablo)}
    analizler = {"X": {"alanlar": {"results": {"atiflar": [{"alinti": "ModelA 83.05", "sayfa": 1,
                                                            "parca_id": "x:p1:c1"}]}}},
                 "Y": {"alanlar": {}}}
    metrikler = [{"no": 1, "makale": "Y", "deger": "83.05", "metrik": "kesinlik", "kosul": "ModelA",
                  "alinti": "ModelA kesinlik sonuçları"}]
    k10 = K.kaynaklari_kur(["X", "Y"], analizler, metrikler, derlem, "ks-1.0")
    assert [(k["makale"], k["parca_id"]) for k in k10] == [("X", "x:p1:c1"), ("Y", "x:p1:c0")]
    k11 = K.kaynaklari_kur(["X", "Y"], analizler, metrikler, derlem, "ks-1.1")
    assert k11[:2] == k10 and [(k["makale"], k["parca_id"], k["no"]) for k in k11[2:]] == [("Y", "x:p1:c1", 3)]


def test_derlem_parcalari_denetimi_cagirir(monkeypatch):
    def hata(_):
        raise ValueError("denetim çağrıldı")
    monkeypatch.setattr(K, "derlem_dogrula", hata)
    with pytest.raises(ValueError, match="denetim çağrıldı"):
        K.derlem_parcalari.__wrapped__()
