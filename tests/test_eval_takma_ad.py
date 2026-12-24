"""Takma adlı yayımlanan iki dondurulmuş etiket dosyası (EVAL_PLAN §17.13): istisna dar kalmalı, dondurma gevşememeli."""
from __future__ import annotations

import json
import re

import pytest

from eval import dondurma as D

TAKMA_AD = "Degerlendirici_01"
YOLLAR = ("eval/etiketler/ayar_pilot_etiketleri.json", "eval/etiketler/kr_ayar_etiketleri.json")
ETIKET = D.ROOT / "eval" / "etiketler"
# (yayımlanan dosya, yalnız yerelde duran asıl)
CIFTLER = [(D.ROOT / y, ETIKET / "asil" / y.rsplit("/", 1)[1]) for y in YOLLAR] + [
    (ETIKET / "yayin" / ad, ETIKET / ad) for ad in ("dogrulama_1_etiketleri.json", "ek_analiz_etiketleri.json")]


def _oku(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _yaz(p, veri):
    p.write_text(json.dumps(veri, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def _tek_deger_bozuk(metin):
    """Ham JSON metnindeki her anahtarı ve değeri sırayla, geri kalan her baytı koruyarak bozar."""
    for m in re.finditer(r'"(?:[^"\\]|\\.)*"|\btrue\b|\bfalse\b|\bnull\b|-?\d+(?:\.\d+)?', metin):
        s = m.group()
        yeni = {"true": "false", "false": "true", "null": "1"}.get(s) or (s[:-1] + 'x"' if s[0] == '"' else s + "1")
        yield s, metin[:m.start()] + yeni + metin[m.end():]


@pytest.fixture
def kok(tmp_path):
    for d in D.DOSYALAR:
        p = tmp_path / d
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes((D.ROOT / d).read_bytes())
    assert D.dogrula(D.MANIFEST, tmp_path)["uyumlu"]
    return tmp_path


def _reddedildi(kok, *yollar, manifest=None):
    r = D.dogrula(manifest or D.MANIFEST, kok)
    return not r["uyumlu"] and r["farkli"] == list(yollar)


def test_istisna_yalniz_iki_dosya_ve_dondurulmus_asil_ozetler():
    dondurulan = _oku(D.MANIFEST)["dosyalar"]
    assert set(D.TAKMA_ADLI_YAYIN) == set(YOLLAR)
    for yol, (asil, yayin) in D.TAKMA_ADLI_YAYIN.items():
        assert dondurulan[yol] == asil != yayin == D.ozet(D.ROOT / yol)


def test_yayimlanan_etiketlerde_takma_ad_var():
    assert [_oku(yayin)["etiketleyen"] for yayin, _ in CIFTLER] == [TAKMA_AD] * 4


def test_asil_ile_yayin_yalniz_etiketleyen_alaninda_farkli():
    """Asıllar gerçek ad içerdiği için yalnız yereldedir; CI'da ve temiz kopyada bu test atlanır."""
    yerel = [(y, a) for y, a in CIFTLER if a.exists()]
    if not yerel:
        pytest.skip("Asıl etiket dosyaları yalnız yerelde.")
    for yayin, asil in yerel:
        y, a = _oku(yayin), _oku(asil)
        assert y.pop("etiketleyen") != a.pop("etiketleyen") and y == a, yayin.name


@pytest.mark.parametrize("yol, karar_alani", list(zip(YOLLAR, ("etiket", "karar"))))
def test_etiket_dosyasindaki_her_deger_degisikligi_reddedilir(kok, yol, karar_alani):
    """Karar, gerekçe, tarih, onay, vaka kimliği ve takma ad dahil her değer (ve alan adı) tek tek bozulur."""
    metin = (kok / yol).read_bytes().decode("utf-8")
    ilk = json.loads(metin)["etiketler"][0]
    bozulan = set()
    for deger, bozuk in _tek_deger_bozuk(metin):
        assert json.loads(bozuk) != json.loads(metin)                       # geçerli JSON, içerik gerçekten farklı
        (kok / yol).write_bytes(bozuk.encode("utf-8"))
        assert _reddedildi(kok, yol), deger
        bozulan.add(deger)
    assert {json.dumps(ilk[a], ensure_ascii=False) for a in (karar_alani, "gerekce", "tarih", "form_id")} <= bozulan
    assert {"true", json.dumps(TAKMA_AD)} <= bozulan
    (kok / yol).write_bytes(metin.encode("utf-8"))
    assert D.dogrula(D.MANIFEST, kok)["uyumlu"]                             # asıl içerik geri gelince yine uyumlu


@pytest.mark.parametrize("yol", YOLLAR)
def test_etiket_silme_ve_alan_ekleme_reddedilir(kok, yol):
    veri = _oku(kok / yol)
    for bozuk in ({**veri, "etiketler": veri["etiketler"][:-1]}, {**veri, "yeni_alan": 1}):
        _yaz(kok / yol, bozuk)
        assert _reddedildi(kok, yol)


def test_yayin_dosyalari_birbirinin_yerine_gecemez(kok):
    a, b = (kok / y for y in YOLLAR)
    ia, ib = a.read_bytes(), b.read_bytes()
    a.write_bytes(ib)
    b.write_bytes(ia)
    assert _reddedildi(kok, *YOLLAR)


def test_disaridan_eslestirme_dosyasi_istisna_ekleyemez(kok):
    yol = "eval/puanlama.py"
    asil = D.ozet(kok / yol)
    (kok / yol).write_text("# degisti\n", encoding="utf-8")
    for ad in ("anonimlestirme.json", "takma_ad.json"):
        _yaz(kok / "eval" / ad, {yol: {"asil_sha256": asil, "yayin_sha256": D.ozet(kok / yol)}})
    assert _reddedildi(kok, yol)


def test_manifestteki_asil_ozet_degisirse_istisna_gecmez(kok):
    m = _oku(D.MANIFEST)
    m["dosyalar"][YOLLAR[0]] = "0" * 64
    _yaz(kok / "manifest.json", m)
    assert _reddedildi(kok, YOLLAR[0], manifest=kok / "manifest.json")
