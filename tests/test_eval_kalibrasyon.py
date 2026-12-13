"""Hakem kalibrasyonu altyapısının ağsız testleri: örnek seçimi (eval/ornekleme.py), uyum ölçümü (eval/uyum.py)
ve SHA-256 dondurma denetimi (eval/dondurma.py)."""
from __future__ import annotations

import copy
import json

import pytest

from eval import dondurma as D
from eval import hakem as H
from eval import ornekleme as O
from eval import puanlama as P
from eval import uyum as U

DATA = P.eval_set()
KALIB = set(DATA["kalibrasyon_vakalari"]["vakalar"])


# ---------------------------------------------------------------- örnek seçimi

def test_plan_belirlenimci_ve_depodaki_planla_ayni():
    a, b = O.plan_olustur(DATA), O.plan_olustur(DATA)
    assert a == b
    assert json.loads(O.PLAN_PATH.read_text(encoding="utf-8")) == a      # depodaki plan yeniden üretilebilir


def test_dogrulama_kumesi_bagimsiz_katmanli_ve_dengeli():
    plan = O.plan_olustur(DATA)
    d = plan["dogrulama"]
    vakalar = [b["vaka"] for b in d]
    assert len(d) == 16 and len(set(vakalar)) == 16                           # farklı vakalar
    assert not set(vakalar) & KALIB                                           # kalibrasyon vakası yok
    for s in O.SAGLAYICILAR:
        g = [b for b in d if b["saglayici"] == s]
        assert len(g) == 8 and sum(b["katman"] == "analiz" for b in g) == 2
    uygun = O.uygun_bagimsiz(DATA)
    assert len(uygun["qa"]) == 18 and len(uygun["analiz"]) == 5
    assert set(vakalar) <= set(uygun["qa"]) | set(uygun["analiz"])
    yedek = plan["yedek"]["qa"] + plan["yedek"]["analiz"]
    assert not set(yedek) & set(vakalar) and set(yedek) | set(vakalar) == set(uygun["qa"]) | set(uygun["analiz"])
    assert {b["vaka"] for b in plan["ayar"]} == KALIB and {b["vaka"] for b in plan["ek_kalibrasyon"]} == KALIB


def test_kapsam_disi_vakalar_secilmez():
    vakalar = {b["vaka"] for b in O.plan_olustur(DATA)["dogrulama"]}
    assert not any(v.startswith(("KR", "GA")) or v == "ZR02" for v in vakalar)


def test_secim_sonuclardan_ve_olcutlerden_bagimsiz():
    degisik = copy.deepcopy(DATA)
    for v in degisik["vakalar"]:
        v["kriterler"] = {"zorunlu": [], "tam_puan": []}      # puanlama ölçütleri değişse de seçim değişmez
    assert O.plan_olustur(degisik) == O.plan_olustur(DATA)
    assert O.plan_olustur(DATA, tohum=1)["dogrulama"] != O.plan_olustur(DATA)["dogrulama"]


def _girdi(vid, cevap="cevap metni"):
    return H.HakemGirdisi(vaka_id=vid, soru="soru?", cevap=cevap,
                          alintilar=({"no": 1, "makale": "A", "sayfa": 2, "metin": "alıntı"},), vaka_sorusu=None)


def test_etiket_formu_korlestirilmis():
    birimler = [("SC03@gemini", _girdi("SC03")), ("SC04@groq", _girdi("SC04")), ("AN02@gemini", _girdi("AN02"))]
    form, anahtar, sablon = O.etiket_formu(birimler, 7, H.rubrik_yukle(), "Form")
    for gizli in ("gemini", "groq", "SC03", "SC04", "AN02", "@"):
        assert gizli not in form
    assert sorted(anahtar["form_id_birim"].values()) == sorted(b for b, _ in birimler)
    assert all(e["etiket"] is None for e in sablon["etiketler"]) and sablon["kesin"] is False
    assert O.etiket_formu(birimler, 7, H.rubrik_yukle(), "Form") == (form, anahtar, sablon)


def test_ayar_etiketleri_yalniz_ogrenci_onayli_ve_yontemi_belirtilmis():
    """İnsan etiketleri yalnız öğrenci girer ve onaylar (öğrenci kararı, 2026-12-13). Doldurulan her etiket
    geçerli bir karar, gerekçe, öğrenci onayı ve etiketleme yöntemi taşır; yapay zekâ destekli etiket bağımsız
    insan etiketi gibi görünemez. Etiketleme bitene kadar dosya kesinleşmiş sayılmaz."""
    sablon = json.loads((O.ETIKET_DIR / "ayar_pilot_etiketleri.json").read_text(encoding="utf-8"))
    assert len(sablon["etiketler"]) == 5
    doldurulan = [e for e in sablon["etiketler"] if e["etiket"] is not None]
    if len(doldurulan) < 5:
        assert sablon["kesin"] is False
    for e in doldurulan:
        assert e["etiket"] in ("dogru", "kismen_dogru", "yanlis", "degerlendirilemez"), e["form_id"]
        assert e["gerekce"] and e["ogrenci_onayi"] is True, e["form_id"]
        assert e["etiketleme_yontemi"] in ("insan", "yz_destekli_insan"), e["form_id"]
        if e["etiketleme_yontemi"] == "yz_destekli_insan":
            assert e["yz_destegi"], e["form_id"]
    if any(e.get("etiketleme_yontemi") == "yz_destekli_insan" for e in doldurulan):
        assert "BAĞIMSIZ insan etiketi olarak sunulmaz" in sablon["etiketleme_yontemi_notu"]
    form = (O.ETIKET_DIR / "ayar_pilot_formu.md").read_text(encoding="utf-8")
    assert "gemini" not in form.lower() and "yanlis_cevap" not in form and "kismi" not in form


# ---------------------------------------------------------------- uyum ölçümü

def test_cohen_kappa_bilinen_deger():
    # 2×2: [[20, 5], [10, 15]] → p_o = 0,70; p_e = 0,5·0,6 + 0,5·0,4 = 0,50; κ = 0,40
    a = ["dogru"] * 25 + ["yanlis"] * 25
    b = ["dogru"] * 20 + ["yanlis"] * 5 + ["dogru"] * 10 + ["yanlis"] * 15
    assert U.cohen_kappa(a, b) == pytest.approx(0.40)
    assert U.yuzde_uyum(a, b) == pytest.approx(0.70)
    m = U.karisiklik_matrisi(a, b)
    assert m["dogru"]["dogru"] == 20 and m["dogru"]["yanlis"] == 5 and m["yanlis"]["dogru"] == 10


def test_kappa_uc_durumlar():
    a = ["dogru", "kismen_dogru", "yanlis"]
    assert U.cohen_kappa(a, a) == pytest.approx(1.0)
    assert U.cohen_kappa(["dogru"] * 3, ["dogru"] * 3) is None          # tek sınıf: tanımsız
    assert U.cohen_kappa([], []) is None
    # hiç uyum yok: p_o = 0, p_e = 1/3 → κ = −0,5 (şanstan kötü uyum negatif)
    assert U.cohen_kappa(a, ["kismen_dogru", "yanlis", "dogru"]) == pytest.approx(-0.5)


def test_bootstrap_belirlenimci_ve_noktayi_kapsar():
    a = ["dogru", "dogru", "kismen_dogru", "yanlis", "dogru", "yanlis", "kismen_dogru", "dogru"]
    b = ["dogru", "kismen_dogru", "kismen_dogru", "yanlis", "dogru", "yanlis", "dogru", "dogru"]
    ga = U.kappa_guven_araligi(a, b)
    assert ga == U.kappa_guven_araligi(a, b) and ga[0] <= U.cohen_kappa(a, b) <= ga[1]


def test_saglayici_yanliligi_ve_rapor():
    k = [{"birim_id": "1", "saglayici": "gemini", "insan": "kismen_dogru", "hakem": "dogru"},
         {"birim_id": "2", "saglayici": "gemini", "insan": "dogru", "hakem": "dogru"},
         {"birim_id": "3", "saglayici": "groq", "insan": "dogru", "hakem": "yanlis"},
         {"birim_id": "4", "saglayici": "groq", "insan": "yanlis", "hakem": "yanlis"},
         {"birim_id": "5", "saglayici": "groq", "insan": "degerlendirilemez", "hakem": "dogru"},
         {"birim_id": "6", "saglayici": "gemini", "insan": "dogru", "hakem": None}]
    r = U.uyum_raporu(k)
    assert r["n_toplam"] == 6 and r["n_gecerli"] == 4
    assert r["n_insan_degerlendirilemez"] == 1 and r["n_hakem_sonucu_yok"] == 1
    y = r["saglayici_yanliligi"]
    assert y["gemini"]["hakem_comert"] == 1 and y["gemini"]["dogru_orani_farki"] == pytest.approx(0.5)
    assert y["groq"]["hakem_kati"] == 1 and y["groq"]["ortalama_sira_farki"] == pytest.approx(-1.0)


def test_birlestir_uc_puan_ayri_alanlarda():
    rows = U.birlestir({"SC03@gemini": "gecti"}, {"SC03@gemini": "kismen_dogru"}, {"SC04@groq": "dogru"})
    assert rows == [
        {"birim_id": "SC03@gemini", "otomatik_kural": "gecti", "insan_etiketi": "kismen_dogru", "llm_hakem": None},
        {"birim_id": "SC04@groq", "otomatik_kural": None, "insan_etiketi": None, "llm_hakem": "dogru"},
    ]


# ---------------------------------------------------------------- SHA-256 dondurma

# Gizli olmayan hakem yapılandırması özeti (manifest için; §16.19)
YAPI = {"base_url_host": "hakem.example", "model": "hakem-test", "reasoning_effort": "low", "max_tokens": 4000,
        "sicaklik": 0.0, "sema_duzeltme": 1}


def _kok(tmp_path):
    for d in D.DOSYALAR:
        p = tmp_path / d
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((D.ROOT / d).read_bytes())
    return tmp_path


def test_ozet_satir_sonundan_bagimsiz(tmp_path):
    lf, crlf = tmp_path / "lf.txt", tmp_path / "crlf.txt"
    lf.write_bytes(b"a\nb\n")
    crlf.write_bytes(b"a\r\nb\r\n")
    assert D.ozet(lf) == D.ozet(crlf)


def test_manifest_degisikligi_ve_eksigi_yakalar(tmp_path):
    kok = _kok(tmp_path)
    man = tmp_path / "dondurma.json"
    D.kaydet(D.manifest_olustur("taslak", root=kok, hakem_yapilandirmasi=YAPI), man)
    assert D.dogrula(man, kok) == {"durum": "taslak", "uyumlu": True, "farkli": [], "eksik": [],
                                   "kaynak_secimi_surumu": "ks-1.1", "hakem_yapilandirmasi": YAPI}
    rubrik = kok / "eval" / "hakem_rubrigi_v1.json"
    rubrik.write_text(rubrik.read_text(encoding="utf-8").replace("hakem-1.0", "hakem-1.0x"), encoding="utf-8")
    (kok / "eval" / "hakem_istemi_v1.md").unlink()
    r = D.dogrula(man, kok)
    assert not r["uyumlu"] and r["farkli"] == ["eval/hakem_rubrigi_v1.json"] and r["eksik"] == ["eval/hakem_istemi_v1.md"]


def test_dondu_manifest_uzerine_yazilmaz(tmp_path):
    kok = _kok(tmp_path)
    man = tmp_path / "dondurma.json"
    D.kaydet(D.manifest_olustur("dondu", root=kok, hakem_yapilandirmasi=YAPI), man)
    with pytest.raises(PermissionError, match="üzerine yazılmaz"):
        D.kaydet(D.manifest_olustur("taslak", root=kok), man)


def test_dondurma_ogrenci_onayi_ister(tmp_path, monkeypatch):
    monkeypatch.setattr(D, "MANIFEST", tmp_path / "dondurma.json")
    assert D.main(["--olustur", "--durum", "dondu"]) == 2 and not (tmp_path / "dondurma.json").exists()


def test_dondurulan_dosyalar_depoda_var():
    assert all(h is not None for h in D.hesapla().values())


def test_depodaki_manifest_varsa_uyumlu():
    """CI koruması: dondurmadan sonra kural/hakem malzemesi sessizce değişirse bu test kırmızı olur."""
    r = D.dogrula()
    if r["durum"] == "yok":
        pytest.skip("Henüz dondurma manifesti yok (öğrenci onayı bekleniyor).")
    assert r["uyumlu"], r


def _sonuc(durumlar: dict[str, str]) -> dict:
    return {"vakalar": [{"id": v, "durum": d} for v, d in durumlar.items()]}


def test_yedek_kurali_yalnizca_cevapsiz_birimde_ve_kayitli_sirayla():
    plan = O.plan_olustur(DATA)
    hepsi = {v["id"]: "gecti" for v in DATA["vakalar"]}
    gemini = {**hepsi, "SC08": "api_hatasi", "SC06": "yanlis_cevap", "AN03": "kota_asimi", "AN04": "calistirilmadi"}
    groq = {**hepsi, "SC10": "zaman_asimi", "SC07": "api_hatasi"}
    rows = O.dogrulama_birimlerini_coz(plan, {"gemini": _sonuc(gemini), "groq": _sonuc(groq)})
    by = {r["planlanan"]: r for r in rows}
    assert len(rows) == 16
    # cevapsız → yedek listesindeki ilk uygun vaka; kötü cevap (yanlis_cevap) örneklemden ÇIKARILMAZ
    assert by["SC08@gemini"]["sonuc"] == "yedekle_degistirildi" and by["SC08@gemini"]["birim_id"] == "SC10@gemini"
    assert "api_hatasi" in by["SC08@gemini"]["neden"]
    assert by["SC06@gemini"]["sonuc"] == "kullanildi"
    # Groq'ta SC10 cevapsız → atlanır, sıradaki SC11 kullanılır; aynı yedek iki kez kullanılmaz
    assert by["SC07@groq"]["birim_id"] == "SC11@groq"
    # analiz katmanında tek yedek (AN02): ilk eksik birime gider, ikincisi "eksik" raporlanır
    assert by["AN03@gemini"]["birim_id"] == "AN02@gemini"
    assert by["AN04@gemini"]["sonuc"] == "eksik" and by["AN04@gemini"]["birim_id"] is None
    assert sum(r["sonuc"] == "kullanildi" for r in rows) == 12
