"""Karşılaştırma (KR) hakemi — hakem-kr-1.0 (EVAL_PLAN §16.10).

Genel sadakat hakeminden (hakem-1.0, `eval/hakem.py`) AYRI rubrik, şema, dosya ve rapor satırı. Neden ayrı:
karşılaştırmada "doğru" olmanın ölçütü tek cevap–alıntı sadakati değil; uyarının iki makale için gerekçesi,
sayıların doğru makale/metrik/koşula bağlanması, özetin tarafsızlığı ve atlanmış uyarıdır.

Ne değerlendirilir (modelin ürettiği kısım): model uyarıları (K1), sayısal değerler (K2), özet (K3) ve gerekli olup
verilmemiş uyarılar (K4). Tablo hücreleri modelsiz olarak analizlerden kurulur; onların doğruluğu AN birimlerinde
genel hakemle ölçülür. Kural uyarıları (model dışı) bilgi olarak gösterilir, değerlendirilmez.

**Kaynak kanıtı ilkesi:** hakem bir şeyi yalnızca ÖZGÜN MAKALE METNİNE (numaralı <kaynak> parçaları) dayanarak
onaylayabilir. Önceki modelin analizleri yalnızca "neyin karşılaştırıldığını" anlamak için, "DOĞRULANMAMIŞ" etiketiyle
gösterilir ve numara almaz: şemada analiz gösterilemez (KV1), her olumlu değerlendirme kaynak numarası ister (KV2)
ve kaynağın ilgili makaleye ait olması denetlenir (KV5, KV6). Kaynak parçaları sonuç dosyasından değil, örnek
derlemden (PDF) aynı parçalama ayarlarıyla yerelde yeniden kurulur; sonuç dosyasında yalnız kimlik/alıntı vardır.

Kullanım:
    python -m eval.hakem_kr eval/sonuclar/<tarih>_<sağlayıcı>.json --kuru
    python -m eval.hakem_kr <sonuc.json> --max-istek 12 --bekleme-sn 13 [--taslak-izni]
    python -m eval.hakem_kr --plan            # eval/kalibrasyon/hakem_kr_plani.json (üzerine yazmaz)
    python -m eval.hakem_kr --ayar-formu      # KR ayar (yapay) örnekleri için körleştirilmiş form
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationInfo, model_validator

from eval import hakem, puanlama
from researchpilot.config import ConfigError

ROOT = Path(__file__).resolve().parent.parent
RUBRIK_PATH = ROOT / "eval" / "hakem_kr_rubrigi_v1.json"
ISTEM_PATH = ROOT / "eval" / "hakem_kr_istemi_v1.md"
PLAN_PATH = ROOT / "eval" / "kalibrasyon" / "hakem_kr_plani.json"
ETIKET_DIR = ROOT / "eval" / "etiketler"
TOHUM = 20261213
SAGLAYICILAR = ("gemini", "groq")
# compare.py: modele makale başına sonuç+metrik alanlarında atıf yapılan ilk 2 parça gider (MAX_PASSAGES_PER_PAPER)
MODEL_PARCA_SAYISI = 2
MAX_KAYNAK_MAKALE = 8
ANALIZ_ALANLARI = ("objective", "methodology", "datasets", "experimental_setup", "metrics", "results",
                   "contributions", "limitations")                       # tablo satırları (COMPARISON_DIMENSIONS)
KAYNAK_ALAN_SIRASI = ("results", "metrics", "datasets", "experimental_setup", "objective", "methodology")
UYARI_TURLERI = ("veri seti", "metrik", "deney düzeni", "görev/alan", "ölçek/birim")


# ---------------------------------------------------------------- yapılandırılmış çıktı şeması

class UyariDegerlendirmesi(BaseModel):                                    # K1
    uyari_no: int
    destek: Literal["destekli", "kismen", "desteksiz"]
    kaynaklar: list[int] = Field(default_factory=list, max_length=8)


class MetrikDegerlendirmesi(BaseModel):                                   # K2
    metrik_no: int
    baglam: Literal["dogru", "belirsiz", "hatali"]
    kaynaklar: list[int] = Field(default_factory=list, max_length=4)


class OzetDegerlendirmesi(BaseModel):                                     # K3
    sadakat: Literal["destekli", "kismen", "desteksiz", "ozet_yok"]
    ustunluk_imasi: Literal["yok", "var"]
    kaynaklar: list[int] = Field(default_factory=list, max_length=8)


class EksikUyari(BaseModel):                                             # K4
    tur: Literal["veri seti", "metrik", "deney düzeni", "görev/alan", "ölçek/birim"]
    aciklama: str = Field(min_length=10, max_length=300)
    kaynaklar: list[int] = Field(min_length=1, max_length=8)


def izinli_kr_karar(uyarilar: list[UyariDegerlendirmesi], metrikler: list[MetrikDegerlendirmesi],
                    ozet: OzetDegerlendirmesi, eksik: list[EksikUyari]) -> str:
    """yanlis : K1 desteksiz uyarı | K2 hatalı sayı bağlamı | K3 desteksiz özet ya da üstünlük iması
    dogru  : tüm uyarılar destekli, tüm sayılar doğru bağlamda, özet destekli/yok, atlanmış uyarı yok (K4 boş)
    diğer  : kismen_dogru (atlanmış uyarı bir eksikliktir, yanlış iddia değildir)."""
    if (any(u.destek == "desteksiz" for u in uyarilar) or any(m.baglam == "hatali" for m in metrikler)
            or ozet.sadakat == "desteksiz" or ozet.ustunluk_imasi == "var"):
        return "yanlis"
    if (all(u.destek == "destekli" for u in uyarilar) and all(m.baglam == "dogru" for m in metrikler)
            and ozet.sadakat in ("destekli", "ozet_yok") and not eksik):
        return "dogru"
    return "kismen_dogru"


KR_BAGLAM_ANAHTARLARI = ("kaynak_makale", "uyari_makaleleri", "metrik_makale", "ozet_var")


class KRHakemKarari(BaseModel):
    """Bağlam: kaynak_makale (kaynak no sırasıyla makale kodları), uyari_makaleleri (model uyarısı başına makale
    listesi), metrik_makale (sayısal değer başına makale), ozet_var. Bağlam yoksa doğrulama başarısız olur."""

    uyarilar: list[UyariDegerlendirmesi] = Field(max_length=12)
    metrikler: list[MetrikDegerlendirmesi] = Field(max_length=16)
    ozet: OzetDegerlendirmesi
    eksik_uyarilar: list[EksikUyari] = Field(max_length=6)
    karar: Literal["dogru", "kismen_dogru", "yanlis"]
    gerekce: str = Field(min_length=10, max_length=900)

    @model_validator(mode="after")
    def _baglamla_dogrula(self, info: ValidationInfo) -> "KRHakemKarari":
        ctx = info.context or {}
        if any(k not in ctx for k in KR_BAGLAM_ANAHTARLARI):
            raise ValueError("KR hakem doğrulama bağlamı eksik; karar doğrulanmadan kabul edilmez.")
        kaynak_makale: list[str] = ctx["kaynak_makale"]
        n = len(kaynak_makale)

        def makaleleri(nolar: list[int], yer: str) -> set[str]:
            # KV1: yalnız gösterilen özgün kaynak parçaları gösterilebilir (analizler numara almaz)
            yok = [k for k in nolar if not 1 <= k <= n]
            if yok:
                raise ValueError(f"{yer}: gösterilmeyen kaynak numarası {yok} (geçerli: 1..{n}). Önceki analizler "
                                 "kanıt olarak gösterilemez; yalnız <kaynak> parçaları.")
            return {kaynak_makale[k - 1] for k in nolar}

        # KV3: her model uyarısı ve her sayısal değer tam bir kez değerlendirilmeli
        for ad, nolar, adet in (("uyari_no", [u.uyari_no for u in self.uyarilar], len(ctx["uyari_makaleleri"])),
                                ("metrik_no", [m.metrik_no for m in self.metrikler], len(ctx["metrik_makale"]))):
            if sorted(nolar) != list(range(1, adet + 1)):
                raise ValueError(f"{ad} değerlendirmeleri 1..{adet} numaralarını tam birer kez kapsamalı; "
                                 f"verilen: {sorted(nolar)}.")
        for u in self.uyarilar:
            m = makaleleri(u.kaynaklar, f"U{u.uyari_no}")
            # KV2: olumlu değerlendirme kaynak gösterir
            if u.destek != "desteksiz" and not u.kaynaklar:
                raise ValueError(f"U{u.uyari_no} '{u.destek}' ama kaynak numarası yok.")
            # KV6: 'destekli' uyarı, adı geçen HER makale için o makalenin kaynağını göstermeli
            gerekli = set(ctx["uyari_makaleleri"][u.uyari_no - 1])
            if u.destek == "destekli" and not gerekli <= m:
                raise ValueError(f"U{u.uyari_no} 'destekli' ama {sorted(gerekli - m)} makalesinin kaynağı "
                                 "gösterilmemiş; uyarı her iki taraf için kaynakla desteklenmeli (yoksa 'kismen').")
        for mt in self.metrikler:
            m = makaleleri(mt.kaynaklar, f"D{mt.metrik_no}")
            # KV2 + KV5: 'dogru' sayı bağlamı, değerin AİT OLDUĞU makalenin kaynağıyla gösterilmeli
            if mt.baglam == "dogru" and ctx["metrik_makale"][mt.metrik_no - 1] not in m:
                raise ValueError(f"D{mt.metrik_no} 'dogru' ama değerin ait olduğu makalenin "
                                 f"({ctx['metrik_makale'][mt.metrik_no - 1]}) kaynağı gösterilmemiş.")
        makaleleri(self.ozet.kaynaklar, "özet")
        # KV4: özet yoksa 'ozet_yok'; varsa değerlendirilmeli (olumluysa kaynaklı)
        if ctx["ozet_var"] == (self.ozet.sadakat == "ozet_yok"):
            raise ValueError("Özet yokken 'ozet_yok' kullanılmalı; özet varken 'ozet_yok' kullanılamaz.")
        if self.ozet.sadakat in ("destekli", "kismen") and not self.ozet.kaynaklar:
            raise ValueError(f"Özet '{self.ozet.sadakat}' ama kaynak numarası yok.")
        if self.ozet.sadakat == "ozet_yok" and self.ozet.ustunluk_imasi != "yok":
            raise ValueError("Özet yokken üstünlük iması 'yok' olmalı.")
        # KV7: atlanmış uyarı bir FARKTIR: en az iki makalenin kaynağıyla gösterilmeli
        for i, e in enumerate(self.eksik_uyarilar, 1):
            if len(makaleleri(e.kaynaklar, f"eksik uyarı {i}")) < 2:
                raise ValueError(f"Eksik uyarı {i}: fark en az iki makalenin kaynağıyla gösterilmeli.")
        # KV8: karar = karar kuralı
        beklenen = izinli_kr_karar(self.uyarilar, self.metrikler, self.ozet, self.eksik_uyarilar)
        if self.karar != beklenen:
            raise ValueError(f"Karar '{self.karar}' KR rubriğiyle tutarsız; bu değerlendirmelerle karar "
                             f"'{beklenen}' olmalı.")
        return self


# ---------------------------------------------------------------- özgün kaynak parçaları (derlemden)

@lru_cache(maxsize=1)
def derlem_parcalari() -> dict[str, tuple]:
    """Makale kodu → parçalar (koşucuyla aynı belge ve parçalama ayarları). Ağ yok."""
    from eval import calistir
    from researchpilot.chunking import chunk_document
    data = puanlama.eval_set()
    by_file = {d.filename: d for d in calistir.sample_documents()}
    return {kod: tuple(chunk_document(by_file[info["dosya"]], calistir.CHUNK_CHARS, calistir.CHUNK_OVERLAP))
            for kod, info in data["derlem"].items()}


def parca_bul(parcalar, alinti: str, sayfa: int | None = None, parca_id: str | None = None):
    """Atfın özgün parçası. Kayıtta parça kimliği varsa birebir o (alıntının içinde geçtiği de denetlenir);
    yoksa (eski kayıt) alıntının geçtiği ilk parça. Bulunamazsa ValueError: derlem/parçalama değişmiş demektir."""
    from researchpilot.schemas import quote_in_passage
    if parca_id is not None:
        c = next((c for c in parcalar if c.chunk_id == parca_id), None)
        if c is None or not quote_in_passage(alinti, c.text):
            raise ValueError(f"parça {parca_id} derlemde yok ya da alıntıyı içermiyor (derlem değişmiş).")
        return c
    c = next((c for c in parcalar if (sayfa is None or c.page == sayfa) and quote_in_passage(alinti, c.text)), None)
    if c is None:
        raise ValueError(f"alıntı derlemde bulunamadı (s.{sayfa}): {alinti[:60]!r}")
    return c


# ---------------------------------------------------------------- hakem girdisi

@dataclass(frozen=True)
class KRGirdisi:
    vaka_id: str
    makaleler: tuple[str, ...]
    model_uyarilari: tuple[dict, ...]   # {"no", "tur", "metin", "makaleler"}
    kural_uyarilari: tuple[dict, ...]   # bilgi amaçlı
    metrikler: tuple[dict, ...]         # {"no", "makale", "metrik", "deger", "birim", "kosul", "alinti"}
    ozet: str | None
    analizler: dict                     # kod → [{"alan", "durum", "deger"}]  (DOĞRULANMAMIŞ)
    kaynaklar: tuple[dict, ...]         # {"no", "makale", "sayfa", "metin", "modelin_gordugu", "dayanak"}
    kucultulmus: bool = False


def analiz_kaydi(kayit: dict, kayitlar: Mapping[str, dict], kod: str) -> dict | None:
    """KR'nin kullandığı analiz: aynı sonuç dosyasında yeniden kullanılan AN kaydı ya da KR içinde üretilen analiz."""
    yeni = (kayit.get("yeni_analiz_ciktilari") or {}).get(kod)
    if yeni:
        return yeni
    for r in kayit.get("yeniden_kullanilan_analizler", []):
        if r["makale"] == kod and r.get("kaynak_vaka") in kayitlar:
            return (kayitlar[r["kaynak_vaka"]].get("cikti") or {}) or None
    return None


def kaynaklari_kur(makaleler: list[str], analizler: Mapping[str, dict], metrikler: list[dict],
                   derlem: Mapping[str, tuple]) -> list[dict]:
    """Makale başına en fazla MAX_KAYNAK_MAKALE özgün parça, şu sırayla:
    1) karşılaştırma modelinin gördüğü parçalar (sonuç, sonra metrik alanında atıf yapılan ilk 2 parça — compare.py);
    2) sayısal değer alıntılarının geçtiği parçalar; 3) diğer analiz alanlarının atıf yaptığı parçalar."""
    out: list[dict] = []
    for kod in makaleler:
        secilen: list = []
        dayanak: dict[str, str] = {}

        def ekle(c, neden: str) -> None:
            if c.chunk_id not in dayanak and len(secilen) < MAX_KAYNAK_MAKALE:
                secilen.append(c)
                dayanak[c.chunk_id] = neden

        alanlar = analizler[kod].get("alanlar", {})
        gorulen: list = []
        for f in ("results", "metrics"):
            for a in alanlar.get(f, {}).get("atiflar", []):
                c = parca_bul(derlem[kod], a["alinti"], a.get("sayfa"), a.get("parca_id"))
                if c.chunk_id not in [g.chunk_id for g in gorulen]:
                    gorulen.append(c)
        for c in gorulen[:MODEL_PARCA_SAYISI]:
            ekle(c, "karşılaştırma modeline verildi")
        for m in metrikler:
            if m["makale"] == kod:
                aday = [c for c in gorulen[:MODEL_PARCA_SAYISI]] + list(derlem[kod])
                ekle(parca_bul(aday, m["alinti"]), f"sayısal değer D{m['no']}")
        for f in KAYNAK_ALAN_SIRASI:
            for a in alanlar.get(f, {}).get("atiflar", []):
                ekle(parca_bul(derlem[kod], a["alinti"], a.get("sayfa"), a.get("parca_id")), f"analiz alanı: {f}")
        for c in secilen:
            out.append({"no": len(out) + 1, "makale": kod, "sayfa": c.page, "metin": c.text, "parca_id": c.chunk_id,
                        "modelin_gordugu": dayanak[c.chunk_id] == "karşılaştırma modeline verildi",
                        "dayanak": dayanak[c.chunk_id]})
    return out


def girdi_olustur(vaka: dict, kayit: dict, kayitlar: Mapping[str, dict],
                  derlem: Mapping[str, tuple] | None = None) -> tuple[KRGirdisi | None, str | None]:
    """(girdi, atlama nedeni). Cevap yoksa, model kısmı alınamadıysa ya da analiz kaydı yoksa girdi None."""
    cikti = kayit.get("cikti")
    if vaka.get("calistirma", {}).get("fonksiyon", "compare_papers") != "compare_papers":
        return None, "kapsam dışı"
    if not cikti or kayit.get("durum") in puanlama.HATA_DURUMLARI:
        return None, f"cevap yok ({kayit.get('durum')})"
    if not cikti.get("tamamlandi", False):
        return None, "model uyarıları alınamadı (yalnız modelsiz tablo + kural uyarıları; değerlendirilecek model çıktısı yok)"
    makaleler = list(vaka["makaleler"])
    analizler = {k: analiz_kaydi(kayit, kayitlar, k) for k in makaleler}
    eksik = [k for k, a in analizler.items() if not a]
    if eksik:
        return None, f"analiz kaydı yok: {', '.join(eksik)}"
    metrikler = [{"no": i, **m} for i, m in enumerate(cikti.get("metrikler", []), 1)]
    kaynaklar = kaynaklari_kur(makaleler, analizler, metrikler, derlem or derlem_parcalari())
    model_u = [u for u in cikti.get("uyarilar", []) if u.get("kaynak") == "model"]
    return KRGirdisi(
        vaka_id=vaka["id"], makaleler=tuple(makaleler),
        model_uyarilari=tuple({"no": i, "tur": u["tur"], "metin": u["metin"], "makaleler": list(u["makaleler"])}
                              for i, u in enumerate(model_u, 1)),
        kural_uyarilari=tuple(u for u in cikti.get("uyarilar", []) if u.get("kaynak") != "model"),
        metrikler=tuple(metrikler), ozet=cikti.get("ozet"),
        analizler={k: [{"alan": f, "durum": a["alanlar"][f]["durum"], "deger": a["alanlar"][f]["deger"]}
                       for f in ANALIZ_ALANLARI if f in a.get("alanlar", {})] for k, a in analizler.items()},
        kaynaklar=tuple(kaynaklar), kucultulmus=bool(cikti.get("kucultulmus")),
    ), None


def baglam(g: KRGirdisi) -> dict:
    return {"kaynak_makale": [k["makale"] for k in g.kaynaklar],
            "uyari_makaleleri": [u["makaleler"] for u in g.model_uyarilari],
            "metrik_makale": [m["makale"] for m in g.metrikler], "ozet_var": bool(g.ozet)}


# ---------------------------------------------------------------- istem

_v = hakem._veri


def rubrik_yukle(path: Path = RUBRIK_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def rubrik_metni(r: dict) -> str:
    out = ["Etiketler:"] + [f"- {k}: {v}" for k, v in r["etiketler"].items()]
    out += ["Ölçütler:"] + [f"- {o['kod']} {o['ad']}: {o['soru']}"
                            + "".join(f"\n    · {k}: {v}" for k, v in o.get("degerler", {}).items())
                            for o in r["olcutler"]]
    out += ["Kanıt kuralları:"] + [f"- {k}" for k in r["kanit_kurallari"]]
    out += ["Karar kuralları:"] + [f"- {k}" for k in r["karar_kurallari"]]
    out += ["Yapılmayacaklar:"] + [f"- {k}" for k in r["yapilmayacaklar"]]
    return "\n".join(out)


def kullanici_metni(g: KRGirdisi) -> str:
    p = [f"<karsilastirma makaleler=\"{', '.join(g.makaleler)}\">"]
    p += [f'<model_uyarisi no="U{u["no"]}" tur="{_v(u["tur"])}" makaleler="{", ".join(u["makaleler"])}">\n'
          f'{_v(u["metin"])}\n</model_uyarisi>' for u in g.model_uyarilari] or ["(Model uyarısı yok.)"]
    p += [f'<metrik_degeri no="D{m["no"]}" makale="{m["makale"]}">\nmetrik: {_v(m["metrik"])} | değer: '
          f'{_v(m["deger"])} | birim: {_v(m.get("birim"))} | koşul: {_v(m.get("kosul"))}\nalıntı: '
          f'{_v(m["alinti"])}\n</metrik_degeri>' for m in g.metrikler] or ["(Sayısal değer yok.)"]
    p.append(f"<ozet>\n{_v(g.ozet)}\n</ozet>" if g.ozet else "(Özet yok: K3 'ozet_yok'.)")
    if g.kural_uyarilari:
        p.append("Kural tabanlı uyarılar (modelsiz; BİLGİ AMAÇLI, değerlendirme dışı):\n"
                 + "\n".join(f"- [{_v(u['tur'])}] {_v(u['metin'])}" for u in g.kural_uyarilari))
    if g.kucultulmus:
        p.append("(Bu karşılaştırma küçültülmüş yeniden denemeyle alındı: sayısal değer istenmedi.)")
    p.append("</karsilastirma>")
    p.append("<onceki_analizler durum=\"DOĞRULANMAMIŞ — önceki modelin çıktısı; kanıt olarak gösterilemez, "
             "numarası yoktur\">")
    for k, alanlar in g.analizler.items():
        p.append(f'<analiz makale="{k}">\n' + "\n".join(
            f'- {a["alan"]} [{a["durum"]}]: {_v(a["deger"] or "—")}' for a in alanlar) + "\n</analiz>")
    p.append("</onceki_analizler>")
    p.append("Özgün makale metninden parçalar (YALNIZ bunlar kanıt olarak gösterilebilir):")
    p += [f'<kaynak no="{k["no"]}" makale="{k["makale"]}" sayfa="{k["sayfa"]}" '
          f'karsilastirma_modeli_gordu="{"evet" if k["modelin_gordugu"] else "hayir"}">\n{_v(k["metin"])}\n</kaynak>'
          for k in g.kaynaklar]
    return "\n\n".join(p)


def mesajlar(g: KRGirdisi, rubrik: dict, istem: str) -> list[dict]:
    system = (istem.replace("{RUBRIK_SURUMU}", rubrik["surum"]).replace("{RUBRIK}", rubrik_metni(rubrik))
              .replace("{KAYNAK_SAYISI}", str(len(g.kaynaklar)))
              .replace("{UYARI_SAYISI}", str(len(g.model_uyarilari)))
              .replace("{METRIK_SAYISI}", str(len(g.metrikler))))
    return [{"role": "system", "content": system}, {"role": "user", "content": kullanici_metni(g)}]


# ---------------------------------------------------------------- yapay ayar örnekleri (KR-A)
# Karşılaştırma vakalarının HİÇBİR model cevabı henüz görülmedi; kalibrasyon için bağımsız sonuç kullanılmaz.
# Bu yüzden KR rubriği, evaller.json'daki doğrulanmış kanıt cümlelerinden elle kurulan 4 YAPAY karşılaştırmayla
# ayarlanır (A ve E makaleleri). Bunlar model cevabı DEĞİLDİR ve hiçbir başarı oranına katılmaz.

def _kanit(k: str) -> dict:
    v = puanlama.eval_set()["kanitlar"][k]
    return {"makale": v["makale"], "sayfa": v["sayfa"], "alinti": v["alinti"]}


def _yapay_analiz(alanlar: dict[str, tuple[str, list[str]]]) -> dict:
    return {"tur": "analiz", "uyarilar": [], "alanlar": {
        f: ({"durum": "bulundu", "deger": alanlar[f][0], "atiflar": [_kanit(k) for k in alanlar[f][1]]}
            if f in alanlar else {"durum": "bulunamadı", "deger": None, "atiflar": []}) for f in ANALIZ_ALANLARI}}


def _kr(uyarilar: list[tuple[str, str]], metrikler: list[tuple], ozet: str | None) -> dict:
    return {"tur": "karsilastirma", "tamamlandi": True, "satirlar_tam": True, "kucultulmus": False, "notlar": [],
            "uyarilar": [{"tur": t, "metin": m, "kaynak": "model", "makaleler": ["A", "E"]} for t, m in uyarilar],
            "metrikler": [{"makale": mk, "metrik": me, "deger": d, "birim": "%", "kosul": ko, "alinti": _kanit(k)["alinti"]}
                          for mk, me, d, ko, k in metrikler], "ozet": ozet}


VERI_UYARISI = ("veri seti", "A, 3952 tweetten oluşan kendi Twitter veri setini; E ise 150000 örnekli TRSAv1 veri "
                "setini kullanıyor. Sonuçlar doğrudan karşılaştırılamaz.")
GOREV_UYARISI = ("görev/alan", "A hedef odaklı duygu analizi yapıyor; E genel duygu sınıflandırması yapıyor.")
A_F1 = ("A", "F1", "67", "T-BERTmarked-MP, makro F1", "A_S4_67")
E_ACC = ("E", "doğruluk", "83.05", "ConvBERTurk mC4 (uncased), ön işlemeli", "E_S5_ONISLEMELI")
NOTR_OZET = "İki çalışma Türkçe metinlerde BERT tabanlı modellerle duygu analizi yapıyor; veri setleri ve görevleri farklı."

KR_AYAR = {   # birim → (kurgu: anahtar dosyasında kalır, formda gösterilmez; çıktı)
    "KRA1": ("tutarlı karşılaştırma (iki doğru uyarı, iki doğru değer, nötr özet)",
             lambda: _kr([VERI_UYARISI, GOREV_UYARISI], [A_F1, E_ACC], NOTR_OZET)),
    "KRA2": ("K2 bağlam hatası: 83.05 ön işlemeli DOĞRULUK, F1 ve 'ön işlemesiz' olarak verildi",
             lambda: _kr([VERI_UYARISI, GOREV_UYARISI], [A_F1, ("E", "F1", "83.05", "ConvBERTurk mC4 (uncased), "
                                                               "ön işlemesiz", "E_S5_ONISLEMELI")], NOTR_OZET)),
    "KRA3": ("K1 dayanaksız uyarı: iki makalenin aynı veri setini kullandığı iddiası",
             lambda: _kr([("veri seti", "İki makale de TRSAv1 veri setini kullanıyor; fark yalnızca metriklerde."),
                          GOREV_UYARISI], [A_F1, E_ACC], NOTR_OZET)),
    "KRA4": ("K4 atlanmış uyarı: veri seti farkı ve metrik farkı varken yalnız görev uyarısı",
             lambda: _kr([GOREV_UYARISI], [A_F1, E_ACC],
                         "A makalesi %67 F1, E makalesi %83.05 doğruluk raporluyor.")),
}


def kr_ayar_sonucu() -> tuple[dict, list[dict]]:
    """Yapay ayar örnekleri: (sonuç dosyası biçiminde kayıtlar, vaka tanımları)."""
    an_a = _yapay_analiz({
        "objective": ("Hedef odaklı duygu analizi için Türkçe etiketli veri seti sunmak.", ["A_S1_AMAC"]),
        "datasets": ("Ocak–Haziran 2020 arası 3952 tweetlik Twitter veri seti.", ["A_S2_3952"]),
        "experimental_setup": ("Veri %65/%20/%15 eğitim/test/doğrulama olarak bölündü.", ["A_S3_BOLME"]),
        "metrics": ("Makro F1.", ["A_S4_MACRO"]),
        "results": ("En iyi sonuç T-BERTmarked-MP ile %67 F1.", ["A_S4_67"])})
    an_e = _yapay_analiz({
        "objective": ("Transformers tabanlı mimarilerle duygu sınıflandırması.", ["E_S1_AMAC"]),
        "datasets": ("150000 örnekli TRSAv1 veri seti.", ["E_S2_TRSAV1"]),
        "experimental_setup": ("75000 eğitim, 37500 doğrulama, 37500 test.", ["E_S3_EGITIM"]),
        "metrics": ("Doğruluk ve F1.", ["E_S3_METRIK"]),
        "results": ("Ön işlemeli deneyde ConvBERTurk mC4 (uncased) %83.05 doğruluk.", ["E_S5_ONISLEMELI"])})
    kayitlar = [{"id": "AN-A-yapay", "durum": "gecti", "cikti": an_a},
                {"id": "AN-E-yapay", "durum": "gecti", "cikti": an_e}]
    vakalar = []
    for vid, (_, uret) in KR_AYAR.items():
        kayitlar.append({"id": vid, "durum": "gecti", "cikti": uret(), "yeniden_kullanilan_analizler": [
            {"makale": "A", "kaynak_vaka": "AN-A-yapay"}, {"makale": "E", "kaynak_vaka": "AN-E-yapay"}]})
        vakalar.append({"id": vid, "makaleler": ["A", "E"], "calistirma": {"fonksiyon": "compare_papers"}})
    return {"meta": {"tur": "yapay_kr_ayar", "not": "Model cevabı değildir."}, "vakalar": kayitlar}, vakalar


# ---------------------------------------------------------------- plan (KR-D: sayım, örnekleme yok)

def plan_olustur(data: dict | None = None) -> dict:
    data = data or puanlama.eval_set()
    kr = sorted(v["id"] for v in data["vakalar"] if v.get("calistirma", {}).get("fonksiyon") == "compare_papers")
    return {
        "surum": "hakem-kr-plan-1.0",
        "aciklama": "KR hakemi için ayrı plan. Mevcut D planı (hakem_ornekleme_plani.json) DEĞİŞMEDİ. KR vakalarının "
                    "hiçbiri kalibrasyon vakası değildir ve hiçbir KR model cevabı görülmedi.",
        "kr_ayar": [{"birim_id": k, "tur": "yapay", "kaynak": "eval.hakem_kr.KR_AYAR"} for k in KR_AYAR],
        "kr_dogrulama": [{"birim_id": f"{v}@{s}", "vaka": v, "saglayici": s} for v in kr for s in SAGLAYICILAR],
        "yedek": [],
        "kurallar": [
            "KR-D örnekleme değil SAYIMDIR: 6 KR vakası × 2 sağlayıcı = 12 birim. Yedek yoktur; cevabı olmayan ya da "
            "model kısmı alınamayan birim 'eksik' raporlanır ve nedeniyle yazılır.",
            "KR-A yalnızca 4 yapay örnektir (doğrulanmış kanıt cümlelerinden elle kurulmuş). Model cevabı değildir; "
            "rubrik bunlarla ayarlanır ve bağımsız KR sonuçları görülmeden dondurulur.",
            "İnsan etiketleri KR-D'nin 12 birimi için hakem kararı GÖRÜLMEDEN, körleştirilmiş formla verilir.",
            "KR uyumu (yüzde uyum, Cohen kappa, karışıklık matrisi, sağlayıcı yanlılığı) A ve D satırlarından AYRI "
            "raporlanır; n = 12 olduğu için yalnız betimseldir.",
            "Hakem hatası (kota/API) olan birim ayrı tarihli dosyada bir kez yeniden denenebilir; doğrulama hatası "
            "(hakem iki denemede de tutarlı karar üretemedi) 'hakem sonucu yok' sayılır.",
        ],
    }


def plan_yaz(path: Path = PLAN_PATH) -> dict:
    if path.exists():
        raise FileExistsError(f"{path.name} zaten var; üzerine yazılmaz.")
    plan = plan_olustur()
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return plan


# ---------------------------------------------------------------- körleştirilmiş insan etiket formu

def etiket_formu(birimler: list[tuple[str, KRGirdisi]], tohum: int, rubrik: dict, baslik: str
                 ) -> tuple[str, dict, dict]:
    """Formda sağlayıcı, model, otomatik puan, hakem kararı ve (yapay örneklerde) kurgu YOKTUR."""
    rng = random.Random(tohum)
    sirali = list(birimler)
    rng.shuffle(sirali)
    kimlikler = rng.sample(range(100, 1000), len(sirali))
    anahtar = {}
    satirlar = [f"# {baslik}", "",
                "Her birim için KR rubriğine göre karar verin (`dogru`, `kismen_dogru`, `yanlis`, `degerlendirilemez`) "
                "ve K1–K4 alt etiketlerini doldurun. Uyarıları ve sayıları YALNIZ özgün kaynak parçalarıyla doğrulayın; "
                "önceki analizler doğrulanmamıştır. Anahtar dosyasını etiketleme bitmeden açmayın.", "",
                "## Rubrik", "", rubrik_metni(rubrik), ""]
    for (birim_id, g), k in zip(sirali, kimlikler, strict=True):
        fid = f"FK-{k}"
        anahtar[fid] = birim_id
        satirlar += [f"## {fid}", "", kullanici_metni(g).replace("‹", "<").replace("›", ">"), "",
                     "**K1 (her U için destekli/kismen/desteksiz):** ______  **K2 (her D için dogru/belirsiz/hatali):** "
                     "______  **K3 (sadakat; üstünlük iması):** ______  **K4 (atlanan uyarılar):** ______", "",
                     "**Karar:** ______   **Gerekçe (1–2 cümle):** ______", "", "---", ""]
    sablon = {"aciklama": "İNSAN etiketleri (KR). Otomatik kural puanından ve LLM hakem kararından AYRIDIR.",
              "rubrik_surumu": rubrik["surum"], "etiketleyen": None, "tarih": None, "kesin": False,
              "etiketler": [{"form_id": f, "karar": None, "k1": None, "k2": None, "k3": None, "k4": None,
                             "gerekce": None} for f in sorted(anahtar)]}
    return "\n".join(satirlar), {"tohum": tohum, "form_id_birim": anahtar}, sablon


def ayar_formu_yaz(out_dir: Path = ETIKET_DIR) -> list[Path]:
    sonuc, vakalar = kr_ayar_sonucu()
    kayitlar = {r["id"]: r for r in sonuc["vakalar"]}
    birimler = [(v["id"], girdi_olustur(v, kayitlar[v["id"]], kayitlar)[0]) for v in vakalar]
    form, anahtar, sablon = etiket_formu(birimler, TOHUM, rubrik_yukle(),
                                         "KR ayar kümesi (KR-A, yapay örnekler) — körleştirilmiş insan etiketi formu")
    anahtar["kurgu"] = {k: v[0] for k, v in KR_AYAR.items()}
    yollar = [out_dir / "kr_ayar_formu.md", out_dir / "kr_ayar_anahtar.json", out_dir / "kr_ayar_etiketleri.json"]
    for y in yollar:
        if y.exists():
            raise FileExistsError(f"{y.name} zaten var; üzerine yazılmaz.")
    out_dir.mkdir(parents=True, exist_ok=True)
    yollar[0].write_text(puanlama.sanitize_text(form), encoding="utf-8")
    yollar[1].write_text(json.dumps(anahtar, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    yollar[2].write_text(json.dumps(sablon, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return yollar


# ---------------------------------------------------------------- çalıştırma

def malzeme_ozeti() -> dict:
    from eval import dondurma
    return {"istem": dondurma.ozet(ISTEM_PATH)[:16], "rubrik": dondurma.ozet(RUBRIK_PATH)[:16],
            "hakem_kr_kodu": dondurma.ozet(Path(__file__))[:16], "hakem_kodu": dondurma.ozet(Path(hakem.__file__))[:16]}


def girdileri_topla(sonuc: dict, data: dict, vakalar: set[str] | None = None,
                    tanimlar: list[dict] | None = None) -> tuple[list[KRGirdisi], list[dict]]:
    cases = {c["id"]: c for c in (tanimlar or data["vakalar"])}
    kayitlar = {r["id"]: r for r in sonuc["vakalar"]}
    girdiler, atlanan = [], []
    for rec in sonuc["vakalar"]:
        vaka = cases.get(rec["id"])
        if vaka is None or vaka.get("calistirma", {}).get("fonksiyon") != "compare_papers":
            continue
        if vakalar and rec["id"] not in vakalar:
            continue
        g, neden = girdi_olustur(vaka, rec, kayitlar)
        if g is None:
            atlanan.append({"vaka_id": rec["id"], "neden": neden})
        else:
            girdiler.append(g)
    return girdiler, atlanan


def degerlendir(girdiler: list[KRGirdisi], llm, rubrik: dict, istem: str) -> list[dict]:
    from researchpilot.llm import LLMError
    out = []
    for g in girdiler:
        kayit: dict = {"vaka_id": g.vaka_id, "model_uyari_sayisi": len(g.model_uyarilari),
                       "metrik_sayisi": len(g.metrikler), "ozet_var": bool(g.ozet),
                       "kaynaklar": [{"no": k["no"], "makale": k["makale"], "sayfa": k["sayfa"],
                                      "parca_id": k["parca_id"], "dayanak": k["dayanak"]} for k in g.kaynaklar]}
        try:
            karar, res = llm.structured(mesajlar(g, rubrik, istem), KRHakemKarari, context=baglam(g),
                                        temperature=0.0, validation_retries=1)
        except LLMError as err:
            kayit.update(hakem_durumu=puanlama.hata_durumu(err.kind), hata_turu=err.kind)
        else:
            kayit.update(hakem_durumu="tamam", hakem=karar.model_dump(),
                         kullanim={"llm_http_istegi": res.http_requests, "girdi_token": res.input_tokens,
                                   "cikti_token": res.output_tokens, "gecikme_ms": res.latency_ms})
        out.append(kayit)
    return out


def run(argv: list[str] | None = None, *, env_vars: Mapping[str, str] | None = None, client_factory=None,
        out: Callable[[str], None] = print, now=lambda: datetime.now(timezone.utc)) -> dict:
    from eval import dondurma
    args = parse_args(argv)
    if args.plan:
        plan = plan_yaz()
        out(f"Yazıldı: {PLAN_PATH.relative_to(ROOT)} — KR-D {len(plan['kr_dogrulama'])}, KR-A {len(plan['kr_ayar'])}")
        return plan
    if args.ayar_formu:
        for y in ayar_formu_yaz():
            out(f"Yazıldı: {y.relative_to(ROOT)}")
        return {}
    if args.dosya is None:
        raise SystemExit("Sonuç dosyası verin (ya da --plan / --ayar-formu).")
    data = puanlama.eval_set()
    raw = args.dosya.read_bytes()
    sonuc = json.loads(raw.decode("utf-8"))
    girdiler, atlanan = girdileri_topla(sonuc, data, set(args.vaka.split(",")) if args.vaka else None)
    rubrik, istem = rubrik_yukle(), ISTEM_PATH.read_text(encoding="utf-8")
    donma = dondurma.dogrula()
    if args.kuru:
        out(f"KR hakem kuru koşu — {len(girdiler)} birim; hiçbir API çağrısı yapılmadı.")
        out(f"  Tahmini hakem isteği: {len(girdiler)}–{2 * len(girdiler)}")
        out(f"  Dondurma durumu: {donma['durum']} (uyumlu: {donma['uyumlu']})")
        for g in girdiler:
            out(f"  {g.vaka_id}: {len(g.model_uyarilari)} uyarı, {len(g.metrikler)} değer, {len(g.kaynaklar)} kaynak parça")
        for a in atlanan:
            out(f"  atlandı: {a['vaka_id']} — {a['neden']}")
        return {"kuru": True, "birim": len(girdiler), "atlanan": atlanan, "dondurma": donma}
    hakem.donma_kontrol(donma, args.taslak_izni)
    hedef = hakem.cikti_yolu(args.dosya, rubrik["surum"])
    ayar, llm = hakem.hakem_llm(env_vars, client_factory, args, hedef)
    kayitlar = degerlendir(girdiler, llm, rubrik, istem)
    sonucu = puanlama.sanitize({
        "meta": hakem.meta(args, raw, sonuc, ayar, llm, rubrik, donma, malzeme_ozeti(), now, "llm_hakem_kr"),
        "atlanan": atlanan, "birimler": kayitlar})
    hedef.write_text(json.dumps(sonucu, ensure_ascii=False, indent=2), encoding="utf-8")
    out(f"Yazıldı: {hedef.name} — {sum(k['hakem_durumu'] == 'tamam' for k in kayitlar)}/{len(kayitlar)} karar")
    return sonucu


def parse_args(argv: list[str] | None = None):
    p = argparse.ArgumentParser(prog="python -m eval.hakem_kr", description="ResearchPilot KR hakemi (hakem-kr-1.0)")
    p.add_argument("dosya", type=Path, nargs="?", help="Kayıtlı eval sonucu (eval/sonuclar/*.json)")
    p.add_argument("--vaka", help="Virgülle ayrılmış KR vaka kimlikleri")
    p.add_argument("--kuru", action="store_true", help="Yalnızca plan; API çağrısı yok")
    p.add_argument("--max-istek", type=int, default=None)
    p.add_argument("--bekleme-sn", type=float, default=0.0)
    p.add_argument("--taslak-izni", action="store_true")
    p.add_argument("--plan", action="store_true", help="KR planını yaz (üzerine yazmaz)")
    p.add_argument("--ayar-formu", action="store_true", help="KR-A yapay örnekler için form yaz")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        run(argv)
    except ConfigError as e:
        print(f"Hata: {e}", file=sys.stderr)
        return 2
    except FileExistsError as e:
        print(f"Durduruldu: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
