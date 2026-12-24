"""Ek değerlendirme E1: kör form, sıra, denetim ve uyum hesabı (ağsız; gerçek etiket kullanılmaz)."""
import json
import re

import pytest

from eval import dondurma, ek_analiz as e


@pytest.fixture(scope="module")
def form(tmp_path_factory):
    d = tmp_path_factory.mktemp("ek")
    kayit = {"cikti": {"alanlar": {
        "objective": {"durum": "bulundu", "deger": "<img src=x> amaç", "atiflar": [{"sayfa": 1, "alinti": "uydurma <b>alıntı</b>"}]},
        "results": {"durum": "doğrulanamadı", "deger": None, "atiflar": []}}}, "durum": "yanlis_cevap"}
    kaynak = {}
    for s in e.KAYNAKLAR:
        kaynak[s] = d / f"{s}.json"
        kaynak[s].write_text(json.dumps({"vakalar": [{"id": v, **kayit} for v in e.VAKALAR]}), encoding="utf-8")
    e.olustur(d, kaynak)
    return d


def _etiketle(d, n=10, **ust):
    kimlik = list(json.loads((d / e.ANAHTAR).read_text(encoding="utf-8"))["form_id_birim"])[:n]
    v = {"etiketleyen": "Test", "tarih": "2026-01-01", "kesin": True, "beyan": {"yz_gorusu_alindi": False}, "etiketler": [
        {"form_id": f, "etiket": "dogru", "gerekce": "g", "alanlar": {"objective": {"destek": "destekli"}}} for f in kimlik], **ust}
    (d / e.ETIKET).write_text(json.dumps(v), encoding="utf-8")


def test_sira_tohumlu_ve_dengeli():
    s = e.sira()
    assert s == e.sira() and len(set(s)) == 10
    assert {x[:4] for x in s[:5]} == set(e.VAKALAR) == {x[:4] for x in s[5:]}
    assert sum(x.endswith("gemini") for x in s) == 5 and not any("AN01" in x for x in s)


def test_form_kor_ve_kacisli(form):
    h = (form / e.FORM).read_text(encoding="utf-8")
    assert not re.search(r"gemini|groq|gpt-oss|yanlis_cevap|AN0\d", h, re.I)
    assert "<img" not in h and "uydurma &lt;b&gt;" in h and "%%" not in h
    assert h.count("<section") == 10 and h.count('data-alan="objective"') == 10
    assert 'data-alan="results"' not in h and "checked>" not in h     # boş alan işaretlenmez, ön seçim yok


def test_var_olan_formun_uzerine_yazmaz(form):
    with pytest.raises(SystemExit, match="üzerine yazılmaz"):
        e.olustur(form)


def test_alinti_sayfa_metninde_isaretlenir():
    assert e._sayfa_html("a < b iki  üç\ndört beş", "iki üç dört") == "a &lt; b <mark>iki  üç\ndört</mark> beş"


def test_denetim(form):
    _etiketle(form)
    assert e.denetle(form) == []
    _etiketle(form, 6)                                   # baştan kesintisiz bölüm geçerli
    assert e.denetle(form) == []
    d = json.loads((form / e.ETIKET).read_text(encoding="utf-8"))
    d["etiketler"].pop(2)
    d["etiketler"][0]["etiket"] = None
    d.update(kesin=False, beyan={})
    (form / e.ETIKET).write_text(json.dumps(d), encoding="utf-8")
    assert len(e.denetle(form)) == 4


def test_uyum_yalniz_kesin_etiketle(form, tmp_path):
    _etiketle(form, kesin=False)
    with pytest.raises(SystemExit, match="kesin"):
        e.uyum_hesapla(form, tmp_path)
    _etiketle(form)
    for s, y in e.KAYNAKLAR.items():
        karar = "dogru" if s == "gemini" else "yanlis"
        e.hakem.cikti_yolu(tmp_path / y.name, "hakem-1.0").write_text(json.dumps({"meta": {"taslak": False}, "birimler": [
            {"vaka_id": v, "hakem_durumu": "tamam", "hakem": {"karar": karar}} for v in e.VAKALAR]}), encoding="utf-8")
    r = e.uyum_hesapla(form, tmp_path)
    assert (r["n_gecerli"], r["yuzde_uyum"], r["makale_sayisi"], r["planlanan"]) == (10, 0.5, 5, 10)


def test_dondurulan_dosyalarla_kesismez():
    assert not {x for x in dondurma.DOSYALAR if "ek_analiz" in str(x)}
