"""D kümesi (16 gerçek cevap) için körleştirilmiş insan etiketi formu.

Birimler, yedek kuralı ve form biçimi `eval/ornekleme.py` ile önceden sabitlenen plandan gelir; burada seçim yapılmaz.
Form üç parçadır, sıra sonuçlar görülmeden sabitlendi (ISTER_TAKIP §8):
  1: plandaki sıra 1–10 (5 Gemini + 5 Groq soru-cevap; asgari 10 etiket)   2: sıra 11–12   3: 4 analiz
Formda sağlayıcı, model, otomatik puan ve hakem kararı yoktur. Etiketler hakem kararı görülmeden ve yapay zekâ
desteği alınmadan verilir.

    python -m eval.etiket_dogrulama --olustur 1 --gemini <sonuc.json> --groq <sonuc.json>
    python -m eval.etiket_dogrulama --denetle 1
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval import hakem, ornekleme, puanlama

ETIKET_DIR = ornekleme.ETIKET_DIR
ETIKETLER = ("dogru", "kismen_dogru", "yanlis", "degerlendirilemez")
UYARI = ("> **Bağımsız etiketleme:** Etiketleri yalnız siz verin. ChatGPT, Claude ya da başka bir yapay zekâdan görüş "
         "almayın; hakem sonucuna, otomatik puana ve anahtar dosyasına bakmayın. Emin değilseniz gerekçeye yazın.\n\n")


def parca_of(b: dict) -> int:
    return 3 if b["katman"] == "analiz" else (1 if b["sira"] <= 10 else 2)


def yollar(parca: int, dizin: Path) -> tuple[Path, Path, Path]:
    return tuple(dizin / f"dogrulama_{parca}_{ad}" for ad in ("formu.md", "anahtar.json", "etiketleri.json"))


def olustur(parca: int, sonuclar: dict[str, dict], dizin: Path = ornekleme.ETIKET_DIR, plan: dict | None = None
            ) -> tuple[list[Path], list[dict]]:
    plan = plan or json.loads(ornekleme.PLAN_PATH.read_text(encoding="utf-8"))
    hedef = yollar(parca, dizin)
    for y in hedef:
        if y.exists():
            raise SystemExit(f"Durduruldu: {y.name} zaten var; üzerine yazılmaz.")
    kayit = {s: {r["id"]: r for r in res["vakalar"]} for s, res in sonuclar.items()}
    istenen = [b for b in plan["dogrulama"] if parca_of(b) <= parca]
    yok = [b["birim_id"] for b in istenen
           if kayit.get(b["saglayici"], {}).get(b["vaka"], {}).get("durum", "calistirilmadi") == "calistirilmadi"]
    if yok:      # yarım koşu "cevap yok" sayılmaz; yoksa yedek kuralı gereksiz yere işlerdi
        raise SystemExit(f"Durduruldu: şu birimler henüz koşmadı: {', '.join(yok)}")
    cozum = ornekleme.dogrulama_birimlerini_coz(plan, sonuclar)
    bu = [(b, c) for b, c in zip(plan["dogrulama"], cozum, strict=True) if parca_of(b) == parca]
    data = puanlama.eval_set()
    cases = {c["id"]: c for c in data["vakalar"]}
    parcalar = hakem.parca_metinleri(data)
    birimler = []
    for _, c in bu:
        if c["birim_id"] is None:
            continue
        vid, s = c["birim_id"].split("@")
        g = hakem.girdi_olustur(cases[vid], kayit[s][vid], parcalar)
        if g is None:
            raise SystemExit(f"Durduruldu: {c['birim_id']} için hakem girdisi kurulamadı.")
        birimler.append((c["birim_id"], g))
    form, anahtar, sablon = ornekleme.etiket_formu(
        birimler, plan["tohum"] + parca, hakem.rubrik_yukle(),
        f"Doğrulama kümesi (D), {parca}. parça — bağımsız insan etiketi formu")
    baslik, govde = form.split("\n\n", 1)
    anahtar["birim_cozumu"] = [c for _, c in bu]
    sablon["parca"] = parca
    for e in sablon["etiketler"]:
        e["etiketleme_yontemi"] = None      # öğrenci doldurur: "bagimsiz_insan"
    dizin.mkdir(parents=True, exist_ok=True)
    hedef[0].write_text(puanlama.sanitize_text(f"{baslik}\n\n{UYARI}{govde}"), encoding="utf-8")
    for y, v in ((hedef[1], anahtar), (hedef[2], sablon)):
        y.write_text(json.dumps(v, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return list(hedef), [c for _, c in bu]


def denetle(parca: int, dizin: Path = ornekleme.ETIKET_DIR) -> list[str]:
    """Etiket dosyasındaki eksikler (boş liste: hazır). Etiketin doğruluğu hakkında bir şey söylemez."""
    _, a, e = (y for y in yollar(parca, dizin))
    beklenen = set(json.loads(a.read_text(encoding="utf-8"))["form_id_birim"])
    d = json.loads(e.read_text(encoding="utf-8"))
    sorun = [] if {x["form_id"] for x in d["etiketler"]} == beklenen and len(d["etiketler"]) == len(beklenen) \
        else ["form kimlikleri anahtarla uyuşmuyor"]
    for x in d["etiketler"]:
        if x.get("etiket") not in ETIKETLER:
            sorun.append(f"{x['form_id']}: etiket eksik ya da geçersiz")
        elif not (x.get("gerekce") or "").strip():
            sorun.append(f"{x['form_id']}: gerekçe eksik")
        elif x.get("etiketleme_yontemi") != "bagimsiz_insan":
            sorun.append(f"{x['form_id']}: etiketleme_yontemi 'bagimsiz_insan' değil")
    return sorun + [f"{k} boş" for k in ("etiketleyen", "tarih") if not d.get(k)] + (
        [] if d.get("kesin") is True else ["kesin: true değil"])


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m eval.etiket_dogrulama")
    m = p.add_mutually_exclusive_group(required=True)
    m.add_argument("--olustur", type=int, choices=(1, 2, 3))
    m.add_argument("--denetle", type=int, choices=(1, 2, 3))
    p.add_argument("--gemini", type=Path)
    p.add_argument("--groq", type=Path)
    a = p.parse_args(argv)
    if a.denetle:
        sorun = denetle(a.denetle)
        print("\n".join(sorun) or "Etiketler tamam.")
        return 1 if sorun else 0
    if not (a.gemini and a.groq):
        p.error("--olustur için --gemini ve --groq sonuç dosyaları gerekir")
    sonuclar = {s: json.loads(y.read_text(encoding="utf-8")) for s, y in (("gemini", a.gemini), ("groq", a.groq))}
    dosyalar, cozum = olustur(a.olustur, sonuclar)
    for y in dosyalar:
        print("Yazıldı:", y.name)
    # Hangi birimin yerine yedek geçtiği formu etiketleyecek kişiye gösterilmez; yalnız sayı yazılır.
    print(f"{sum(c['birim_id'] is not None for c in cozum)}/{len(cozum)} birim; "
          f"{sum(c['sonuc'] != 'kullanildi' for c in cozum)} birimde yedek/eksik (ayrıntı anahtar dosyasında).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
