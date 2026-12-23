"""Maliyet betiği: hesap elle bulunan değerle aynı, ölçülmeyen işlem uydurulmuyor (ağsız)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import maliyet_hesapla as m  # noqa: E402

FIYAT = {"kontrol_tarihi": "2026-01-01", "modeller": {
    "a": {"girdi": 1.0, "cikti": 10.0}, m.GOMME: {"girdi": 0.15, "cikti": 0.0}}}
ADET = {"qa": 2, "analiz": 1, "karsilastirma": 1}


def test_birim_maliyet_elle_hesapla_ayni():
    assert m.birim_maliyet({"girdi": 1000, "cikti": 200}, FIYAT["modeller"]["a"]) == pytest.approx(0.003)


def test_olcum_yalniz_kullanimdan_ve_modelsiz_vaka_haric():
    s = {"meta": {"tarih": "2026-01-01"}, "vakalar": [
        {"cikti": {"tur": "qa"}, "kullanim": {"girdi_token": 100, "cikti_token": 10, "llm_http_istegi": 1}},
        {"cikti": {"tur": "qa"}, "kullanim": {"girdi_token": 300, "cikti_token": 30, "llm_http_istegi": 2}},
        {"cikti": {"tur": "getirme"}, "kullanim": {"girdi_token": 0}}, {"cikti": None, "kullanim": None}]}
    assert m.olcum_cikar(s) == {"qa": {"n": 2, "girdi": 200, "cikti": 20, "istek": 1.5, "tarih": "2026-01-01"}}


def test_olculmeyen_islem_uydurulmaz_ve_toplam_verilmez():
    metin = m.tablo({"a": {"qa": {"n": 1, "girdi": 1000, "cikti": 200}}}, FIYAT, ADET, 1000, 0, 5)
    assert metin.count("ölçülmedi | — | — | — |") == 2 and "**Toplam**" not in metin
    assert "0,00300 $ | 0,0060 $ | 6,00 $" in metin


def test_depodaki_fiyat_ve_olcumler_tam():
    fiyat, olcum = m.oku(m.KOK / "fiyatlar.json"), m.oku(m.OLCUM)
    assert all(x["kaynak"].startswith("https://") for x in fiyat["modeller"].values()) and fiyat["kontrol_tarihi"]
    assert set(olcum) <= set(fiyat["modeller"])
    assert all(o["n"] > 0 and o["tarih"] for t in olcum.values() for o in t.values())
