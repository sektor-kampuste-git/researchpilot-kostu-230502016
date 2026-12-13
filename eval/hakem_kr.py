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
    python -m eval.hakem_kr <sonuc.json> --max-istek 12 --bekleme-sn 13 [--taslak-izni]   # KR-D (gerçek sonuç)
    python -m eval.hakem_kr --kr-ayar [--kaynak-secimi ks-1.1] --taslak-izni   # KR-A yapay örnekler (ana: ks-1.0)
    python -m eval.hakem_kr --kr-ayar --vaka KRA1 --max-istek 2 --taslak-izni --teknik-dogrulama \
        --cikti-dizini eval/sonuclar/dogrulama                                 # teknik doğrulama (rapora girmez)
    python -m eval.hakem_kr <sonuc.json> --max-istek 18 --bekleme-sn 13 --devam  # yarıda kalan koşuyu tamamla

Kaynak seçimi sürümü (EVAL_PLAN §16.17–16.18): KR-D koşusu manifestteki sürümle (ks-1.1) yapılmadıkça nihai
sayılmaz; KR-A istisnası (ana ks-1.0, duyarlılık ks-1.1) YALNIZ `--kr-ayar` ile, koddaki yapay örneklerden ve
kesinleşmiş KR-A formu/anahtarıyla birebir doğrulandıktan sonra uygulanır. Dosyadan okunan sonuç her zaman KR-D'dir.
    python -m eval.hakem_kr --plan            # eval/kalibrasyon/hakem_kr_plani.json (üzerine yazmaz)
    python -m eval.hakem_kr --ayar-formu      # KR ayar (yapay) örnekleri için körleştirilmiş form
"""
from __future__ import annotations

import argparse
import json
import random
import re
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
SONUC_DIR = ROOT / "eval" / "sonuclar"
KR_AYAR_KAYNAK_ADI = "kr_ayar.json"      # --kr-ayar koşusunun (bellekteki yapay örnekler) çıktı adı kökü
TOHUM = 20261213
SAGLAYICILAR = ("gemini", "groq")
# compare.py: modele makale başına sonuç+metrik alanlarında atıf yapılan ilk 2 parça gider (MAX_PASSAGES_PER_PAPER)
MODEL_PARCA_SAYISI = 2
MAX_KAYNAK_MAKALE = 8
ANALIZ_ALANLARI = ("objective", "methodology", "datasets", "experimental_setup", "metrics", "results",
                   "contributions", "limitations")                       # tablo satırları (COMPARISON_DIMENSIONS)
KAYNAK_ALAN_SIRASI = ("results", "metrics", "datasets", "experimental_setup", "objective", "methodology")
UYARI_TURLERI = ("veri seti", "metrik", "deney düzeni", "görev/alan", "ölçek/birim")

# Kaynak seçimi sürümü (EVAL_PLAN §16.16). ks-1.0: E4a davranışı (KR-A formu ve kesinleşmiş KR-A etiketleri bununla
# verildi; KR-A ana uyumu bununla hesaplanır). ks-1.1 = ks-1.0 listesi AYNEN + sonda, sayısal değerin geçtiği tablo
# parçaları (ve gerekirse başlık komşusu). KR-D ve nihai koşular ks-1.1 ile yapılır. Seçim YALNIZ karşılaştırma
# çıktısına (değer, metrik, koşul) ve derlem parçalarına dayanır; eval setindeki doğru cevap bilgisi kullanılmaz.
KS_10, KS_11 = "ks-1.0", "ks-1.1"
KAYNAK_SECIMI_SURUMLERI = (KS_10, KS_11)
KAYNAK_SECIMI_SURUMU = KS_11            # nihai (KR-D) koşuların ve dondurma manifestinin sürümü
KR_AYAR_KAYNAK_SECIMI = KS_10           # KR-A yapay örneklerinin formu ve ana uyumu
EK_PARCA_MAKALE = 2                     # ks-1.1: makale başına en fazla ek parça (tablo + başlık komşusu birlikte)
TABLO_MIN_SAYI = 6                      # bir parçayı "tablo" saymak için en az ondalıklı sayı
METRIK_ES_ANLAMLI = {"doğruluk": ("doğruluk", "accuracy", "başarım"), "accuracy": ("doğruluk", "accuracy", "başarım"),
                     "f1": ("f1",), "kesinlik": ("kesinlik", "precision"), "precision": ("kesinlik", "precision"),
                     "duyarlılık": ("duyarlılık", "recall"), "recall": ("duyarlılık", "recall")}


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
    derlem = {kod: tuple(chunk_document(by_file[info["dosya"]], calistir.CHUNK_CHARS, calistir.CHUNK_OVERLAP))
              for kod, info in data["derlem"].items()}
    derlem_dogrula(derlem)
    return derlem


def derlem_dogrula(derlem: Mapping[str, tuple]) -> None:
    """Parça kimliği = `doc-<PDF SHA-256 ilk 12>:p<sayfa>:c<i>`; farklı makale kodları aynı belge kimliğini (bayt bayt
    aynı PDF) paylaşırsa makaleler arası parça kimliği çakışır → ValueError (derlem hatası, sessizce geçilmez)."""
    sahip: dict[str, str] = {}
    for kod, parcalar in derlem.items():
        for d in {c.doc_id for c in parcalar}:
            if d in sahip and sahip[d] != kod:
                raise ValueError(f"Derlem hatası: {sahip[d]} ve {kod} aynı belge kimliğini ({d}) paylaşıyor.")
            sahip[d] = kod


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
    kaynak_secimi: str = KS_10


def analiz_kaydi(kayit: dict, kayitlar: Mapping[str, dict], kod: str) -> dict | None:
    """KR'nin kullandığı analiz: aynı sonuç dosyasında yeniden kullanılan AN kaydı ya da KR içinde üretilen analiz."""
    yeni = (kayit.get("yeni_analiz_ciktilari") or {}).get(kod)
    if yeni:
        return yeni
    for r in kayit.get("yeniden_kullanilan_analizler", []):
        if r["makale"] == kod and r.get("kaynak_vaka") in kayitlar:
            return (kayitlar[r["kaynak_vaka"]].get("cikti") or {}) or None
    return None


def _kucuk(s: object) -> str:
    """Türkçe uyumlu küçük harf (İ→i, I→ı)."""
    return str(s or "").replace("İ", "i").replace("I", "ı").lower()


def _bosluksuz(s: object) -> str:
    """Küçük harf + boşlukları TEK boşluğa indirger (boşluk silinmez: "Model Acc" içinde "modela" aranmamalı).
    Kelime sınırları korunur; eşleşme ` metin ` içinde ` aranan ` olarak yapılır (bkz. _icinde)."""
    return " " + re.sub(r"\s+", " ", _kucuk(s)).strip() + " "


def _icinde(aranan: object, metin_norm: str) -> bool:
    """Aranan ifade metinde tam kelime(ler) olarak geçiyor mu (noktalama sınır sayılır)."""
    a = re.sub(r"\s+", " ", _kucuk(aranan)).strip()
    return bool(a) and re.search(rf"(?<!\w){re.escape(a)}(?!\w)", metin_norm) is not None


# Ondalıklı sayı; baştaki sıfır yazılmayabilir (".83" — B makalesi Table 4). Harf/rakamdan sonra gelen nokta
# (ör. "s.5") sayı sayılmaz.
_ONDALIK = re.compile(r"(?<![\w.,])\d*[.,]\d+(?![\d]|[.,]\d)")
_TABLO_ADI = re.compile(r"\b(tablo|table)\s*\d", re.IGNORECASE)


def deger_deseni(deger: object) -> re.Pattern | None:
    """Sayısal değerin metindeki deseni (sayı sınırlarıyla). Ondalıklı değer: nokta/virgül eşdeğer
    ("83.05" ↔ "83,05"), "183.05" ya da "83.051" içinde eşleşmez; "0.75" baştaki sıfırı yazılmamış ".75" ile de
    eşleşir (yazım farkı, ölçek dönüşümü değil). Ondalıksız değer yanlış pozitif riski yüksek olduğu için yalnız
    yüzde işaretine bitişikse eşleşir ("67%", "67 (%)", "%67"). Ölçek dönüşümü (67 ↔ 0.669) yok."""
    s = str(deger if deger is not None else "").strip().replace(" ", "").rstrip("%")
    m = re.fullmatch(r"(\d*)(?:[.,](\d+))?", s)
    if not m or not s or s[0] in ".,":
        return None
    tam, ond = m.groups()
    if ond is not None:
        bas = "0?" if tam == "0" else tam
        return re.compile(rf"(?<![\d.,]){bas}[.,]{ond}(?![\d]|[.,]\d)")
    return re.compile(rf"(?<![\d.,])(?:%\s?{tam}(?![\d]|[.,]\d)|{tam}\s?\(?%)")


def tablo_mu(metin: str) -> bool:
    """Parça tablo gövdesi içeriyor mu: en az TABLO_MIN_SAYI ondalıklı sayı."""
    return len(_ONDALIK.findall(metin)) >= TABLO_MIN_SAYI


def _metrik_adlari(metrik: object) -> tuple[str, ...]:
    m = _kucuk(metrik).strip()
    return METRIK_ES_ANLAMLI.get(m, (m,)) if m else ()


def _kosul_parcalari(kosul: object) -> list[str]:
    return [p for p in (_kucuk(x).strip() for x in re.split(r"[,;]", str(kosul or ""))) if len(p) >= 3]


def deger_parcalari(parcalar, metrik_degeri: Mapping) -> tuple[list, str]:
    """ks-1.1: sayısal değerin geçtiği TABLO parçası (en fazla 1) ve seçim notu. YALNIZ karşılaştırma çıktısındaki
    değer, metrik ve koşul ile derlem parçaları kullanılır (eval setindeki doğru cevap bilgisi kullanılmaz).
    İlgi puanı = koşul parçalarından (ör. model adı, "ön işlemeli") parçada geçenlerin sayısı + metrik adı geçiyorsa 1.
    Puanı 0 olan aday seçilmez; en yüksek puanı paylaşan birden çok aday varsa (aynı değer farklı tablolarda/
    metriklerde) hiçbiri seçilmez — ilgisiz parça göstermektense eklememek tercih edilir."""
    desen = deger_deseni(metrik_degeri.get("deger"))
    if desen is None:
        return [], "değer sayı değil"
    adaylar = [c for c in parcalar if desen.search(c.text) and tablo_mu(c.text)]
    if not adaylar:
        return [], "değer hiçbir tablo parçasında yok"
    kosul, adlar = _kosul_parcalari(metrik_degeri.get("kosul")), _metrik_adlari(metrik_degeri.get("metrik"))

    def puan(c) -> int:
        t = _bosluksuz(c.text)
        return sum(_icinde(k, t) for k in kosul) + int(any(_icinde(a, t) for a in adlar))

    sirali = sorted(((puan(c), i, c) for i, c in enumerate(adaylar)), key=lambda x: (-x[0], x[1]))
    if sirali[0][0] == 0:
        return [], "tablo parçası koşul/metrikle ilişkilendirilemedi"
    if len(sirali) > 1 and sirali[1][0] == sirali[0][0]:
        return [], f"belirsiz: {len(adaylar)} tablo parçası eşit ilgide"
    return [sirali[0][2]], "seçildi"


def baslik_komsusu(parcalar, parca, metrik: object):
    """Seçilen tablo parçası ne metrik adını ne de 'Tablo/Table N' içeriyorsa (başlık önceki parçada kalmış olabilir),
    aynı sayfadaki bir önceki parça; aksi hâlde None."""
    t = _bosluksuz(parca.text)
    if any(_icinde(a, t) for a in _metrik_adlari(metrik)) or _TABLO_ADI.search(parca.text):
        return None
    sira = [c.chunk_id for c in parcalar]
    i = sira.index(parca.chunk_id)
    onceki = parcalar[i - 1] if i > 0 else None
    return onceki if onceki is not None and onceki.page == parca.page else None


def tablo_ekleri(makaleler: list[str], metrikler: list[dict], derlem: Mapping[str, tuple],
                 secili: set[tuple[str, str]], baslangic_no: int) -> list[dict]:
    """ks-1.1 ekleri: ks-1.0 listesinin SONUNA, makale sırasıyla. Sınırlar (makale başına toplam EK_PARCA_MAKALE):
    1. geçiş: her D için en fazla 1 tablo parçası (D sırasıyla); 2. geçiş: kalan payla, seçilen tablo parçalarının
    başlık komşuları. Böylece başlık komşusu hiçbir zaman başka bir değerin tablo parçasının yerini almaz. Zaten
    seçili (ks-1.0 ya da önceki ek) parça yeniden eklenmez ve paydan düşmez. Seçili parçalar (makale, parça kimliği)
    çiftiyle izlenir (ks-1.0'daki makale başına yineleme denetimiyle aynı anlam)."""
    out: list[dict] = []
    secili = set(secili)
    for kod in makaleler:
        parcalar = derlem[kod]
        ekler: list[tuple] = []
        tablolar: list[tuple] = []
        for m in metrikler:
            if m["makale"] != kod or len(ekler) >= EK_PARCA_MAKALE:
                continue
            bulunan, _ = deger_parcalari(parcalar, m)
            for c in bulunan:
                if (kod, c.chunk_id) not in secili:
                    ekler.append((c, f"sayısal değer D{m['no']}: tablo"))
                    secili.add((kod, c.chunk_id))
                tablolar.append((c, m))
        for c, m in tablolar:
            if len(ekler) >= EK_PARCA_MAKALE:
                break
            k = baslik_komsusu(parcalar, c, m.get("metrik"))
            if k is not None and (kod, k.chunk_id) not in secili:
                ekler.append((k, f"sayısal değer D{m['no']}: tablo başlığı komşusu"))
                secili.add((kod, k.chunk_id))
        for c, neden in ekler:
            out.append({"no": baslangic_no + len(out), "makale": kod, "sayfa": c.page, "metin": c.text,
                        "parca_id": c.chunk_id, "modelin_gordugu": False, "dayanak": neden})
    return out


def kaynaklari_kur(makaleler: list[str], analizler: Mapping[str, dict], metrikler: list[dict],
                   derlem: Mapping[str, tuple], kaynak_secimi: str = KS_10) -> list[dict]:
    """ks-1.0 — makale başına en fazla MAX_KAYNAK_MAKALE özgün parça, şu sırayla:
    1) karşılaştırma modelinin gördüğü parçalar (sonuç, sonra metrik alanında atıf yapılan ilk 2 parça — compare.py);
    2) sayısal değer alıntılarının geçtiği parçalar; 3) diğer analiz alanlarının atıf yaptığı parçalar.
    ks-1.1 — ks-1.0 listesi AYNEN (numaralar aynı) + sonda `tablo_ekleri` (makale başına ≤ EK_PARCA_MAKALE)."""
    if kaynak_secimi not in KAYNAK_SECIMI_SURUMLERI:
        raise ValueError(f"kaynak seçimi {KAYNAK_SECIMI_SURUMLERI} içinden olmalı: {kaynak_secimi!r}")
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
    if kaynak_secimi == KS_11:
        out += tablo_ekleri(makaleler, metrikler, derlem, {(k["makale"], k["parca_id"]) for k in out}, len(out) + 1)
    return out


def varsayilan_kaynak_secimi(kr_ayar: bool) -> str:
    """KR-A yapay örnekleri (yalnız `--kr-ayar` yolu) ks-1.0; diğer her şey (KR-D) ks-1.1. Sonuç dosyasının
    içeriğine (ör. meta.tur) BAKILMAZ: dosyadaki bir alan KR-A istisnasını açamaz."""
    return KR_AYAR_KAYNAK_SECIMI if kr_ayar else KAYNAK_SECIMI_SURUMU


def kosu_amaci(kr_ayar: bool, ks: str) -> str:
    """Raporda ayrı satır: KR-A ana (ks-1.0) / KR-A duyarlılık (ks-1.1) / KR-D."""
    if not kr_ayar:
        return "kr_d"
    return "kr_a_ana" if ks == KR_AYAR_KAYNAK_SECIMI else "kr_a_duyarlilik"


def girdi_olustur(vaka: dict, kayit: dict, kayitlar: Mapping[str, dict],
                  derlem: Mapping[str, tuple] | None = None, kaynak_secimi: str = KAYNAK_SECIMI_SURUMU
                  ) -> tuple[KRGirdisi | None, str | None]:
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
    kaynaklar = kaynaklari_kur(makaleler, analizler, metrikler, derlem or derlem_parcalari(), kaynak_secimi)
    model_u = [u for u in cikti.get("uyarilar", []) if u.get("kaynak") == "model"]
    return KRGirdisi(
        vaka_id=vaka["id"], makaleler=tuple(makaleler),
        model_uyarilari=tuple({"no": i, "tur": u["tur"], "metin": u["metin"], "makaleler": list(u["makaleler"])}
                              for i, u in enumerate(model_u, 1)),
        kural_uyarilari=tuple(u for u in cikti.get("uyarilar", []) if u.get("kaynak") != "model"),
        metrikler=tuple(metrikler), ozet=cikti.get("ozet"),
        analizler={k: [{"alan": f, "durum": a["alanlar"][f]["durum"], "deger": a["alanlar"][f]["deger"]}
                       for f in ANALIZ_ALANLARI if f in a.get("alanlar", {})] for k, a in analizler.items()},
        kaynaklar=tuple(kaynaklar), kucultulmus=bool(cikti.get("kucultulmus")), kaynak_secimi=kaynak_secimi,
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


def kr_ayar_formu_uret() -> tuple[str, dict, dict]:
    """KR-A formu, anahtarı ve boş şablon (ks-1.0 kaynaklarıyla); dosyaya yazmaz."""
    sonuc, vakalar = kr_ayar_sonucu()
    kayitlar = {r["id"]: r for r in sonuc["vakalar"]}
    birimler = [(v["id"], girdi_olustur(v, kayitlar[v["id"]], kayitlar, kaynak_secimi=KR_AYAR_KAYNAK_SECIMI)[0])
                for v in vakalar]
    form, anahtar, sablon = etiket_formu(birimler, TOHUM, rubrik_yukle(),
                                         "KR ayar kümesi (KR-A, yapay örnekler) — körleştirilmiş insan etiketi formu")
    anahtar["kurgu"] = {k: v[0] for k, v in KR_AYAR.items()}
    return form, anahtar, sablon


def kr_ayar_dogrula(etiket_dir: Path = ETIKET_DIR) -> None:
    """KR-A istisnasının ön koşulu: koddaki yapay örneklerden ks-1.0 ile üretilen form ve anahtar, kesinleşmiş
    diskteki `kr_ayar_formu.md` ve `kr_ayar_anahtar.json` ile birebir aynı olmalı (etiketler bu girdiye verildi).
    Değilse SystemExit: yapay örnekler, kaynak seçimi ya da form değişmiştir; KR-A koşusu yapılmaz."""
    form, anahtar, _ = kr_ayar_formu_uret()
    f_yol, a_yol = etiket_dir / "kr_ayar_formu.md", etiket_dir / "kr_ayar_anahtar.json"
    if not (f_yol.exists() and a_yol.exists()):
        raise SystemExit("Durduruldu: kesinleşmiş KR-A formu/anahtarı yok; KR-A koşusu doğrulanamaz.")
    disk_form = f_yol.read_text(encoding="utf-8").replace("\r\n", "\n")
    if puanlama.sanitize_text(form) != disk_form or json.loads(a_yol.read_text(encoding="utf-8")) != anahtar:
        raise SystemExit("Durduruldu: yapay KR-A örnekleri kesinleşmiş KR-A formu/anahtarıyla birebir eşleşmiyor; "
                         "KR-A istisnası uygulanmaz.")


def ayar_formu_yaz(out_dir: Path = ETIKET_DIR) -> list[Path]:
    form, anahtar, sablon = kr_ayar_formu_uret()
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
                    tanimlar: list[dict] | None = None, kaynak_secimi: str | None = None
                    ) -> tuple[list[KRGirdisi], list[dict]]:
    """kaynak_secimi verilmezse KAYNAK_SECIMI_SURUMU (ks-1.1, KR-D). KR-A çağıranlar ks-1.0'ı açıkça verir. KR-D insan
    formu ve KR-D hakem koşusu bu fonksiyondan aynı sürümle geçtiği için aynı kaynak parçalarını görür."""
    kaynak_secimi = kaynak_secimi or KAYNAK_SECIMI_SURUMU
    cases = {c["id"]: c for c in (tanimlar or data["vakalar"])}
    kayitlar = {r["id"]: r for r in sonuc["vakalar"]}
    girdiler, atlanan = [], []
    for rec in sonuc["vakalar"]:
        vaka = cases.get(rec["id"])
        if vaka is None or vaka.get("calistirma", {}).get("fonksiyon") != "compare_papers":
            continue
        if vakalar and rec["id"] not in vakalar:
            continue
        g, neden = girdi_olustur(vaka, rec, kayitlar, kaynak_secimi=kaynak_secimi)
        if g is None:
            atlanan.append({"vaka_id": rec["id"], "neden": neden})
        else:
            girdiler.append(g)
    return girdiler, atlanan


def degerlendir(girdiler: list[KRGirdisi], llm, rubrik: dict, istem: str) -> list[dict]:
    from researchpilot.llm import LLMError
    out = []
    for g in girdiler:
        kayit: dict = {"vaka_id": g.vaka_id, "kaynak_secimi": g.kaynak_secimi,
                       "model_uyari_sayisi": len(g.model_uyarilari),
                       "metrik_sayisi": len(g.metrikler), "ozet_var": bool(g.ozet),
                       "kaynaklar": [{"no": k["no"], "makale": k["makale"], "sayfa": k["sayfa"],
                                      "parca_id": k["parca_id"], "dayanak": k["dayanak"]} for k in g.kaynaklar]}
        try:
            karar, res = llm.structured(mesajlar(g, rubrik, istem), KRHakemKarari, context=baglam(g),
                                        temperature=hakem.HAKEM_SICAKLIK, validation_retries=hakem.HAKEM_DUZELTME)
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
    if args.kr_ayar and args.dosya is not None:
        raise SystemExit("--kr-ayar ile sonuç dosyası verilmez (yapay örnekler koddan kurulur).")
    if not args.kr_ayar and args.dosya is None:
        raise SystemExit("Sonuç dosyası verin (ya da --kr-ayar / --plan / --ayar-formu).")
    hakem.cikti_secenekleri_denetle(args, SONUC_DIR if args.kr_ayar else args.dosya.parent)
    data = puanlama.eval_set()
    if args.kr_ayar:
        kr_ayar_dogrula()
        sonuc, tanimlar = kr_ayar_sonucu()
        raw = json.dumps(sonuc, ensure_ascii=False, sort_keys=True).encode("utf-8")
        kaynak_yolu = SONUC_DIR / KR_AYAR_KAYNAK_ADI
    else:
        raw = args.dosya.read_bytes()
        sonuc, tanimlar, kaynak_yolu = json.loads(raw.decode("utf-8")), None, args.dosya
        if (sonuc.get("meta") or {}).get("tur") == "yapay_kr_ayar":
            raise SystemExit("Durduruldu: yapay KR-A kayıtları dosyadan değerlendirilmez; --kr-ayar kullanın.")
    ks = args.kaynak_secimi or varsayilan_kaynak_secimi(args.kr_ayar)
    amac = kosu_amaci(args.kr_ayar, ks)
    girdiler, atlanan = girdileri_topla(sonuc, data, set(args.vaka.split(",")) if args.vaka else None,
                                        tanimlar=tanimlar, kaynak_secimi=ks)
    rubrik, istem = rubrik_yukle(), ISTEM_PATH.read_text(encoding="utf-8")
    donma = dondurma.dogrula()
    if args.kuru:
        out(f"KR hakem kuru koşu — {len(girdiler)} birim; kaynak seçimi {ks} ({amac}); hiçbir API çağrısı yapılmadı.")
        out(f"  Tahmini hakem isteği: {len(girdiler)}–{2 * len(girdiler)}")
        out(f"  Dondurma durumu: {donma['durum']} (uyumlu: {donma['uyumlu']})")
        for g in girdiler:
            out(f"  {g.vaka_id}: {len(g.model_uyarilari)} uyarı, {len(g.metrikler)} değer, {len(g.kaynaklar)} kaynak parça")
        for a in atlanan:
            out(f"  atlandı: {a['vaka_id']} — {a['neden']}")
        return {"kuru": True, "birim": len(girdiler), "atlanan": atlanan, "dondurma": donma, "kaynak_secimi": ks,
                "amac": amac, "surum_uyumu": surum_uyumu(donma, ks, args.kr_ayar)}
    hakem.donma_kontrol(donma, args.taslak_izni)
    uyum = surum_kontrol(donma, ks, args.kr_ayar, args.taslak_izni)
    hedef = hakem.cikti_hedefi(kaynak_yolu, rubrik["surum"], ek=ks, cikti_dizini=args.cikti_dizini,
                               teknik=args.teknik_dogrulama)
    ayar, llm = hakem.hakem_llm(env_vars, client_factory, args, hedef)
    yapi = hakem.yapilandirma_ozeti(ayar)
    yapi_uyum = hakem.yapilandirma_kontrol(donma, yapi, args.taslak_izni)
    taslak = (not (donma["durum"] == "dondu" and donma["uyumlu"]) or not uyum or not yapi_uyum
              or args.teknik_dogrulama)
    malzeme = malzeme_ozeti()
    imza = hakem.devam_imzasi(raw, rubrik["surum"], malzeme, yapi, taslak, args.teknik_dogrulama,
                              [g.vaka_id for g in girdiler], ek={"kaynak_secimi": ks, "amac": amac})
    onceki = hakem.devam_oku(hedef, imza) if args.devam else None
    hazir = hakem.tamamlanmis(onceki)
    kalan = [g for g in girdiler if g.vaka_id not in hazir]
    if onceki and not kalan:
        out(f"{hedef.name}: tamamlanacak birim yok; istek gönderilmedi, dosya değişmedi.")
        return onceki
    yeni = {k["vaka_id"]: k for k in degerlendir(kalan, llm, rubrik, istem)}
    kayitlar = [hazir.get(g.vaka_id) or yeni[g.vaka_id] for g in girdiler]
    meta_args = argparse.Namespace(**{**vars(args), "dosya": kaynak_yolu})
    meta = hakem.meta(meta_args, raw, sonuc, ayar, llm, rubrik, donma, malzeme, now, "llm_hakem_kr")
    meta.update(kaynak_secimi=ks, amac=amac, kaynak_secimi_surum_uyumu=uyum)
    meta = hakem.cerceve_meta(meta, yapi, yapi_uyum, taslak, args.teknik_dogrulama, imza)
    if args.kr_ayar:
        meta["kaynak_dosya"] = "kr_ayar_sonucu() — koddaki yapay KR-A örnekleri (form/anahtar ile doğrulandı)"
    if onceki:
        meta = hakem.devam_meta(onceki["meta"], meta, [{"vaka_id": g.vaka_id,
                                                        "onceki_durum": hakem._onceki_durum(onceki, g.vaka_id)}
                                                       for g in kalan])
    sonucu = puanlama.sanitize({"meta": meta, "atlanan": atlanan, "birimler": kayitlar})
    yedek = hakem.sonucu_yaz(hedef, sonucu, devam=onceki is not None)
    out(f"Yazıldı: {hedef.name} — {sum(k['hakem_durumu'] == 'tamam' for k in kayitlar)}/{len(kayitlar)} karar"
        + (f" (devam; önceki sürüm: {yedek.name})" if yedek else ""))
    return sonucu


def surum_uyumu(donma: Mapping, ks: str, kr_ayar: bool) -> bool:
    """KR-D: kullanılan sürüm, dondurma manifestindeki sürümle aynı mı (manifest yoksa False). KR-A (`--kr-ayar`,
    doğrulanmış yapay örnekler): ana (ks-1.0) ve duyarlılık (ks-1.1) koşuları istisnadır → True."""
    if kr_ayar:
        return True
    return donma.get("kaynak_secimi_surumu") is not None and ks == donma.get("kaynak_secimi_surumu")


def surum_kontrol(donma: Mapping, ks: str, kr_ayar: bool, taslak_izni: bool) -> bool:
    """Manifestle uyuşmayan KR-D koşusu nihai kaydedilemez: taslak izni yoksa durur, varsa taslak işaretlenir."""
    uyum = surum_uyumu(donma, ks, kr_ayar)
    if not uyum and not taslak_izni:
        raise SystemExit(f"Durduruldu: KR-D kaynak seçimi {ks}, dondurma manifestindeki sürümle "
                         f"({donma.get('kaynak_secimi_surumu')}) uyuşmuyor. Taslak koşu için --taslak-izni verin.")
    return uyum


def parse_args(argv: list[str] | None = None):
    p = argparse.ArgumentParser(prog="python -m eval.hakem_kr", description="ResearchPilot KR hakemi (hakem-kr-1.0)")
    p.add_argument("dosya", type=Path, nargs="?", help="Kayıtlı eval sonucu (eval/sonuclar/*.json)")
    p.add_argument("--vaka", help="Virgülle ayrılmış KR vaka kimlikleri")
    p.add_argument("--kuru", action="store_true", help="Yalnızca plan; API çağrısı yok")
    p.add_argument("--max-istek", type=int, default=None)
    p.add_argument("--bekleme-sn", type=float, default=0.0)
    p.add_argument("--taslak-izni", action="store_true")
    p.add_argument("--kaynak-secimi", choices=KAYNAK_SECIMI_SURUMLERI, default=None,
                   help="Kaynak parçalarının seçim sürümü (varsayılan: --kr-ayar ks-1.0, KR-D ks-1.1)")
    p.add_argument("--kr-ayar", action="store_true",
                   help="KR-A yapay örneklerini (koddan, kesin form/anahtarla doğrulanarak) değerlendir")
    hakem.cikti_secenekleri_ekle(p)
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
