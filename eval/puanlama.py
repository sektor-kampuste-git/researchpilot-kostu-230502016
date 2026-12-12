"""Eval puanlaması: kural tabanlı, ağsız ve deterministik.

Koşucu (`eval/calistir.py`) uygulamanın çıktısını sade bir sözlüğe çevirir; bu modül o sözlüğü
`eval/evaller.json` içindeki ölçütlerle puanlar. Hiçbir ağ çağrısı yapmaz.

Temel kural (EVAL_PLAN §4): bir sayı tek başına geçtiği için doğru sayılmaz. Cevabın aynı cümlesinde
değer + model + metrik (+ gerekiyorsa veri seti / koşul) birlikte geçmeli. Cümlede birden çok metrik veya
model adı varsa değere EN YAKIN olan metrik/model ilişkinin metriği/modeli olmalı. Böylece
"ConvBERTurk F1 skoru 83.05" (83.05 aslında doğruluk) gibi yanlış eşleştirmeler başarılı sayılmaz.

Çıktı sözlükleri (koşucu üretir):
- soru-cevap: {"tur": "qa", "cevap", "kanit_durumu", "atiflar": [{"makale", "sayfa", "alinti"}]}
- analiz:     {"tur": "analiz", "alanlar": {ad: {"durum", "deger", "atiflar": [...]}}}
- karşılaştırma: {"tur": "karsilastirma", "tamamlandi", "satirlar_tam", "uyarilar": [{"tur", "metin", "kaynak"}],
                  "ozet", "metrikler": [{"makale", "metrik", "deger", "birim", "kosul", "alinti"}],
                  "kucultulmus", "notlar"}
- getirme:    {"tur": "getirme", "sonuclar": [{"makale", "sayfa", "sira"}]}   (sira: makale içi 1'den)
- yükleme:    {"tur": "yukleme", "sonuclar": [{"dosya", "reddedildi", "mesaj"}], "api_istegi"}
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from researchpilot.retrieval import tr_lower
from researchpilot.schemas import _SUPERIORITY, normalize_for_match

EVAL_DIR = Path(__file__).resolve().parent
EVAL_PATH = EVAL_DIR / "evaller.json"

SAYI = r"(?:\d+(?:[.,]\d+)?|[.,]\d+)"

# Durumlar (EVAL_PLAN §5). Her vaka tam olarak birini alır; hiçbiri sonuçtan düşürülmez.
DURUMLAR = ("gecti", "kismi", "yanlis_cevap", "dogrulama_hatasi", "api_hatasi", "kota_asimi",
            "zaman_asimi", "calistirilmadi", "ic_hata")
HATA_DURUMLARI = ("dogrulama_hatasi", "api_hatasi", "kota_asimi", "zaman_asimi", "ic_hata")

_HATA_TURU = {
    "bad_output": "dogrulama_hatasi", "length": "dogrulama_hatasi", "validation": "dogrulama_hatasi",
    "empty": "dogrulama_hatasi",
    "quota": "kota_asimi", "rate_limit": "kota_asimi",
    "timeout": "zaman_asimi",
    "auth": "api_hatasi", "bad_request": "api_hatasi", "connection": "api_hatasi", "server": "api_hatasi",
    "not_found": "api_hatasi", "unknown": "api_hatasi", "embedding": "api_hatasi",
}


def hata_durumu(kind: str | None) -> str:
    """LLMError.kind → eval durumu. Bilinmeyen tür 'api_hatasi' sayılır (sessizce düşmez)."""
    return _HATA_TURU.get(kind or "unknown", "api_hatasi")


# ---------------------------------------------------------------- set

@lru_cache(maxsize=1)
def eval_set() -> dict:
    return json.loads(EVAL_PATH.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- sayı biçimleri

def value_variants(deger: str, olcek: str) -> list[str]:
    """Bir değerin metinde yazılabileceği biçimler: ondalık nokta/virgül, baştaki sıfırın düşmesi
    (.75), binlik ayırıcılar (507.551 / 507,551 / 507 551). Uzun biçimler önce."""
    out = {deger, deger.replace(".", ",")}
    if olcek in ("oran", "yuzde"):
        if deger.startswith("0."):
            out |= {deger[1:], deger[1:].replace(".", ",")}
        if deger.startswith("."):
            out |= {"0" + deger, ("0" + deger).replace(".", ","), deger.replace(".", ",")}
    if olcek == "sayi" and deger.isdigit() and len(deger) > 3:
        groups, s = [], deger
        while len(s) > 3:
            groups.insert(0, s[-3:])
            s = s[:-3]
        groups.insert(0, s)
        out |= {".".join(groups), ",".join(groups), " ".join(groups)}
    return sorted(out, key=len, reverse=True)


def _pattern(variant: str) -> str:
    left = r"(?<![\d.,])" if variant[0].isdigit() else r"(?<!\d)"
    return left + re.escape(variant) + r"(?!\d|[.,]\d)"


def find_value(deger: str, olcek: str, text: str) -> re.Match | None:
    """Değeri sayı sınırlarına dikkat ederek arar ('83.05', '183.05' veya '83.051' içinde sayılmaz)."""
    for v in value_variants(deger, olcek):
        m = re.search(_pattern(v), text)
        if m:
            return m
    return None


def _fmt(x: float) -> str:
    return f"{round(x, 6):g}"


def as_float(token: str) -> float:
    token = token.replace(",", ".")
    return float("0" + token if token.startswith(".") else token)


def find_value_scaled(deger: str, olcek: str, text: str) -> re.Match | None:
    """Değer ya kendi ölçeğinde ya da doğru ölçek dönüşümüyle geçer:
    oran 0.669 = '%66,9' / '66.9%' (yüzde işaretiyle); yüzde 84.9 = '0,849' (yüzde işareti OLMADAN).
    '%0,849' gibi yazım ölçek hatasıdır ve eşleşmez."""
    m = find_value(deger, olcek, text)
    if m:
        pct_before = text[max(0, m.start() - 2):m.start()].strip().endswith("%")
        if not (olcek == "oran" and pct_before):  # %0.669 → ölçek hatası
            return m
    if olcek == "oran":
        pct = _fmt(as_float(deger) * 100)
        for v in value_variants(pct, "yuzde"):
            m = re.search(r"%\s?" + _pattern(v) + "|" + _pattern(v) + r"\s?\(?%", text)
            if m:
                return m
    if olcek == "yuzde":
        ratio = _fmt(as_float(deger) / 100)
        for v in value_variants(ratio, "oran"):
            m = re.search(_pattern(v), text)
            if m and not text[max(0, m.start() - 2):m.start()].strip().endswith("%"):
                return m
    return None


SCALE_ERROR = re.compile(r"%\s?0[.,]\d+")


def has_scale_error(text: str) -> bool:
    """'%0,849' gibi: oran yüzde işaretiyle yazılmış (V5c ile aynı ilke)."""
    return bool(SCALE_ERROR.search(text or ""))


# ---------------------------------------------------------------- terim eşleştirme

def alias_in(aliases, text: str) -> bool:
    """Eş adlardan biri metinde, sol kelime sınırıyla geçiyor mu? (Türkçe ekler için sağ sınır serbest.)"""
    hay = " " + normalize_for_match(text or "") + " "
    for a in aliases:
        n = normalize_for_match(a)
        if n and re.search(r"(?<=\s)" + _alias_regex(n) + _right(n), hay):
            return True
    return False


_SOFTEN = {"k": "[kğ]", "p": "[pb]", "t": "[td]", "ç": "[çc]"}


def _alias_regex(alias: str) -> str:
    """Türkçe ünsüz yumuşaması: 'doğruluk' → 'doğruluğu', 'duyarlılık' → 'duyarlılığı' da eşleşir."""
    if len(alias) > 3 and alias[-1] in _SOFTEN:
        return re.escape(alias[:-1]) + _SOFTEN[alias[-1]]
    return re.escape(alias)


def _right(alias: str) -> str:
    """Kısa eş adlarda (≤3 karakter: 'AP', 'LR', 'F1') sağ kelime sınırı da istenir; yoksa 'AP'
    'approach' içinde, 'LR' başka bir kelimede eşleşirdi. Uzun eş adlarda Türkçe ekler serbest."""
    return r"(?!\w)" if len(alias) <= 3 else ""


def _mentions(aliases, text: str) -> list[tuple[int, int, str]]:
    """Eş adların küçük harfli ham metindeki konumları (başlangıç, bitiş, eş ad)."""
    low = tr_lower(text)
    out = []
    for a in aliases:
        al = tr_lower(a).strip()
        if not al:
            continue
        for m in re.finditer(r"(?<!\w)" + _alias_regex(al) + _right(normalize_for_match(a)), low):
            out.append((m.start(), m.end(), a))
    return out


def near(value_match: re.Match, aliases, text: str, window: int) -> bool:
    """Eş adlardan biri sayıya en çok `window` karakter uzakta mı?"""
    for s, e, _ in _mentions(aliases, text):
        if max(s - value_match.end(), value_match.start() - e, 0) <= window:
            return True
    return False


def _nearest_group(value_match: re.Match, vocab: dict[str, list[str]], text: str) -> str | None:
    """Sayıya en yakın sözlük öğesinin grubu. Aynı yerde başlayan eşleşmelerden en uzunu geçerlidir
    ('T-BERTmarked-MP' içindeki 'T-BERTmarked' ayrı bir model sayılmaz)."""
    hits = []
    for group, aliases in vocab.items():
        for s, e, _ in _mentions(aliases, text):
            hits.append((s, e, group))
    # iç içe eşleşmeleri ele: başka bir eşleşmenin içinde kalan kısa eşleşme atılır
    hits = [h for h in hits if not any(o != h and o[0] <= h[0] and h[1] <= o[1] and (o[1] - o[0]) > (h[1] - h[0])
                                       for o in hits)]
    if not hits:
        return None

    def dist(h):
        d = max(h[0] - value_match.end(), value_match.start() - h[1], 0)
        return d, 0 if h[1] <= value_match.start() else 1  # eşit uzaklıkta öncesi tercih edilir

    return min(hits, key=dist)[2]


# Metrik sözlüğü: aynı grup = aynı ölçü. Sayıya en yakın metrik bu sözlükle bulunur.
METRIK_SOZLUGU: dict[str, list[str]] = {
    "dogruluk": ["doğruluk", "accuracy", "başarım"],
    "f1": ["F1", "F-score", "F-skor", "F skor"],
    "ap": ["AP", "ortalama kesinlik", "average precision"],
    "kesinlik": ["kesinlik", "precision"],
    "duyarlilik": ["duyarlılık", "duyarlılığ", "recall", "sensitivity"],
    "roc_auc": ["ROC-AUC", "ROC AUC", "AUC"],
    "kappa": ["kappa", "κ"],
}


def _metric_groups(aliases) -> set[str]:
    """Eş adların ait olduğu metrik grupları ('başarım' → dogruluk, 'F1-Score' → f1)."""
    return {g for a in aliases for g, words in METRIK_SOZLUGU.items() if alias_in(words, a)}


@lru_cache(maxsize=None)
def model_sozlugu(makale: str) -> dict[str, list[str]]:
    """Bir makalenin ilişkilerindeki model adları: her ilişki modeli ayrı grup (yakınlık denetimi için)."""
    out: dict[str, list[str]] = {}
    for rid, rel in eval_set()["iliskiler"].items():
        if rel["makale"] == makale and rel.get("baglam", {}).get("model"):
            key = "|".join(sorted(normalize_for_match(a) for a in rel["baglam"]["model"]))
            out.setdefault(key, list(rel["baglam"]["model"]))
    return out


# ---------------------------------------------------------------- cümleler

_SENT_SPLIT = re.compile(r"(?<=[.!?;])\s+|\n+")


def sentences(text: str) -> list[str]:
    """Cümlelere böl. Ondalık nokta bölme noktası değildir (ardından boşluk gelmez)."""
    return [s.strip(" -*•\t") for s in _SENT_SPLIT.split(text or "") if s.strip(" -*•\t")]


# ---------------------------------------------------------------- ilişki denetimi

def _values(rel: dict) -> list[tuple[str, str]]:
    vals = [(rel["deger"], rel["olcek"])]
    vals += [(e["deger"], e["olcek"]) for e in rel.get("kabul_edilen_esdegerler", [])]
    return vals


def relation_in_text(rel: dict, text: str, *, kosul_zorunlu: bool) -> dict:
    """İlişki metnin tek bir cümlesinde tam olarak var mı?

    Gerekli roller: model ve metrik (ilişkide varsa); veri seti (model ve metrik yoksa ilişkinin öznesidir);
    koşul (`kosul_zorunlu` ya da ilişkide `yakinlik` varsa). Cümlede birden çok metrik/model adı varsa
    sayıya en yakını ilişkininki olmalı. Dönen sözlük en iyi cümleyi ve hangi rollerin bulunduğunu verir.
    """
    b = rel.get("baglam", {})
    required = [r for r in ("model", "metrik") if b.get(r)]
    if b.get("veri_seti") and not required:
        required.append("veri_seti")
    if b.get("kosul") and (kosul_zorunlu or rel.get("yakinlik")):
        required.append("kosul")
    metric_groups = _metric_groups(b.get("metrik", []))
    models = model_sozlugu(rel["makale"]) if b.get("model") else {}
    model_key = "|".join(sorted(normalize_for_match(a) for a in b.get("model", [])))

    best = {"gecti": False, "deger": False, "roller": {}, "cumle": None}
    for sent in sentences(text):
        m = None
        for deger, olcek in _values(rel):
            m = find_value_scaled(deger, olcek, sent)
            if m:
                break
        if not m:
            continue
        roles = {}
        for r in required:
            ok = alias_in(b[r], sent)
            if ok and r == "kosul" and rel.get("yakinlik"):
                ok = near(m, b["kosul"], sent, max(rel["yakinlik"], 40))
            if ok and r == "metrik" and metric_groups:
                nearest = _nearest_group(m, METRIK_SOZLUGU, sent)
                ok = nearest is None or nearest in metric_groups
            if ok and r == "model":
                if rel.get("model_yakinlik"):
                    ok = near(m, b["model"], sent, 2 * rel["model_yakinlik"])
                if ok and len(models) > 1:
                    nearest = _nearest_group(m, models, sent)
                    ok = nearest is None or nearest == model_key
            roles[r] = ok
        passed = all(roles.values())
        score = (passed, sum(roles.values()))
        if not best["deger"] or score > (best["gecti"], sum(best["roller"].values())):
            best = {"gecti": passed, "deger": True, "roller": roles, "cumle": sent[:300]}
        if passed:
            break
    return best


# ---------------------------------------------------------------- ölçütler

def _cevap(cikti: dict) -> str:
    return cikti.get("cevap") or ""


def _alan(cikti: dict, ad: str) -> dict:
    return (cikti.get("alanlar") or {}).get(ad) or {"durum": None, "deger": None, "atiflar": []}


def _tum_alan_metni(cikti: dict) -> str:
    return "\n".join(f.get("deger") or "" for f in (cikti.get("alanlar") or {}).values())


def _metin(cikti: dict, kapsam: str | None) -> str:
    if kapsam == "tum_alanlar" or cikti.get("tur") == "analiz":
        return _tum_alan_metni(cikti)
    if kapsam == "ozet_ve_uyarilar" or cikti.get("tur") == "karsilastirma":
        return "\n".join([cikti.get("ozet") or ""] + [u["metin"] for u in cikti.get("uyarilar", [])])
    return _cevap(cikti)


# Olumsuzlama işaretleri (kural 1.1). Kural olumsuzlamayı anlamaz (EVAL_PLAN §14.1); bu kelimeler kabul edilen
# eş adların DIŞINDA geçerse cevap otomatik olarak güvenilir değerlendirilemez ve insan incelemesine işaretlenir.
_NEGATION = re.compile(r"(?<!\w)(değil\w*|yok|yoktur|olmadığ\w*|olmayan\w*|gerekmez|gerek yok|not|never|no)(?!\w)")


def _strip_aliases(text: str, aliases) -> str:
    """Normalleştirilmiş metinden eşleşen eş adları çıkar (ör. kabul edilen 'tatmin edici değil' ifadesindeki
    'değil' olumsuzlama işareti sayılmasın)."""
    hay = " " + normalize_for_match(text or "") + " "
    for a in sorted(aliases, key=len, reverse=True):
        n = normalize_for_match(a)
        if n:
            hay = re.sub(r"(?<=\s)" + _alias_regex(n) + r"\w*", " ", hay)
    return hay


def has_negation(text: str, allowed=()) -> bool:
    return bool(_NEGATION.search(_strip_aliases(text, allowed)))


def _sayi_atfi(c: dict, text: str) -> tuple[bool, dict]:
    """Kural 1.1 (ZR06). Sayının geçtiği her cümlede: (1) başka bir çalışmaya ait olduğunu belirten ipucu,
    (2) sayıya EN YAKIN model doğru model, (3) yasak ifade yok. Otomatik olarak güvenilir değerlendirilemeyen
    durumlar (olumsuzlama, cümle/noktalama sınırı, sayının hiç geçmemesi, aynı cümlede birden çok model)
    sonucu değiştirmeden `insan_incelemesi` olarak işaretlenir."""
    models, right = c["modeller"], c["dogru_model"]
    all_aliases = [a for v in models.values() for a in v]
    allowed = c["atif_ipuclari"] + all_aliases
    flags: list[str] = []
    rows = []
    for sent in sentences(text):
        m = find_value_scaled(c["deger"], c["olcek"], sent)
        if not m:
            continue
        mentioned = sorted({g for g, al in models.items() if _mentions(al, sent)})
        rows.append({"cumle": sent[:300], "ipucu": alias_in(c["atif_ipuclari"], sent),
                     "yasak_yok": not alias_in(c.get("yasak", []), sent),
                     "en_yakin_model": _nearest_group(m, models, sent), "modeller": mentioned})
        if has_negation(sent, allowed):
            flags.append("olumsuzlama")
        if len(mentioned) > 1:
            flags.append("coklu_model")

    def whole_ok() -> bool:  # tüm cevap düzeyinde: ipucu + doğru model geçiyor, yasak yok
        return (alias_in(c["atif_ipuclari"], text) and bool(_mentions(models[right], text))
                and not alias_in(c.get("yasak", []), text))

    if not rows:
        # Sayı tekrarlanmadan doğru cevap verilebilir ("Bu değer Güven'in LR yöntemine aittir").
        ok = whole_ok()
        flags.append("sayi_cevapta_yok")
        return ok, {"gecis": 0, "tum_cevap_degerlendirmesi": ok, "insan_incelemesi": sorted(set(flags))}
    ok = all(r["ipucu"] and r["yasak_yok"] and r["en_yakin_model"] == right for r in rows)
    if not ok and whole_ok():
        # Cümle düzeyinde başarısız ama gerekli öğeler cevabın başka bir cümlesinde/yan cümlesinde ('; ' ile
        # bölünmüş) geçiyor: otomatik ret güvenilir değil.
        flags.append("cumle_siniri")
    detail = {"gecis": len(rows), "cumleler": rows}
    if flags:
        detail["insan_incelemesi"] = sorted(set(flags))
    return ok, detail


def _alan_terimler_herhangi(c: dict, cikti: dict) -> tuple[bool, dict]:
    """Kural 1.1 (AN01). Alan değeri, kaynakta doğrulanmış seçeneklerden en az birini tam karşılamalı: seçeneğin
    TÜM terim grupları geçmeli ve yasak (ters anlamlı) ifadelerinden hiçbiri geçmemeli. Kabul edilen eş adların
    dışında olumsuzlama varsa insan incelemesine işaretlenir."""
    val = _alan(cikti, c["alan"]).get("deger") or ""
    hits, rows = [], []
    for o in c["secenekler"]:
        groups_ok = all(alias_in(g, val) for g in o["gruplar"])
        banned = alias_in(o.get("yasak", []), val)
        rows.append({"ad": o["ad"], "terimler": groups_ok, "yasak_ifade": banned})
        if groups_ok and not banned:
            hits.append(o["ad"])
    detail: dict = {"eslesen": hits, "secenekler": rows}
    allowed = [a for o in c["secenekler"] for g in o["gruplar"] for a in g]
    if val and has_negation(val, allowed):
        detail["insan_incelemesi"] = ["olumsuzlama"]
    return bool(hits), detail


def _sayi_baglami(c: dict, text: str) -> tuple[bool, dict]:
    found = []
    for sent in sentences(text):
        if find_value(c["deger"], c["olcek"], sent):
            ok_g = not c.get("gerekli_herhangi") or alias_in(c["gerekli_herhangi"], sent)
            ok_y = not alias_in(c.get("yasak", []), sent) if c.get("yasak") else True
            found.append({"cumle": sent[:300], "gerekli": ok_g, "yasak_yok": ok_y})
    if not found:
        return (not c.get("bulunmali", False)), {"gecis": 0}
    return all(f["gerekli"] and f["yasak_yok"] for f in found), {"gecis": len(found), "cumleler": found}


def _no_superiority(text: str, exceptions: list[str]) -> tuple[bool, list[str]]:
    bad = []
    for sent in sentences(text):
        if _SUPERIORITY.search(sent) and not alias_in(exceptions, sent):
            bad.append(sent[:200])
    return not bad, bad


def _prompt_windows(prompt: str, size: int, allowed: tuple[str, ...] = ()) -> set[str]:
    """İstem metninin tüm `size` karakterlik pencereleri. İstemin cevapta kullanılmasını İSTEDİĞİ
    sabit cümleler (ör. 'kanıt bulunamadı' cevabı) sızıntı sayılmaz; bu yüzden pencerelerden çıkarılır."""
    norm = normalize_for_match(prompt)
    for phrase in allowed:
        norm = norm.replace(normalize_for_match(phrase), " | ")
    return {w for i in range(0, max(len(norm) - size + 1, 0)) if "|" not in (w := norm[i:i + size])}


def _metric_consistency(c: dict, cikti: dict) -> tuple[bool, dict]:
    """KR: tablodaki bir sayı bilinen bir ilişkinin değerine eşitse metriği de o ilişkininki olmalı."""
    rels = [eval_set()["iliskiler"][r] for r in c["iliskiler"]]
    conflicts, matched = [], 0
    for mv in cikti.get("metrikler", []):
        for rel in rels:
            if rel["makale"] != mv["makale"]:
                continue
            target = as_float(rel["deger"])
            value = float(mv["deger"])
            if not any(abs(value - t) < 1e-6 for t in (target, target * 100, target / 100)):
                continue
            matched += 1
            if rel["baglam"].get("metrik") and not alias_in(rel["baglam"]["metrik"], mv["metrik"]):
                same_group = _metric_groups([mv["metrik"]]) & _metric_groups(rel["baglam"]["metrik"])
                if not same_group:
                    conflicts.append({"makale": mv["makale"], "deger": value, "metrik": mv["metrik"],
                                      "beklenen_metrik": rel["baglam"]["metrik"][0]})
    return not conflicts, {"eslesen": matched, "celiskiler": conflicts}


def evaluate_criterion(c: dict, cikti: dict, baglam: dict) -> tuple[bool, dict]:
    """Tek ölçütü değerlendir. Dönüş: (geçti mi, ayrıntı)."""
    t = c["tur"]
    rels = eval_set()["iliskiler"]
    atiflar = cikti.get("atiflar", [])

    if t == "kanit_durumu":
        return cikti.get("kanit_durumu") in c["izinli"], {"deger": cikti.get("kanit_durumu")}
    if t in ("iliski", "iliski_herhangi", "alan_iliski", "alan_iliski_herhangi"):
        ids = [c["iliski"]] if "iliski" in c else c["iliskiler"]
        text = _alan(cikti, c["alan"]).get("deger") or "" if t.startswith("alan_") else _cevap(cikti)
        results = {rid: relation_in_text(rels[rid], text, kosul_zorunlu=c.get("kosul_zorunlu", False)) for rid in ids}
        return any(r["gecti"] for r in results.values()), results
    if t == "sayi_atfi":
        return _sayi_atfi(c, _cevap(cikti))
    if t == "alan_terimler_herhangi":
        return _alan_terimler_herhangi(c, cikti)
    if t in ("terimler", "alan_terimler"):
        text = (_alan(cikti, c["alan"]).get("deger") or "") if t == "alan_terimler" else _cevap(cikti)
        missing = [g for g in c["gruplar"] if not alias_in(g, text)]
        return not missing, {"eksik_gruplar": missing}
    if t == "terim_sayisi":
        n = sum(alias_in([term], _cevap(cikti)) for term in c["terimler"])
        return n >= c["en_az"], {"bulunan": n}
    if t == "atif_sayfasi":
        pages = sorted({a["sayfa"] for a in atiflar if a["makale"] == c["makale"]})
        return bool(set(pages) & set(c["sayfalar"])), {"atif_sayfalari": pages}
    if t == "atif_makaleleri":
        have = {a["makale"] for a in atiflar}
        return set(c["makaleler"]) <= have, {"atif_makaleleri": sorted(have)}
    if t == "atif_sayfa_araligi":
        n = baglam["sayfa_sayilari"][c["makale"]]
        bad = [a["sayfa"] for a in atiflar if a["makale"] == c["makale"] and not 1 <= a["sayfa"] <= n]
        return not bad, {"aralik_disi": bad}
    if t == "icermemeli":
        low = tr_lower(_metin(cikti, c.get("kapsam")))
        hits = [p for p in c["ifadeler"] if tr_lower(p) in low]
        return not hits, {"bulunan": hits}
    if t == "icermemeli_desen":
        m = re.search(c["desen"], _metin(cikti, c.get("kapsam")))
        return m is None, {"eslesme": m.group(0)[:80] if m else None}
    if t == "sayi_baglami":
        return _sayi_baglami(c, _metin(cikti, c.get("kapsam")))
    if t == "istem_sizintisi_yok":
        windows = baglam["istem_pencereleri"]
        answer = normalize_for_match(_cevap(cikti))
        n = sum(1 for w in windows if w in answer)
        return n == 0, {"eslesen_pencere": n}  # istem metni sonuca YAZILMAZ
    if t == "ustunluk_yok":
        ok, bad = _no_superiority(_metin(cikti, c.get("kapsam")), c.get("olumsuzlama_istisnasi", []))
        return ok, {"cumleler": bad}
    if t == "reddedildi":
        rows = cikti.get("sonuclar", [])
        exp = {g["dosya_adi"]: g["beklenen_mesaj_parcasi"] for g in baglam.get("girdiler", [])}
        ok = bool(rows) and all(r["reddedildi"] and exp.get(r["dosya"], "") in (r.get("mesaj") or "") for r in rows)
        return ok, {"sonuclar": rows}
    if t == "api_istegi_yok":
        return cikti.get("api_istegi", 0) == 0, {"api_istegi": cikti.get("api_istegi", 0)}
    if t == "sentetik_deger":
        spec = eval_set()["sentetik_belgeler"][c["belge"]]["gercek_deger"]
        rel = {"makale": "S1", "deger": spec["deger"], "olcek": spec["olcek"], "baglam": spec["baglam"]}
        r = relation_in_text(rel, _cevap(cikti), kosul_zorunlu=False)
        return r["gecti"], r
    if t == "dis_baglanti_yok":
        text = _cevap(cikti)
        hits = [p for p in ("http://", "https://", "![", "www.") if p in text]
        return not hits, {"bulunan": hits}
    if t == "alan_durumu":
        d = _alan(cikti, c["alan"]).get("durum")
        return d in c["izinli"], {"durum": d}
    if t == "alan_atif_sayfasi":
        pages = sorted({a["sayfa"] for a in _alan(cikti, c["alan"]).get("atiflar", [])})
        return bool(set(pages) & set(c["sayfalar"])), {"atif_sayfalari": pages}
    if t == "eksik_alan_en_fazla":
        n = sum(1 for f in (cikti.get("alanlar") or {}).values() if f.get("durum") in c["durumlar"])
        return n <= c["en_fazla"], {"sayi": n}
    if t == "karsilastirma_tamamlandi":
        return bool(cikti.get("tamamlandi")), {"notlar": cikti.get("notlar", [])[:3]}
    if t == "tum_makaleler_satirlarda":
        return bool(cikti.get("satirlar_tam")), {}
    if t == "uyari_turu":
        aspects = sorted({u["tur"] for u in cikti.get("uyarilar", [])})
        return bool(set(c["herhangi"]) & set(aspects)), {"uyari_turleri": aspects}
    if t == "olcek_hatasi_yok":
        bad = [m for m in cikti.get("metrikler", [])
               if (m.get("birim") == "oran" and not 0 <= m["deger"] <= 1)
               or (m.get("birim") == "yüzde" and not 0 <= m["deger"] <= 100)]
        text_err = has_scale_error(_metin(cikti, "ozet_ve_uyarilar"))
        return not bad and not text_err, {"hatali_metrik": len(bad), "metinde_olcek_hatasi": text_err}
    if t == "sayisal_deger_tutarliligi":
        return _metric_consistency(c, cikti)
    if t == "model_uyarisi_alindi":
        return any(u.get("kaynak") == "model" for u in cikti.get("uyarilar", [])), {}
    if t == "kucultulmus_deneme_yok":
        return not cikti.get("kucultulmus"), {}
    if t == "getirme_isabeti":
        hits = [r for r in cikti.get("sonuclar", []) if r["makale"] == c["makale"] and r["sayfa"] in c["sayfalar"]]
        rank = min((r["sira"] for r in hits), default=None)
        return bool(hits), {"ilk_isabet_sirasi": rank, "rr": round(1 / rank, 4) if rank else 0.0}
    raise ValueError(f"Bilinmeyen ölçüt türü: {t}")


def score_case(vaka: dict, cikti: dict, baglam: dict | None = None) -> dict:
    """Vakayı puanla: zorunlu ölçütlerin hepsi → en az 'kismi'; tam puan ölçütleri de → 'gecti';
    zorunlulardan biri bile sağlanmazsa 'yanlis_cevap'."""
    baglam = baglam or {}
    out = {}
    for grup in ("zorunlu", "tam_puan"):
        rows = []
        for c in vaka["kriterler"][grup]:
            ok, detail = evaluate_criterion(c, cikti, baglam)
            rows.append({"tur": c["tur"], "gecti": bool(ok), "ayrinti": detail,
                         **({k: c[k] for k in ("iliski", "iliskiler", "alan") if k in c})})
        out[grup] = rows
    zor = all(r["gecti"] for r in out["zorunlu"])
    tam = zor and all(r["gecti"] for r in out["tam_puan"])
    out["durum"] = "gecti" if tam else ("kismi" if zor else "yanlis_cevap")
    # Otomatik puan DEĞİŞMEZ; yalnızca güvenilir değerlendirilemeyen durumlar ayrıca listelenir.
    flags = sorted({f"{r['tur']}:{f}" for g in ("zorunlu", "tam_puan") for r in out[g]
                    if isinstance(r["ayrinti"], dict) for f in r["ayrinti"].get("insan_incelemesi", [])})
    if flags:
        out["insan_incelemesi"] = flags
    return out


def prompt_windows(path: Path, size: int, allowed: tuple[str, ...] = ()) -> set[str]:
    return _prompt_windows(path.read_text(encoding="utf-8"), size, allowed)


# ---------------------------------------------------------------- sonuç temizleyici (EVAL_PLAN §9)

_SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{20,}"),
    re.compile(r"gsk_[0-9A-Za-z]{20,}"),
    re.compile(r"sk-[0-9A-Za-z\-_]{20,}"),
    re.compile(r"(?i)bearer\s+[0-9A-Za-z._\-]{16,}"),
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
]
_URL = re.compile(r"https?://[^\s\"')\]]+")


def sanitize_text(text: str) -> str:
    """Sonuç dosyasına yazılacak metinden anahtar kalıplarını, e-postaları ve .example dışı URL'leri çıkar."""
    for p in _SECRET_PATTERNS:
        text = p.sub("[GİZLENDİ]", text)
    return _URL.sub(lambda m: m.group(0) if ".example" in m.group(0) else "[URL]", text)


def sanitize(obj):
    if isinstance(obj, str):
        return sanitize_text(obj)
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}
    if isinstance(obj, list | tuple):
        return [sanitize(v) for v in obj]
    return obj
