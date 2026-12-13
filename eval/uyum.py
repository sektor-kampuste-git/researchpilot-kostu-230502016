"""İnsan–hakem uyum ölçümü ve üç puanın birleştirilmesi (EVAL_PLAN §16.5). Ağ kullanmaz.

Ölçüler (yalnızca D kümesiyle raporlanır; A/B ayrı satırda):
- yüzde uyum, Cohen kappa (3 sınıf) ve ikili kappa (dogru / dogru_degil)
- kappa için tohumlu bootstrap %95 güven aralığı (küçük örneklemde belirsizliği göstermek için)
- karışıklık matrisi (satır: insan, sütun: hakem)
- sağlayıcı bazında yanlılık: hakemin 'dogru' oranı – insanın 'dogru' oranı; sıra puanı farkı
  (yanlis=0, kismen_dogru=1, dogru=2); hakemin insandan cömert / katı olduğu birim sayısı

'degerlendirilemez' insan etiketleri ve hakem hatası olan birimler hesaplamaya girmez; sayıları ayrıca verilir.

Rapor girdisi (§16.19): teknik doğrulama çıktıları HİÇBİR rapora girmez; kalibrasyon (dondurma sonrası) ve nihai
raporlar yalnız `taslak = False` sonuçları kullanır (`rapor_girdisi`). Sağlayıcı bazında sonuçlar ayrı verilir; ancak
sağlayıcılar arası fark tek başına hakem yanlılığının kanıtı sayılmaz (`SAGLAYICI_NOTU`).
"""
from __future__ import annotations

import random
from collections.abc import Mapping, Sequence

KARARLAR = ("dogru", "kismen_dogru", "yanlis")
SIRA = {"yanlis": 0, "kismen_dogru": 1, "dogru": 2}
TOHUM = 20261213


def karisiklik_matrisi(insan: Sequence[str], hakem: Sequence[str], etiketler=KARARLAR) -> dict[str, dict[str, int]]:
    m = {a: {b: 0 for b in etiketler} for a in etiketler}
    for a, b in zip(insan, hakem, strict=True):
        m[a][b] += 1
    return m


def yuzde_uyum(a: Sequence[str], b: Sequence[str]) -> float | None:
    return sum(x == y for x, y in zip(a, b, strict=True)) / len(a) if a else None


def cohen_kappa(a: Sequence[str], b: Sequence[str], etiketler=KARARLAR) -> float | None:
    """κ = (p_o − p_e) / (1 − p_e). Beklenen uyum 1 ise (tek sınıf) tanımsız → None."""
    n = len(a)
    if n == 0:
        return None
    po = yuzde_uyum(a, b)
    pe = sum((list(a).count(e) / n) * (list(b).count(e) / n) for e in etiketler)
    return None if pe == 1 else (po - pe) / (1 - pe)


def ikili(etiketler: Sequence[str]) -> list[str]:
    return ["dogru" if e == "dogru" else "dogru_degil" for e in etiketler]


def kappa_guven_araligi(a: Sequence[str], b: Sequence[str], *, etiketler=KARARLAR, tekrar: int = 2000,
                        tohum: int = TOHUM) -> tuple[float, float] | None:
    """Yüzdelik bootstrap %95 aralığı. Tanımsız örneklemler atlanır."""
    if len(a) < 2:
        return None
    rng = random.Random(tohum)
    idx = range(len(a))
    vals = []
    for _ in range(tekrar):
        s = [rng.choice(idx) for _ in idx]
        k = cohen_kappa([a[i] for i in s], [b[i] for i in s], etiketler)
        if k is not None:
            vals.append(k)
    if not vals:
        return None
    vals.sort()
    return vals[int(0.025 * (len(vals) - 1))], vals[int(0.975 * (len(vals) - 1))]


def saglayici_yanliligi(kayitlar: Sequence[Mapping]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for s in sorted({k["saglayici"] for k in kayitlar}):
        g = [k for k in kayitlar if k["saglayici"] == s]
        n = len(g)
        fark = [SIRA[k["hakem"]] - SIRA[k["insan"]] for k in g]
        out[s] = {
            "n": n,
            "insan_dogru_orani": sum(k["insan"] == "dogru" for k in g) / n,
            "hakem_dogru_orani": sum(k["hakem"] == "dogru" for k in g) / n,
            "dogru_orani_farki": (sum(k["hakem"] == "dogru" for k in g) - sum(k["insan"] == "dogru" for k in g)) / n,
            "ortalama_sira_farki": sum(fark) / n,
            "hakem_comert": sum(f > 0 for f in fark),
            "hakem_kati": sum(f < 0 for f in fark),
            "uyum": yuzde_uyum([k["insan"] for k in g], [k["hakem"] for k in g]),
        }
    return out


SAGLAYICI_NOTU = ("Sağlayıcı bazındaki sonuçlar betimseldir. Sağlayıcılar arasındaki puan ya da uyum farkı tek başına "
                  "hakem yanlılığının kanıtı DEĞİLDİR: cevap kalitesi, vaka karışımı ve küçük n farkı da açıklayabilir. "
                  "Yanlılık yorumu yalnız aynı birimlerde hakem − insan farkı üzerinden ve belirsizlikle birlikte yapılır.")


def rapor_girdisi(sonuc: Mapping, *, nihai: bool = True) -> list[dict]:
    """Hakem sonuç dosyasını rapora alır: {'birim_id','hakem'} (hakem kararı yoksa None).
    Teknik doğrulama → her zaman ValueError. nihai=True (kalibrasyon ve nihai rapor) → taslak ya da taslak bilgisi
    olmayan sonuç ValueError. nihai=False yalnız taslak ayar incelemesi içindir."""
    m = sonuc.get("meta") or {}
    if m.get("teknik_dogrulama"):
        raise ValueError("Teknik doğrulama sonucu rapora alınmaz.")
    if nihai and m.get("taslak") is not False:
        raise ValueError("Taslak (ya da taslak durumu bilinmeyen) sonuç kalibrasyon/nihai rapora alınmaz.")
    return [{"birim_id": b["vaka_id"],
             "hakem": (b.get("hakem") or {}).get("karar") if b.get("hakem_durumu") == "tamam" else None}
            for b in sonuc.get("birimler", [])]


def saglayici_bazinda(kayitlar: Sequence[Mapping]) -> dict[str, dict]:
    """Her sağlayıcı için ayrı uyum özeti (yalnız geçerli birimler)."""
    out = {}
    for s in sorted({k["saglayici"] for k in kayitlar}):
        g = [k for k in kayitlar if k["saglayici"] == s]
        a, b = [k["insan"] for k in g], [k["hakem"] for k in g]
        out[s] = {"n": len(g), "yuzde_uyum": yuzde_uyum(a, b), "kappa": cohen_kappa(a, b),
                  "karisiklik_matrisi": karisiklik_matrisi(a, b)}
    return out


def uyum_raporu(kayitlar: Sequence[Mapping]) -> dict:
    """kayitlar: {'birim_id','saglayici','insan','hakem'}; insan 'degerlendirilemez' ya da hakem None olabilir."""
    gecerli = [k for k in kayitlar if k.get("insan") in KARARLAR and k.get("hakem") in KARARLAR]
    a, b = [k["insan"] for k in gecerli], [k["hakem"] for k in gecerli]
    return {
        "n_toplam": len(kayitlar),
        "n_gecerli": len(gecerli),
        "n_insan_degerlendirilemez": sum(k.get("insan") == "degerlendirilemez" for k in kayitlar),
        "n_hakem_sonucu_yok": sum(k.get("hakem") not in KARARLAR for k in kayitlar),
        "yuzde_uyum": yuzde_uyum(a, b),
        "kappa": cohen_kappa(a, b),
        "kappa_ga95": kappa_guven_araligi(a, b),
        "ikili_kappa": cohen_kappa(ikili(a), ikili(b), ("dogru", "dogru_degil")),
        "karisiklik_matrisi": karisiklik_matrisi(a, b),
        "saglayici_yanliligi": saglayici_yanliligi(gecerli) if gecerli else {},
        "saglayici_bazinda": saglayici_bazinda(gecerli) if gecerli else {},
        "saglayici_notu": SAGLAYICI_NOTU,
    }


def birlestir(otomatik: Mapping[str, str], insan: Mapping[str, str], hakem: Mapping[str, str]) -> list[dict]:
    """Üç kaynak AYRI alanlarda yan yana; hiçbiri diğerini değiştirmez. Eksik olan None kalır."""
    birimler = sorted(set(otomatik) | set(insan) | set(hakem))
    return [{"birim_id": b, "otomatik_kural": otomatik.get(b), "insan_etiketi": insan.get(b),
             "llm_hakem": hakem.get(b)} for b in birimler]
