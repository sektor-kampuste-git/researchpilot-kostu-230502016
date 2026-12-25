"""Ölçülen token × resmî fiyat: istek başına ve aylık maliyet tablosu (PÖ §3 bileşen 5). Ağ kullanmaz.

    python scripts/maliyet_hesapla.py                          # tabloyu yazdırır
    python scripts/maliyet_hesapla.py --kullanici 200 --soru 40
    python scripts/maliyet_hesapla.py --olcum-guncelle gemini-3.5-flash-lite=eval/sonuclar/2026-12-23_gemini.json

Token değerleri `olculen_token.json` dosyasındadır: nihai eval koşusundan işlem türüne göre alınan ortalamalar. Puan ya da
cevap metni içermez. Ölçülmeyen işlem için tahmin üretilmez, "ölçülmedi" yazılır.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean

KOK = Path(__file__).resolve().parent
OLCUM = KOK / "olculen_token.json"
ISLEMLER = {"qa": "Soru-cevap", "analiz": "Tek makale analizi (11 alan)", "karsilastirma": "Karşılaştırma (analizler hazırken)"}
GOMME = "gemini-embedding-001"
KARAKTER_PER_TOKEN = 3       # varsayım: gömme token'ı ölçülmedi; Türkçe için temkinli
MAKALE_KARAKTERI = 32_000    # örnek derlemdeki 6 makalenin ortalaması (191.446 / 6)
DERLEM_KARAKTERI = 191_446
ORTUSME = 1.15               # varsayım: parça örtüşmesi (150 / 900) metni yaklaşık bu kadar büyütür


def oku(yol: Path) -> dict:
    return json.loads(yol.read_text(encoding="utf-8"))


def olcum_cikar(sonuc: dict) -> dict:
    """Eval sonucundan işlem türü başına ortalama token. Yalnız `kullanim` okunur; puanlara bakılmaz."""
    gruplar: dict[str, list[dict]] = {}
    for v in sonuc["vakalar"]:
        k = v.get("kullanim") or {}
        if v.get("cikti") and k.get("girdi_token"):
            gruplar.setdefault(v["cikti"]["tur"], []).append(k)
    return {tur: {"n": len(ks), "girdi": round(mean(k["girdi_token"] for k in ks)),
                  "cikti": round(mean(k["cikti_token"] for k in ks)),
                  "istek": round(mean(k["llm_http_istegi"] for k in ks), 2), "tarih": sonuc["meta"]["tarih"]}
            for tur, ks in gruplar.items() if tur in ISLEMLER}


def birim_maliyet(olcum: dict, fiyat: dict) -> float:
    """Bir işlemin USD tutarı; `fiyat` değerleri 1 milyon token başınadır."""
    return (olcum["girdi"] * fiyat["girdi"] + olcum["cikti"] * fiyat["cikti"]) / 1e6


def gomme_maliyeti(karakter: float, fiyat: dict) -> float:
    """Bir metni gömmenin tahmini USD tutarı. Token ölçülmediği için karakter sayısından ve örtüşme payından hesaplanır."""
    return karakter * ORTUSME / KARAKTER_PER_TOKEN * fiyat["girdi"] / 1e6


def usd(x: float, basamak: int = 5) -> str:
    """Tutarı Türkçe yazar: binlik ayırıcı boşluk, ondalık ayırıcı virgül (1 234,50 $)."""
    return f"{x:,.{basamak}f} $".replace(",", " ").replace(".", ",")


def tablo(olcumler: dict, fiyatlar: dict, adet: dict[str, float], kullanici: int, yukleme: float, saatlik: float) -> str:
    """Maliyet tablosunu ve varsayımlarını Markdown olarak kurar.

    `adet` kullanıcı başına aylık işlem sayısı, `yukleme` aylık makale sayısı, `saatlik` başa baş hesabındaki emek ücretidir.
    Ölçülmemiş işlemi olan model için toplam yazılmaz; eksik değer sıfır sayılmaz.
    """
    f = fiyatlar["modeller"]
    out = [f"Fiyat kontrol tarihi: {fiyatlar['kontrol_tarihi']}. Tutarlar ücretli liste fiyatıyla **tahmindir**, fatura değildir.", ""]
    out += ["| İşlem | Model | Ölçüm (n) | Ort. girdi / çıktı token | İstek başına | Kullanıcı başına ay | "
            f"{kullanici} kullanıcı/ay |", "|---|---|---:|---:|---:|---:|---:|"]
    toplamlar, notlar = {}, []
    for model, turler in olcumler.items():
        toplam, eksik = 0.0, []
        for tur, ad in ISLEMLER.items():
            o = turler.get(tur)
            if not o:
                eksik.append(ad)
                out.append(f"| {ad} | `{model}` | — | ölçülmedi | — | — | — |")
                continue
            b = birim_maliyet(o, f[model])
            toplam += b * adet[tur]
            out.append(f"| {ad} | `{model}` | {o['n']} | {o['girdi']} / {o['cikti']} | {usd(b)} | {usd(b * adet[tur], 4)} | "
                       f"{usd(b * adet[tur] * kullanici, 2)} |")
        if eksik:
            notlar.append(f"`{model}` için toplam verilmez: ölçülmeyen işlem var ({', '.join(eksik)}).")
        else:
            toplamlar[model] = toplam
    g = gomme_maliyeti(MAKALE_KARAKTERI, f[GOMME])
    out.append(f"| Yüklenen makalenin gömülmesi (tahmin) | `{GOMME}` | — | ~{round(MAKALE_KARAKTERI * ORTUSME / KARAKTER_PER_TOKEN)} / 0 | "
               f"{usd(g)} | {usd(g * yukleme, 4)} | {usd(g * yukleme * kullanici, 2)} |")
    for model, t in toplamlar.items():
        t += g * yukleme
        out.append(f"| **Toplam** | `{model}` + gömme | | | | **{usd(t, 4)}** | **{usd(t * kullanici, 2)}** |")
        notlar.append(f"Başa baş (`{model}`): saatlik emek {saatlik:g} $ varsayılırsa, aracın kullanıcı başına ayda "
                      f"{t / saatlik * 3600:.0f} saniye kazandırması model maliyetini karşılar. Kazandırılan süre ölçülmedi; "
                      "bu bir getiri iddiası değildir.")
    out += ["", "**Varsayımlar (ölçüm değil):** kullanıcı başına ayda " + ", ".join(
        f"{adet[t]:g} {a}" for t, a in (("qa", "soru"), ("analiz", "analiz"), ("karsilastirma", "karşılaştırma")))
        + f", {yukleme:g} yükleme. Gömme token'ı {KARAKTER_PER_TOKEN} karakter = 1 token kabulüyle hesaplandı; "
          "soru metninin gömülmesi ihmal edildi.", ""] + [f"- {n}" for n in notlar]
    return "\n".join(out)


def kaldiraclar(olcum: dict, model: str, fiyatlar: dict, max_tokens: int = 3000) -> str:
    """Ölçülen değerlerden hesaplanan etkiler; üç işlem de ölçülmüş olmalı."""
    f = fiyatlar["modeller"]
    qa, an, kr = (birim_maliyet(olcum[t], f[model]) for t in ISLEMLER)
    soguk = 3 * an + kr
    tavan = max_tokens * f[model]["cikti"] / 1e6
    diger = [m for m in f if m not in (model, GOMME)]
    satirlar = [
        ("Oturum içi analiz önbelleği", f"3 makaleli karşılaştırma {usd(soguk)} yerine {usd(kr)} (%{(1 - kr / soguk) * 100:.0f} az)", "Uygulanıyor"),
        ("Örnek derlemin gömme önbelleği", f"Her yeni oturumda yaklaşık {usd(gomme_maliyeti(DERLEM_KARAKTERI, f[GOMME]))} tasarruf (tahmin)", "Uygulanıyor"),
        ("Çıktı sınırı (`LLM_MAX_TOKENS`)", f"Tek istekte çıktı en fazla {max_tokens} token, yani {usd(tavan)}; ortalama soru-cevabın çıktı bedeli {usd(olcum['qa']['cikti'] * f[model]['cikti'] / 1e6)}", "Uygulanıyor"),
        *[("Model kademesi", f"Aynı token'larla soru-cevap `{m}` ile {usd(birim_maliyet(olcum['qa'], f[m]))}, `{model}` ile {usd(qa)}. Her model farklı token üretir; kalite farkı bu hesapta yok", "Yedek sağlayıcı olarak var; maliyete göre yönlendirme yok") for m in diger],
        ("Sağlayıcının istem önbelleği", "Hesaplanmadı: kaynak parçaları her soruda değişiyor, yalnız sistem istemi ortak", "Uygulanmıyor"),
    ]
    return "\n".join(["| Kaldıraç | Hesaplanan etki | Durum |", "|---|---|---|", *(f"| {a} | {b} | {c} |" for a, b, c in satirlar)])


def main(argv=None) -> int:
    """Tabloyu yazdırır. `--olcum-guncelle` verilirse ayrıca `olculen_token.json` dosyasını günceller."""
    p = argparse.ArgumentParser(description="Maliyet tablosu")
    p.add_argument("--kullanici", type=int, default=1000)
    p.add_argument("--soru", type=float, default=20)
    p.add_argument("--analiz", type=float, default=3)
    p.add_argument("--karsilastirma", type=float, default=1)
    p.add_argument("--yukleme", type=float, default=2)
    p.add_argument("--saatlik", type=float, default=5, help="Başa baş hesabı için varsayılan saatlik emek (USD)")
    p.add_argument("--olcum-guncelle", nargs="+", metavar="MODEL=SONUC.json")
    a = p.parse_args(argv)
    olcumler = oku(OLCUM) if OLCUM.exists() else {}
    if a.olcum_guncelle:
        for x in a.olcum_guncelle:
            model, _, yol = x.partition("=")
            olcumler[model] = {**olcumler.get(model, {}), **olcum_cikar(oku(Path(yol)))}
        OLCUM.write_text(json.dumps(olcumler, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    fiyatlar = oku(KOK / "fiyatlar.json")
    print(tablo(olcumler, fiyatlar, {"qa": a.soru, "analiz": a.analiz, "karsilastirma": a.karsilastirma},
                a.kullanici, a.yukleme, a.saatlik))
    for model, o in olcumler.items():
        if set(ISLEMLER) <= set(o):
            print(f"\n**Kaldıraçlar (`{model}`)**\n\n{kaldiraclar(o, model, fiyatlar)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
