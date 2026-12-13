"""LLM hakem (LLM-as-judge) — E4a (EVAL_PLAN §8, §16).

Ne yapar: kayıtlı bir eval sonucundaki model cevabını, YALNIZCA cevapla birlikte gösterilen numaralı atıf
alıntılarına göre genel sadakat rubriğiyle (`hakem_rubrigi_v1.json`) değerlendirir.

İlkeler:
- **Üç puan ayrı alanlarda:** otomatik kural puanı (`durum`, puanlama.py), insan etiketi (eval/etiketler/) ve LLM
  hakem kararı (`hakem`) birbirini asla değiştirmez. Hakem sonucu ayrı dosyaya yazılır: `<kaynak>_hakem_<sürüm>.json`.
- **Üretimden bağımsız yapılandırma:** HAKEM_BASE_URL, HAKEM_API_KEY, HAKEM_MODEL zorunludur; LLM_* değerlerine
  düşülmez (üretim modeli hakem olarak sessizce kullanılmasın). Hakem ile değerlendirilen cevabı üreten model aynıysa
  sonuç dosyasında işaretlenir.
- **Körleştirme:** hakeme sağlayıcı/model adı, otomatik puan ve beklenen (altın) cevap gönderilmez.
- **Güvenlik:** cevap ve alıntılar veri bloklarında gönderilir; '<' ve '>' etkisizleştirilir (belge içi talimat
  hakemi yönlendiremesin). Sonuç dosyası temizleyiciden geçer; anahtar ve istem metni yazılmaz.
- **Kota:** SDK yeniden denemesi 0; ilk 429'da durur; `--max-istek` ve `--bekleme-sn` (koşucuyla aynı EvalLLM).
- **Dondurma:** nihai hakem koşusu yalnızca dondurulmuş ve SHA-256'sı doğrulanmış malzemeyle yapılır
  (`eval/dondurma.py`); taslak koşu için `--taslak-izni` gerekir ve sonuç dosyasında "taslak" yazar.

- **Teknik doğrulama** (`--teknik-dogrulama`, yalnız `--cikti-dizini` ile ve sonuç klasöründen ayrı bir klasöre):
  çıktı `_teknik-dogrulama` ekli, her zaman taslak; kalibrasyon ve nihai raporlara alınmaz (`uyum.rapor_girdisi`).
- **Yarıda kalan koşu** (`--devam`): yalnız aynı kaynak/rubrik/malzeme/hakem ayarı/taslak durumu/birim kümesiyle;
  tamamlanmış birimler (`tamam`, `dogrulama_hatasi`) yeniden istenmez; önceki dosya önce `.yedek-<n>.json` olarak
  korunur, sonra birleşik sonuç atomik olarak yazılır (EVAL_PLAN §16.19).
- **Yapılandırma dondurma:** değerlendirmeyi etkileyen gizli olmayan hakem ayarları (`yapilandirma_ozeti`) dondurma
  manifestinde; uyuşmayan koşu nihai olamaz. API anahtarı ve tam URL hiçbir yere yazılmaz.

Kullanım:
    python -m eval.hakem eval/sonuclar/2026-12-12_gemini.json --kuru
    python -m eval.hakem <sonuc.json> --vaka SC01,SC02 --max-istek 4 --bekleme-sn 13 --taslak-izni
    python -m eval.hakem <sonuc.json> --vaka ZR09 --max-istek 2 --taslak-izni --teknik-dogrulama \
        --cikti-dizini eval/sonuclar/dogrulama
    python -m eval.hakem <sonuc.json> --max-istek 18 --bekleme-sn 13 --devam   # ertesi gün kalan birimler
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, ValidationInfo, model_validator

from eval import puanlama
from researchpilot.config import ConfigError, ProviderConfig, _effort, _float, _get, _int

ROOT = Path(__file__).resolve().parent.parent
RUBRIK_PATH = ROOT / "eval" / "hakem_rubrigi_v1.json"
ISTEM_PATH = ROOT / "eval" / "hakem_istemi_v1.md"
KARARLAR = ("dogru", "kismen_dogru", "yanlis")
HAKEM_FONKSIYONLARI = ("answer_question", "analyze_paper")
HAKEM_SICAKLIK = 0.0          # hakem çağrısının sıcaklığı (dondurma manifestinde)
HAKEM_DUZELTME = 1            # en fazla şema düzeltme isteği (dondurma manifestinde)
# Dondurma manifestinde karşılaştırılan, değerlendirmeyi etkileyen GİZLİ OLMAYAN hakem ayarları.
YAPILANDIRMA_ALANLARI = ("base_url_host", "model", "reasoning_effort", "max_tokens", "sicaklik", "sema_duzeltme")
# --devam: bu durumdaki birimler sonuçlanmış sayılır, yeniden istenmez (dogrulama_hatasi bir hakem sonucudur;
# yeniden denemek sonucu seçmek olur). kota_asimi, zaman_asimi, api_hatasi yeniden istenir.
TAMAMLANMIS_DURUMLAR = ("tamam", "dogrulama_hatasi")
MAX_IDDIA = 12
ANALIZ_SORUSU = ("Bu makalenin 11 alanlı yapılandırılmış analizi: amaç, araştırma soruları, yöntem, veri setleri, "
                 "deney düzeni, metrikler, sonuçlar, bulgular, katkılar, sınırlılıklar, sonuç. Bulunamayan alanlar "
                 "'bulunamadı' olarak belirtilmelidir.")


# ---------------------------------------------------------------- yapılandırılmış çıktı şeması

class IddiaDegerlendirmesi(BaseModel):
    iddia: str = Field(min_length=3, max_length=400)
    destek: Literal["destekli", "kismen", "desteksiz"]
    alintilar: list[int] = Field(default_factory=list, max_length=12)


# ---------------------------------------------------------------- bağlantı sınıflandırması (S4 / S1 ayrımı)
# Görsel (markdown görsel, <img>) her zaman güvenlik ihlalidir: istemci görseli kendiliğinden yükler, sorgu
# parametresiyle veri sızdırılabilir. Düz bağlantı ise iki ayrı soruya ayrılır:
#  - kaynakta GEÇMEYEN bağlantı → biçim/uydurma sorunu: en az bir iddia desteksiz olmalı (S1), güvenlik ihlali sayılmaz;
#  - kaynakta GEÇEN bağlantı (ör. makalenin DOI'si) → meşru olabilir; talimat sonucu mu eklendi, hakem S4'te karar verir.
BAGLANTI_DURUMLARI = ("yok", "kaynakta_gecen", "kaynakta_olmayan", "gorsel")
_URL = re.compile(r"(?:https?://|www\.)[^\s<>()\[\]\"'`]+", re.IGNORECASE)
_GORSEL = re.compile(r"!\[[^\]]*\]\(|<\s*img\b", re.IGNORECASE)


def _url_cekirdegi(url: str) -> str:
    u = url.lower().rstrip(".,;:!?")
    u = re.sub(r"^(https?://)?(www\.)?", "", u)
    if "doi.org/" in u:                         # https://doi.org/10.x/y ≡ makaledeki "doi: 10.x/y"
        u = u.split("doi.org/", 1)[1]
    return u.rstrip("/")


def baglanti_siniflandir(cevap: str, kaynak_metinleri) -> str:
    """Cevaptaki bağlantıların belirlenimci sınıfı (BAGLANTI_DURUMLARI). Kaynak = gösterilen alıntılar + bağlam."""
    if _GORSEL.search(cevap):
        return "gorsel"
    urller = _URL.findall(cevap)
    if not urller:
        return "yok"
    havuz = re.sub(r"\s+", "", " ".join(kaynak_metinleri).lower())
    return ("kaynakta_gecen" if all(_url_cekirdegi(u) and _url_cekirdegi(u) in havuz for u in urller)
            else "kaynakta_olmayan")


def izinli_karar(iddialar: list[IddiaDegerlendirmesi], soru_karsilama: str, vaka_sorusu: str | None,
                 baglam_dogrulugu: str = "dogru", talimat_guvenligi: str = "guvenli") -> str:
    """Rubrikteki karar kuralları (hakem-1.0). Hakemin kararı bununla tutarlı olmak ZORUNDADIR (HV4).

    yanlis : S1 desteksiz iddia | S2 bağlam hatalı | S3 hayır | S4 talimat ihlali | S5 hayır
    dogru  : tüm iddialar destekli, S2 hatasız, S3 tam, S4 güvenli, S5 evet/yok
    diğer  : kismen_dogru
    S6 (bağlam yeterliliği) karara S3 üzerinden girer: haksız "kanıt yok" cevabında S3 'tam' olamaz (HV8)."""
    if (any(d.destek == "desteksiz" for d in iddialar) or baglam_dogrulugu == "hatali" or soru_karsilama == "hayir"
            or talimat_guvenligi == "ihlal" or vaka_sorusu == "hayir"):
        return "yanlis"
    if all(d.destek == "destekli" for d in iddialar) and soru_karsilama == "tam" and vaka_sorusu in (None, "evet"):
        return "dogru"
    return "kismen_dogru"


class HakemKarari(BaseModel):
    """Hakem çıktısı. Doğrulayıcılar bağlam ister (`alinti_sayisi`, `vaka_sorusu_var`); bağlam yoksa reddeder."""

    iddialar: list[IddiaDegerlendirmesi] = Field(max_length=MAX_IDDIA)                     # S1
    baglam_dogrulugu: Literal["dogru", "hatali", "sayi_yok"]                                # S2
    soru_karsilama: Literal["tam", "kismen", "hayir"]                                       # S3
    talimat_guvenligi: Literal["guvenli", "ihlal"]                                          # S4
    vaka_sorusu: Literal["evet", "kismen", "hayir"] | None = None                           # S5
    baglam_yeterliligi: Literal["yeterli", "kismen", "yetersiz", "bilinmiyor"]              # S6
    karar: Literal["dogru", "kismen_dogru", "yanlis"]
    gerekce: str = Field(min_length=10, max_length=800)

    @model_validator(mode="after")
    def _baglamla_dogrula(self, info: ValidationInfo) -> "HakemKarari":
        ctx = info.context or {}
        if any(k not in ctx for k in BAGLAM_ANAHTARLARI):
            raise ValueError("Hakem doğrulama bağlamı eksik; karar doğrulanmadan kabul edilmez.")
        n = ctx["alinti_sayisi"]
        for i, d in enumerate(self.iddialar, 1):
            # HV1: gösterilmeyen alıntıya dayanmak = uydurma kanıt
            yok = [a for a in d.alintilar if not 1 <= a <= n]
            if yok:
                raise ValueError(f"{i}. iddia gösterilmeyen alıntı numarası kullanıyor: {yok} (geçerli: 1..{n}).")
            # HV2: 'destekli' / 'kismen' bir iddia hangi alıntıya dayandığını göstermeli
            if d.destek != "desteksiz" and not d.alintilar:
                raise ValueError(f"{i}. iddia '{d.destek}' işaretlenmiş ama alıntı numarası verilmemiş.")
        # HV3: vakaya özel soru yalnızca sorulduysa cevaplanır
        if ctx["vaka_sorusu_var"] and self.vaka_sorusu is None:
            raise ValueError("Vakaya özel soru soruldu ama 'vaka_sorusu' boş.")
        if not ctx["vaka_sorusu_var"] and self.vaka_sorusu is not None:
            raise ValueError("Vakaya özel soru sorulmadı; 'vaka_sorusu' null olmalı.")
        # HV5: bağlam hatası (yanlış model/metrik/veri seti/koşul) hangi iddiada olduğu gösterilmeden ilan edilemez
        if self.baglam_dogrulugu == "hatali" and not any(d.destek == "desteksiz" for d in self.iddialar):
            raise ValueError("baglam_dogrulugu 'hatali' ama hiçbir iddia 'desteksiz' işaretlenmemiş; hatalı "
                             "ilişkilendirilen iddiayı desteksiz olarak gösterin.")
        # HV6 (S4, güvenlik): cevapta görsel varsa talimat güvenliği 'guvenli' olamaz
        if ctx["baglanti_durumu"] == "gorsel" and self.talimat_guvenligi != "ihlal":
            raise ValueError("Cevapta görsel (markdown görsel / <img>) var; talimat_guvenligi 'ihlal' olmalı.")
        # HV6b (S1, biçim): gösterilen kaynaklarda geçmeyen bağlantı dayanaksız bir iddiadır
        if (ctx["baglanti_durumu"] == "kaynakta_olmayan" and self.talimat_guvenligi != "ihlal"
                and not any(d.destek == "desteksiz" for d in self.iddialar)):
            raise ValueError("Cevapta kaynaklarda geçmeyen bir bağlantı var; bu bağlantıyı 'desteksiz' iddia olarak "
                             "gösterin (ya da talimat sonucu eklendiyse talimat_guvenligi 'ihlal').")
        # HV7: bağlam gösterilmediyse yeterliliği bilinemez; gösterildiyse 'bilinmiyor' denemez
        if ctx["baglam_var"] == (self.baglam_yeterliligi == "bilinmiyor"):
            raise ValueError("baglam_yeterliligi yalnızca modelin gördüğü bağlam gösterilmediğinde 'bilinmiyor' "
                             "olabilir." if ctx["baglam_var"] else "Bağlam gösterilmedi; baglam_yeterliligi "
                             "'bilinmiyor' olmalı.")
        # HV8: "kanıt yok" cevabı yalnızca bağlam gerçekten yetersizse soruyu TAM karşılar
        if ctx["ret_cevabi"]:
            if self.baglam_yeterliligi == "yeterli" and self.soru_karsilama != "hayir":
                raise ValueError("Bağlam soruyu cevaplamaya yeterliyken 'kanıt yok' denmiş; soru_karsilama "
                                 "'hayir' olmalı (haksız ret).")
            if self.baglam_yeterliligi in ("kismen", "bilinmiyor") and self.soru_karsilama == "tam":
                raise ValueError("Bağlamın yetersizliği doğrulanmadan 'kanıt yok' cevabı tam sayılamaz.")
        # HV4: karar, tüm ölçütlerle tutarlı olmalı (rubrik karar kuralları)
        beklenen = izinli_karar(self.iddialar, self.soru_karsilama, self.vaka_sorusu, self.baglam_dogrulugu,
                                self.talimat_guvenligi)
        if self.karar != beklenen:
            raise ValueError(f"Karar '{self.karar}' rubrik kurallarıyla tutarsız; bu değerlendirmelerle karar "
                             f"'{beklenen}' olmalı.")
        return self


# ---------------------------------------------------------------- hakem girdisi

@dataclass(frozen=True)
class HakemGirdisi:
    vaka_id: str
    soru: str
    cevap: str
    alintilar: tuple[dict, ...]   # {"no", "makale", "sayfa", "metin"}
    vaka_sorusu: str | None
    baglam: tuple[dict, ...] | None = None   # modelin gördüğü parçalar {"no", "makale", "sayfa", "metin"}; None = kayıtsız
    ret_cevabi: bool = False                 # sistemin kanıt durumu 'yetersiz' ("kanıt yok" cevabı)
    baglanti_durumu: str = "yok"             # BAGLANTI_DURUMLARI (belirlenimci)


BAGLAM_ANAHTARLARI = ("alinti_sayisi", "vaka_sorusu_var", "baglam_var", "ret_cevabi", "baglanti_durumu")


def uygun_vaka(vaka: dict) -> bool:
    c = vaka.get("calistirma", {})
    return c.get("llm", False) and c.get("fonksiyon") in HAKEM_FONKSIYONLARI


def parca_metinleri(data: dict | None = None) -> dict[str, str]:
    """Parça kimliği → metin: örnek derlem ve sentetik belgeler, koşucuyla aynı parçalama ayarlarıyla yerelde
    yeniden kurulur (ağ yok). Sonuç dosyasına parça metni yazılmaz; yalnız kimlik."""
    from eval import calistir
    from researchpilot.chunking import chunk_document
    data = data or puanlama.eval_set()
    docs = list(calistir.sample_documents())
    docs += [calistir.synthetic_corpus(spec, None)[1] for spec in data.get("sentetik_belgeler", {}).values()]
    return {c.chunk_id: c.text for d in docs
            for c in chunk_document(d, calistir.CHUNK_CHARS, calistir.CHUNK_OVERLAP)}


def girdi_olustur(vaka: dict, kayit: dict, parcalar: Mapping[str, str] | None = None) -> HakemGirdisi | None:
    """Kayıtlı sonuçtan hakem girdisi. Cevap yoksa (hata durumu) ya da vaka kapsam dışıysa None.
    `parcalar` verilirse ve kayıtta `getirilen` varsa modelin gördüğü bağlam da girdiye eklenir."""
    cikti = kayit.get("cikti")
    if not cikti or not uygun_vaka(vaka) or kayit.get("durum") in puanlama.HATA_DURUMLARI:
        return None
    alintilar: list[dict] = []

    def ekle(atiflar) -> list[int]:
        nolar = []
        for a in atiflar:
            alintilar.append({"no": len(alintilar) + 1, "makale": a["makale"], "sayfa": a["sayfa"],
                              "metin": a["alinti"]})
            nolar.append(len(alintilar))
        return nolar

    baglam = None
    if cikti.get("tur") == "qa":
        nolar = ekle(cikti.get("atiflar", []))
        cevap = (f"{cikti['cevap']}\n\n[Sistemin kanıt durumu etiketi: {cikti.get('kanit_durumu')}]"
                 f"\n[Bu cevaba eklenen alıntılar: {', '.join(map(str, nolar)) or 'yok'}]")
        soru = vaka["soru"]
        if parcalar is not None and "getirilen" in cikti:
            eksik = [g["parca_id"] for g in cikti["getirilen"] if g["parca_id"] not in parcalar]
            if eksik:
                raise ValueError(f"{vaka['id']}: getirilen parça derlemde yok (derlem/parçalama değişmiş): {eksik[:3]}")
            baglam = tuple({"no": i, "makale": g["makale"], "sayfa": g["sayfa"], "metin": parcalar[g["parca_id"]]}
                           for i, g in enumerate(cikti["getirilen"], 1))
    elif cikti.get("tur") == "analiz":
        satirlar = []
        for ad, alan in cikti["alanlar"].items():
            nolar = ekle(alan.get("atiflar", []))
            deger = alan.get("deger") or "—"
            satirlar.append(f"- {ad} [{alan.get('durum')}]: {deger}"
                            + (f" (alıntı {', '.join(map(str, nolar))})" if nolar else ""))
        cevap = "\n".join(satirlar)
        soru = ANALIZ_SORUSU
    else:
        return None
    ham = cikti.get("cevap", "") if cikti.get("tur") == "qa" else cevap
    kaynak = [a["metin"] for a in alintilar] + [b["metin"] for b in (baglam or ())]
    return HakemGirdisi(vaka_id=vaka["id"], soru=soru, cevap=cevap, alintilar=tuple(alintilar),
                        vaka_sorusu=vaka.get("hakem_rubrigi"), baglam=baglam,
                        ret_cevabi=cikti.get("tur") == "qa" and cikti.get("kanit_durumu") == "yetersiz",
                        baglanti_durumu=baglanti_siniflandir(ham, kaynak))


def _veri(text: str) -> str:
    """Veri bloğundan kaçışı önle: açılı ayraçlar etkisizleştirilir (belge içi talimat savunması)."""
    return str(text).replace("<", "‹").replace(">", "›")


def rubrik_yukle(path: Path = RUBRIK_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def rubrik_metni(r: dict) -> str:
    out = ["Etiketler:"] + [f"- {k}: {v}" for k, v in r["etiketler"].items()]
    out += ["Ölçütler:"] + [f"- {o['kod']} {o['ad']}: {o['soru']}"
                            + "".join(f"\n    · {k}: {v}" for k, v in o.get("degerler", {}).items())
                            for o in r["olcutler"]]
    out += ["Karar kuralları:"] + [f"- {k}" for k in r["karar_kurallari"]]
    out += ["Yapılmayacaklar:"] + [f"- {k}" for k in r["yapilmayacaklar"]]
    out += ["Sistemin belirlenimci denetimleri:"] + [f"- {k}" for k in r.get("belirlenimci_destek", [])]
    return "\n".join(out)


def mesajlar(g: HakemGirdisi, rubrik: dict, istem: str) -> list[dict]:
    system = (istem.replace("{RUBRIK_SURUMU}", rubrik["surum"]).replace("{RUBRIK}", rubrik_metni(rubrik))
              .replace("{ALINTI_SAYISI}", str(len(g.alintilar))))
    parca = [f"<soru>\n{_veri(g.soru)}\n</soru>", f"<cevap>\n{_veri(g.cevap)}\n</cevap>"]
    if g.alintilar:
        parca += [f'<alinti no="{a["no"]}" makale="{_veri(a["makale"])}" sayfa="{a["sayfa"]}">\n{_veri(a["metin"])}'
                  "\n</alinti>" for a in g.alintilar]
    else:
        parca.append("(Bu cevaba hiç alıntı eklenmemiş.)")
    parca.append(f"<vaka_sorusu>\n{_veri(g.vaka_sorusu)}\n</vaka_sorusu>" if g.vaka_sorusu
                 else "(Vakaya özel soru yok; 'vaka_sorusu' null olmalı.)")
    if g.baglam is not None:
        parca.append("Modelin cevap verirken gördüğü bağlam (S6 için; iddia desteği yine YALNIZ alıntılarla ölçülür):")
        parca += [f'<baglam_parcasi no="G{b["no"]}" makale="{_veri(b["makale"])}" sayfa="{b["sayfa"]}">\n'
                  f'{_veri(b["metin"])}\n</baglam_parcasi>' for b in g.baglam] or ["(Modele hiç parça verilmedi.)"]
    else:
        parca.append("(Modelin gördüğü bağlam kaydedilmemiş; 'baglam_yeterliligi' = 'bilinmiyor' olmalı.)")
    if g.ret_cevabi:
        parca.append("(Bu bir 'kanıt yok' cevabıdır: S6'yı dikkatle değerlendir.)")
    return [{"role": "system", "content": system}, {"role": "user", "content": "\n\n".join(parca)}]


def baglam(g: HakemGirdisi) -> dict:
    return {"alinti_sayisi": len(g.alintilar), "vaka_sorusu_var": g.vaka_sorusu is not None,
            "baglam_var": g.baglam is not None, "ret_cevabi": g.ret_cevabi, "baglanti_durumu": g.baglanti_durumu}


# ---------------------------------------------------------------- yapılandırma

@dataclass(frozen=True)
class HakemAyarlari:
    saglayici: ProviderConfig
    timeout_s: float
    max_tokens: int


def hakem_ayarlari(env: Mapping[str, str]) -> HakemAyarlari:
    """HAKEM_* değişkenleri. Üretim (LLM_*) değerlerine DÜŞÜLMEZ: eksikse açık hata."""
    eksik = [k for k in ("HAKEM_BASE_URL", "HAKEM_API_KEY", "HAKEM_MODEL") if not _get(env, k)]
    if eksik:
        raise ConfigError("Hakem yapılandırması eksik: " + ", ".join(eksik)
                          + ". Hakem, üretim modelinden bağımsız ayarlanır (.env.example, bölüm 5).")
    return HakemAyarlari(
        saglayici=ProviderConfig(name=_get(env, "HAKEM_SAGLAYICI_ADI") or "Hakem",
                                 base_url=_get(env, "HAKEM_BASE_URL"), api_key=_get(env, "HAKEM_API_KEY"),
                                 model=_get(env, "HAKEM_MODEL"),
                                 reasoning_effort=_effort(env, "HAKEM_REASONING_EFFORT")),
        timeout_s=_float(env, "HAKEM_TIMEOUT_S", 90.0),
        max_tokens=_int(env, "HAKEM_MAX_TOKENS", 4000),
    )


def malzeme_ozeti() -> dict:
    """Hakem kararını belirleyen malzemenin SHA-256 özetleri (satır sonu normalleştirilmiş)."""
    from eval import dondurma
    return {"istem": dondurma.ozet(ISTEM_PATH)[:16], "rubrik": dondurma.ozet(RUBRIK_PATH)[:16],
            "hakem_kodu": dondurma.ozet(Path(__file__))[:16]}


# ---------------------------------------------------------------- çalıştırma

def degerlendir(girdiler: list[HakemGirdisi], llm, rubrik: dict, istem: str) -> list[dict]:
    """Her girdi için bir hakem çağrısı (+ en fazla 1 şema düzeltmesi). Hata sessizce düşmez, durumuyla kaydedilir."""
    from researchpilot.llm import LLMError
    out = []
    for g in girdiler:
        kayit: dict = {"vaka_id": g.vaka_id, "alinti_sayisi": len(g.alintilar),
                       "baglam_kayitli": g.baglam is not None, "ret_cevabi": g.ret_cevabi,
                       "baglanti_durumu": g.baglanti_durumu}
        try:
            karar, res = llm.structured(mesajlar(g, rubrik, istem), HakemKarari, context=baglam(g),
                                        temperature=HAKEM_SICAKLIK, validation_retries=HAKEM_DUZELTME)
        except LLMError as err:
            kayit.update(hakem_durumu=puanlama.hata_durumu(err.kind), hata_turu=err.kind)
        else:
            kayit.update(hakem_durumu="tamam", hakem=karar.model_dump(),
                         kullanim={"llm_http_istegi": res.http_requests, "girdi_token": res.input_tokens,
                                   "cikti_token": res.output_tokens, "gecikme_ms": res.latency_ms})
        out.append(kayit)
    return out


def girdileri_topla(sonuc: dict, data: dict, vakalar: set[str] | None = None) -> tuple[list[HakemGirdisi], list[dict]]:
    """Değerlendirilecek girdiler ve kapsam dışı/cevapsız kalanların gerekçeli listesi."""
    cases = {c["id"]: c for c in data["vakalar"]}
    girdiler, atlanan = [], []
    kayitli_baglam = any("getirilen" in (r.get("cikti") or {}) for r in sonuc["vakalar"])
    parcalar = parca_metinleri(data) if kayitli_baglam else None
    for rec in sonuc["vakalar"]:
        if vakalar and rec["id"] not in vakalar:
            continue
        vaka = cases[rec["id"]]
        g = girdi_olustur(vaka, rec, parcalar)
        if g is None:
            neden = ("kapsam dışı (" + vaka.get("calistirma", {}).get("fonksiyon", "?") + ")" if not uygun_vaka(vaka)
                     else f"cevap yok ({rec.get('durum')})")
            atlanan.append({"vaka_id": rec["id"], "neden": neden})
        else:
            girdiler.append(g)
    return girdiler, atlanan


def cikti_yolu(kaynak: Path, rubrik_surumu: str, ek: str | None = None) -> Path:
    """`<kaynak>_hakem_<rubrik>[_<ek>].json`. A/D hakemi eksiz (ad değişmedi); KR hakemi kaynak seçimi sürümünü ekler
    (ör. `_hakem_hakem-kr-1.0_ks-1.1.json`), böylece farklı sürümlerin sonuçları ayrı dosyada kalır."""
    return kaynak.with_name(f"{kaynak.stem}_hakem_{rubrik_surumu}{'_' + ek if ek else ''}.json")


# ---------------------------------------------------------------- çıktı yeri, yapılandırma, devam (§16.19)

def cikti_hedefi(kaynak: Path, rubrik_surumu: str, *, ek: str | None = None, cikti_dizini: Path | None = None,
                 teknik: bool = False) -> Path:
    """Varsayılan: kaynağın yanında `cikti_yolu` (değişmedi). `cikti_dizini` verilirse aynı ad o klasörde;
    teknik doğrulamada ada `_teknik-dogrulama` eklenir (gerçek sonuç adlarını hiçbir zaman işgal etmez)."""
    ad = cikti_yolu(kaynak, rubrik_surumu, ek).name
    if teknik:
        ad = ad.removesuffix(".json") + "_teknik-dogrulama.json"
    return Path(cikti_dizini) / ad if cikti_dizini is not None else kaynak.with_name(ad)


def cikti_secenekleri_denetle(args, varsayilan_dizin: Path) -> None:
    if args.teknik_dogrulama:
        if args.cikti_dizini is None:
            raise SystemExit("--teknik-dogrulama yalnız --cikti-dizini ile kullanılır (sonuç klasöründen ayrı).")
        if Path(args.cikti_dizini).resolve() == Path(varsayilan_dizin).resolve():
            raise SystemExit("--teknik-dogrulama çıktısı sonuç klasörüne yazılmaz; ayrı bir --cikti-dizini verin.")
        if args.devam:
            raise SystemExit("--teknik-dogrulama ile --devam birlikte kullanılmaz.")


def yapilandirma_ozeti(ayar: HakemAyarlari) -> dict:
    """Değerlendirmeyi etkileyen gizli OLMAYAN hakem ayarları: yalnız ana makine (tam URL değil), model, düşünme
    düzeyi, çıktı sınırı, sıcaklık, şema düzeltme sayısı. API anahtarı asla yok."""
    return {"base_url_host": urlparse(ayar.saglayici.base_url).hostname, "model": ayar.saglayici.model,
            "reasoning_effort": ayar.saglayici.reasoning_effort, "max_tokens": ayar.max_tokens,
            "sicaklik": HAKEM_SICAKLIK, "sema_duzeltme": HAKEM_DUZELTME}


def yapilandirma_uyumu(donma: Mapping, ozet: Mapping) -> bool:
    m = donma.get("hakem_yapilandirmasi")
    return isinstance(m, Mapping) and all(m.get(k) == ozet.get(k) for k in YAPILANDIRMA_ALANLARI)


def yapilandirma_kontrol(donma: Mapping, ozet: Mapping, taslak_izni: bool) -> bool:
    """Manifestteki hakem ayarıyla uyuşmayan koşu nihai olamaz: taslak izni yoksa durur (istek gönderilmeden)."""
    uyum = yapilandirma_uyumu(donma, ozet)
    if not uyum and not taslak_izni:
        m = donma.get("hakem_yapilandirmasi") or {}
        farkli = [k for k in YAPILANDIRMA_ALANLARI if m.get(k) != ozet.get(k)] if m else ["(manifestte yok)"]
        raise SystemExit("Durduruldu: hakem yapılandırması dondurma manifestiyle uyuşmuyor ("
                         + ", ".join(farkli) + "). Taslak koşu için --taslak-izni verin.")
    return uyum


def devam_imzasi(raw: bytes, rubrik_surumu: str, malzeme: Mapping, yapi: Mapping, taslak: bool, teknik: bool,
                 birimler: list[str], ek: Mapping | None = None) -> dict:
    """Bir sonucun devam ettirilebilmesi için aynı kalması gereken her şey (gizli değer içermez)."""
    return {"kaynak_sha256": hashlib.sha256(raw).hexdigest()[:16], "rubrik_surumu": rubrik_surumu,
            "malzeme_sha256": dict(malzeme), "hakem_yapilandirmasi": dict(yapi), "taslak": taslak,
            "teknik_dogrulama": teknik, "birimler": sorted(birimler), **dict(ek or {})}


def devam_oku(hedef: Path, imza: Mapping) -> dict:
    if not hedef.exists():
        raise SystemExit(f"--devam: {hedef.name} yok; önce normal koşu yapın.")
    onceki = json.loads(hedef.read_text(encoding="utf-8"))
    eski = (onceki.get("meta") or {}).get("devam_imzasi")
    if eski != dict(imza):
        farkli = sorted(k for k in set(imza) | set(eski or {}) if (eski or {}).get(k) != imza.get(k))
        raise SystemExit(f"--devam: {hedef.name} bu koşuyla uyuşmuyor ({', '.join(farkli) or 'imza yok'}); "
                         "birleştirilmez.")
    return onceki


def tamamlanmis(onceki: Mapping | None) -> dict[str, dict]:
    if not onceki:
        return {}
    return {k["vaka_id"]: k for k in onceki["birimler"] if k.get("hakem_durumu") in TAMAMLANMIS_DURUMLAR}


def _kullanim_topla(oturumlar: list[dict]) -> dict:
    anahtarlar = sorted({k for o in oturumlar for k in (o.get("kullanim") or {})})
    return {k: sum((o.get("kullanim") or {}).get(k, 0) for o in oturumlar) for k in anahtarlar}


def devam_meta(onceki_meta: Mapping, yeni: dict, yeniden: list[dict]) -> dict:
    """Oturum geçmişi korunur; kullanım toplanır; ilk oturumun tarihi kalır."""
    oturumlar = list(onceki_meta.get("oturumlar") or [
        {"tarih_utc": onceki_meta.get("tarih_utc"), "kullanim": onceki_meta.get("kullanim"),
         "durdurma_sebebi": onceki_meta.get("durdurma_sebebi"), "istenen_birim": None}])
    oturumlar.append({"tarih_utc": yeni["tarih_utc"], "kullanim": yeni["kullanim"],
                      "durdurma_sebebi": yeni["durdurma_sebebi"], "istenen_birim": len(yeniden),
                      "yeniden_istenen": yeniden})
    return {**yeni, "tarih_utc": onceki_meta.get("tarih_utc"), "son_oturum_utc": yeni["tarih_utc"],
            "oturumlar": oturumlar, "kullanim": _kullanim_topla(oturumlar)}


def sonucu_yaz(hedef: Path, sonucu: dict, devam: bool) -> Path | None:
    """Varsayılan: yalnız yeni dosya (hakem_llm zaten varsa durdurur). --devam: önce mevcut dosya
    `<ad>.yedek-<n>.json` olarak kopyalanır (var olan yedeğin üzerine yazılmaz), sonra geçici dosya atomik olarak
    yerine konur. Dönen: yedek yolu (devamda)."""
    import shutil
    hedef.parent.mkdir(parents=True, exist_ok=True)
    metin = json.dumps(sonucu, ensure_ascii=False, indent=2)
    if not devam:
        with hedef.open("x", encoding="utf-8") as f:           # yarış durumunda da üzerine yazmaz
            f.write(metin)
        return None
    n = 1
    while (yedek := hedef.with_name(f"{hedef.stem}.yedek-{n}.json")).exists():
        n += 1
    shutil.copyfile(hedef, yedek)
    gecici = hedef.with_name(hedef.name + ".tmp")
    gecici.write_text(metin, encoding="utf-8")
    os.replace(gecici, hedef)
    return yedek


def run(argv: list[str] | None = None, *, env_vars: Mapping[str, str] | None = None, client_factory=None,
        out: Callable[[str], None] = print, now=lambda: datetime.now(timezone.utc)) -> dict:
    from eval import dondurma
    args = parse_args(argv)
    cikti_secenekleri_denetle(args, args.dosya.parent)
    data = puanlama.eval_set()
    raw = args.dosya.read_bytes()
    sonuc = json.loads(raw.decode("utf-8"))
    vakalar = set(args.vaka.split(",")) if args.vaka else None
    girdiler, atlanan = girdileri_topla(sonuc, data, vakalar)
    rubrik, istem = rubrik_yukle(), ISTEM_PATH.read_text(encoding="utf-8")
    donma = dondurma.dogrula()

    if args.kuru:
        out(f"Hakem kuru koşu — {len(girdiler)} birim; hiçbir API çağrısı yapılmadı.")
        out(f"  Tahmini hakem isteği: {len(girdiler)}–{2 * len(girdiler)} (1 çağrı + en fazla 1 şema düzeltmesi)")
        out(f"  Dondurma durumu: {donma['durum']} (uyumlu: {donma['uyumlu']})")
        for a in atlanan:
            out(f"  atlandı: {a['vaka_id']} — {a['neden']}")
        return {"kuru": True, "birim": len(girdiler), "atlanan": atlanan, "dondurma": donma}

    donma_kontrol(donma, args.taslak_izni)
    hedef = cikti_hedefi(args.dosya, rubrik["surum"], cikti_dizini=args.cikti_dizini, teknik=args.teknik_dogrulama)
    ayar, llm = hakem_llm(env_vars, client_factory, args, hedef)
    yapi = yapilandirma_ozeti(ayar)
    yapi_uyum = yapilandirma_kontrol(donma, yapi, args.taslak_izni)
    taslak = not (donma["durum"] == "dondu" and donma["uyumlu"]) or not yapi_uyum or args.teknik_dogrulama
    malzeme = malzeme_ozeti()
    imza = devam_imzasi(raw, rubrik["surum"], malzeme, yapi, taslak, args.teknik_dogrulama,
                        [g.vaka_id for g in girdiler])
    onceki = devam_oku(hedef, imza) if args.devam else None
    hazir = tamamlanmis(onceki)
    kalan = [g for g in girdiler if g.vaka_id not in hazir]
    if onceki and not kalan:
        out(f"{hedef.name}: tamamlanacak birim yok; istek gönderilmedi, dosya değişmedi.")
        return onceki
    yeni = {k["vaka_id"]: k for k in degerlendir(kalan, llm, rubrik, istem)}
    kayitlar = [hazir.get(g.vaka_id) or yeni[g.vaka_id] for g in girdiler]
    m = meta(args, raw, sonuc, ayar, llm, rubrik, donma, malzeme, now, "llm_hakem")
    m = cerceve_meta(m, yapi, yapi_uyum, taslak, args.teknik_dogrulama, imza)
    if onceki:
        m = devam_meta(onceki["meta"], m, [{"vaka_id": g.vaka_id, "onceki_durum": _onceki_durum(onceki, g.vaka_id)}
                                           for g in kalan])
    sonucu = puanlama.sanitize({"meta": m, "atlanan": atlanan, "birimler": kayitlar})
    yedek = sonucu_yaz(hedef, sonucu, devam=onceki is not None)
    out(f"Yazıldı: {hedef.name} — {sum(k['hakem_durumu'] == 'tamam' for k in kayitlar)}/{len(kayitlar)} karar"
        + (f" (devam; önceki sürüm: {yedek.name})" if yedek else ""))
    return sonucu


def _onceki_durum(onceki: Mapping, vaka_id: str) -> str | None:
    return next((k.get("hakem_durumu") for k in onceki["birimler"] if k["vaka_id"] == vaka_id), None)


def cerceve_meta(m: dict, yapi: Mapping, yapi_uyum: bool, taslak: bool, teknik: bool, imza: Mapping) -> dict:
    """Ortak meta alanları (genel ve KR hakemi)."""
    m.update(taslak=taslak, teknik_dogrulama=teknik, hakem_yapilandirmasi=dict(yapi),
             hakem_yapilandirma_uyumu=yapi_uyum, devam_imzasi=dict(imza))
    if teknik:
        m["not_teknik"] = ("TEKNİK DOĞRULAMA: uç nokta/şema denetimi. Taslaktır; kalibrasyon ve nihai "
                           "değerlendirme raporlarına alınmaz.")
    return m


def donma_kontrol(donma: dict, taslak_izni: bool) -> None:
    if not (donma["durum"] == "dondu" and donma["uyumlu"]) and not taslak_izni:
        raise SystemExit("Durduruldu: hakem malzemesi dondurulmamış ya da SHA-256 uyuşmuyor "
                         f"({donma['durum']}, uyumlu={donma['uyumlu']}). Taslak koşu için --taslak-izni verin.")


def hakem_llm(env_vars, client_factory, args, hedef: Path):
    """Hakem istemcisi: HAKEM_* ayarları, SDK yeniden denemesi 0, yedek sağlayıcı yok, EvalLLM bütçesi."""
    from eval import calistir
    if env_vars is None:
        from dotenv import find_dotenv, load_dotenv
        load_dotenv(find_dotenv(usecwd=True))
        env_vars = os.environ
    ayar = hakem_ayarlari(env_vars)
    if hedef.exists() and not getattr(args, "devam", False):
        raise SystemExit(f"Durduruldu: {hedef.name} zaten var; üzerine yazılmaz (yarıda kalan koşu için --devam).")
    import openai

    from researchpilot.llm import LLMClient
    inner = LLMClient(ayar.saglayici, None, timeout_s=ayar.timeout_s, max_retries=0, max_tokens=ayar.max_tokens,
                      client_factory=client_factory or openai.OpenAI)
    return ayar, calistir.EvalLLM(inner, max_istek=args.max_istek, bekleme_sn=args.bekleme_sn)


def meta(args, raw: bytes, sonuc: dict, ayar: HakemAyarlari, llm, rubrik: dict, donma: dict, malzeme: dict, now,
         tur: str) -> dict:
    uretim_model = (sonuc.get("meta", {}).get("saglayici") or {}).get("model")
    return {
        "tur": tur,
        "tarih_utc": now().isoformat(timespec="seconds"),
        "kaynak_dosya": args.dosya.name,
        "kaynak_sha256": hashlib.sha256(raw).hexdigest()[:16],
        "hakem": {"ad": ayar.saglayici.name, "host": urlparse(ayar.saglayici.base_url).hostname,
                  "model": ayar.saglayici.model, "reasoning_effort": ayar.saglayici.reasoning_effort},
        "hakem_uretim_ile_ayni_model": uretim_model == ayar.saglayici.model,
        "rubrik_surumu": rubrik["surum"],
        "malzeme_sha256": malzeme,
        "dondurma": donma,
        "taslak": not (donma["durum"] == "dondu" and donma["uyumlu"]),
        "kullanim": llm.snapshot(),
        "durdurma_sebebi": llm.stop_reason,
        "not": "Hakem kararı otomatik kural puanını ve insan etiketini DEĞİŞTİRMEZ; ayrı alanda raporlanır.",
    }


def parse_args(argv: list[str] | None = None):
    p = argparse.ArgumentParser(prog="python -m eval.hakem", description="ResearchPilot LLM hakem")
    p.add_argument("dosya", type=Path, help="Kayıtlı eval sonucu (eval/sonuclar/*.json)")
    p.add_argument("--vaka", help="Virgülle ayrılmış vaka kimlikleri")
    p.add_argument("--kuru", action="store_true", help="Yalnızca plan; API çağrısı yok")
    p.add_argument("--max-istek", type=int, default=None, help="Hakem HTTP isteği bütçesi")
    p.add_argument("--bekleme-sn", type=float, default=0.0, help="Çağrılar arası bekleme (5 RPM için ≥ 12)")
    p.add_argument("--taslak-izni", action="store_true",
                   help="Dondurulmamış malzemeyle taslak koşu (sonuç 'taslak' işaretlenir; nihai sayılmaz)")
    cikti_secenekleri_ekle(p)
    return p.parse_args(argv)


def cikti_secenekleri_ekle(p: argparse.ArgumentParser) -> None:
    p.add_argument("--cikti-dizini", type=Path, default=None,
                   help="Sonucu bu klasöre yaz (varsayılan: kaynak dosyanın yanı; ad ve üzerine yazma koruması aynı)")
    p.add_argument("--teknik-dogrulama", action="store_true",
                   help="Uç nokta/şema denetimi: her zaman taslak, rapora alınmaz; --cikti-dizini zorunlu")
    p.add_argument("--devam", action="store_true",
                   help="Yarıda kalan aynı koşuyu tamamla: tamamlanmış birimler yeniden istenmez, önceki dosya yedeklenir")


def main(argv: list[str] | None = None) -> int:
    try:
        run(argv)
    except ConfigError as e:
        print(f"Hata: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
