"""Hakem kalibrasyonu için örnek seçimi ve körleştirilmiş etiket formu (EVAL_PLAN §16.3–§16.4).

Örnek seçimi SONUÇLARDAN BAĞIMSIZDIR: girdi yalnızca `evaller.json`'daki vaka kimlikleri, çalıştırma türü ve
kalibrasyon listesi ile sabit tohumdur. Plan, bağımsız vakaların nihai cevapları görülmeden üretilip dondurulur.

Üç küme:
- **ayar (A):** hakem istemini denemek/ayarlamak için. Yalnızca kalibrasyon vakalarının (SC01, SC02, ZR06, ZR09,
  AN01) zaten görülmüş pilot cevapları. Bağımsız vakaya dokunmaz.
- **dogrulama (D):** nihai hakem–insan uyumu (kappa) yalnızca bunlarla raporlanır. 34 bağımsız vakanın hakem
  kapsamındakilerden, katmanlı ve sağlayıcı dengeli, farklı vakalar. Hakem istemi dondurulduktan SONRA ve insan
  etiketleri hakem kararı görülmeden ÖNCE kullanılır.
- **ek_kalibrasyon (B, isteğe bağlı):** kalibrasyon vakalarının nihai koşu cevapları; ayrı raporlanır, D'ye katılmaz.

Yedek kuralı (önceden kayıtlı): D'deki bir birimin cevabı yoksa (hata durumu), aynı katman ve aynı sağlayıcı için
`yedek` listesindeki ilk kullanılmamış vaka alınır; liste biterse birim "eksik" raporlanır, başka seçim yapılmaz.

Kullanım:
    python -m eval.ornekleme --plan            # eval/kalibrasyon/hakem_ornekleme_plani.json (varsa üzerine yazmaz)
    python -m eval.ornekleme --ayar-formu      # ayar kümesi için körleştirilmiş form + boş etiket şablonu
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

from eval import hakem, puanlama

ROOT = Path(__file__).resolve().parent.parent
PLAN_PATH = ROOT / "eval" / "kalibrasyon" / "hakem_ornekleme_plani.json"
ETIKET_DIR = ROOT / "eval" / "etiketler"
ALGORITMA = "ornekleme-1.0"
TOHUM = 20261213          # 13 Aralık 2026: plan tarihi; sonuç görülmeden seçildi
SAGLAYICILAR = ("gemini", "groq")
DOGRULAMA_SAYISI = {"qa": 12, "analiz": 4}   # 16 birim: her sağlayıcıya 6 QA + 2 analiz
AYAR_KAYNAKLARI = {"SC01": "2026-12-12_gemini.json", "SC02": "2026-12-12_gemini.json",
                   "ZR06": "2026-12-12_gemini.json", "ZR09": "2026-12-12_gemini.json",
                   "AN01": "2026-12-12_gemini_2.json"}   # AN01 ilk koşusu api_hatasi; tam cevap yeniden koşuda


def _katman(vaka: dict) -> str:
    return "analiz" if vaka["calistirma"]["fonksiyon"] == "analyze_paper" else "qa"


def girdi_ozeti(data: dict) -> str:
    """Seçimi belirleyen girdilerin özeti: vaka kimliği + çalıştırma türü + kalibrasyon listesi (sonuç YOK)."""
    kalib = sorted(data["kalibrasyon_vakalari"]["vakalar"])
    satir = [f"{v['id']}|{v.get('calistirma', {}).get('fonksiyon')}|{v.get('calistirma', {}).get('llm')}"
             for v in sorted(data["vakalar"], key=lambda v: v["id"])]
    return hashlib.sha256(("\n".join(satir) + "\n#" + ",".join(kalib)).encode("utf-8")).hexdigest()


def uygun_bagimsiz(data: dict) -> dict[str, list[str]]:
    kalib = set(data["kalibrasyon_vakalari"]["vakalar"])
    out: dict[str, list[str]] = {"qa": [], "analiz": []}
    for v in data["vakalar"]:
        if hakem.uygun_vaka(v) and v["id"] not in kalib:
            out[_katman(v)].append(v["id"])
    return {k: sorted(v) for k, v in out.items()}


def plan_olustur(data: dict, tohum: int = TOHUM) -> dict:
    rng = random.Random(tohum)
    uygun = uygun_bagimsiz(data)
    dogrulama, yedek = [], {}
    for katman in ("qa", "analiz"):           # sabit sıra: tohumlu üreteç her seferinde aynı karıştırmayı verir
        ids = list(uygun[katman])
        rng.shuffle(ids)
        n = DOGRULAMA_SAYISI[katman]
        if len(ids) < n:
            raise ValueError(f"{katman}: {n} birim istendi, yalnızca {len(ids)} uygun vaka var")
        for i, vid in enumerate(ids[:n]):
            dogrulama.append({"birim_id": f"{vid}@{SAGLAYICILAR[i % 2]}", "vaka": vid, "saglayici": SAGLAYICILAR[i % 2],
                              "katman": katman, "sira": i + 1})
        yedek[katman] = ids[n:]
    kalib = sorted(data["kalibrasyon_vakalari"]["vakalar"])
    return {
        "algoritma": ALGORITMA,
        "tohum": tohum,
        "girdi_ozeti_sha256": girdi_ozeti(data),
        "kural_surumu_plan_aninda": data["surum"],
        "aciklama": "Seçim yalnızca vaka kimlikleri, çalıştırma türü, kalibrasyon listesi ve tohuma dayanır; hiçbir "
                    "model cevabı ya da puanı kullanılmadı. Ayrıntı: EVAL_PLAN §16.3.",
        "uygun_bagimsiz": {k: len(v) for k, v in uygun.items()},
        "ayar": [{"birim_id": f"{v}@gemini_pilot", "vaka": v, "kaynak_dosya": AYAR_KAYNAKLARI[v]} for v in kalib],
        "dogrulama": dogrulama,
        "yedek": yedek,
        "ek_kalibrasyon": [{"birim_id": f"{v}@{s}", "vaka": v, "saglayici": s} for v in kalib for s in SAGLAYICILAR],
        "kurallar": [
            "D kümesi yalnızca bağımsız vakalardan; ayar (A) ve ek kalibrasyon (B) kümeleriyle kesişmez.",
            "İnsan etiketleri D için hakem kararları GÖRÜLMEDEN ve körleştirilmiş formla verilir.",
            "Hakem istemi/rubriği D etiketlerinden sonra değişirse aynı D üzerindeki iyileşme bağımsız doğrulama "
            "sayılmaz; yeni sürüm ve yeni doğrulama birimleri gerekir (yedek listesinden, aynı kuralla).",
            "Cevabı olmayan D birimi yerine aynı katman ve sağlayıcı için yedek listesindeki ilk kullanılmamış vaka "
            "alınır; liste biterse birim 'eksik' raporlanır.",
            "Kappa yalnızca D kümesiyle raporlanır; A ve B uyumu ayrı satırda, 'ayar/kalibrasyon' etiketiyle verilir.",
        ],
    }


HATASIZ_CEVAP_YOK = (*puanlama.HATA_DURUMLARI, "calistirilmadi")


def dogrulama_birimlerini_coz(plan: dict, sonuclar: dict[str, dict]) -> list[dict]:
    """Önceden kayıtlı yedek kuralını uygular. `sonuclar`: sağlayıcı → nihai eval sonucu (vakalar listesiyle).

    Yalnızca CEVABIN OLUP OLMADIĞINA bakılır (hata durumları + calistirilmadi). Otomatik puan (yanlis_cevap, kismi,
    gecti) yedek kararına GİRMEZ: kötü cevap örneklemden çıkarılmaz. Her satır raporda olduğu gibi gösterilir:
    planlanan birim, durumu, varsa yerine geçen birim ve nedeni."""
    durum_of = {s: {r["id"]: r["durum"] for r in res["vakalar"]} for s, res in sonuclar.items()}
    kullanilan = {b["vaka"] for b in plan["dogrulama"]}
    out = []
    for b in plan["dogrulama"]:
        s, d = b["saglayici"], durum_of.get(b["saglayici"], {}).get(b["vaka"], "sonuc_yok")
        satir = {"planlanan": b["birim_id"], "katman": b["katman"], "saglayici": s, "planlanan_durum": d}
        if d not in HATASIZ_CEVAP_YOK and d != "sonuc_yok":
            out.append({**satir, "sonuc": "kullanildi", "birim_id": b["birim_id"]})
            continue
        yedek = next((v for v in plan["yedek"][b["katman"]] if v not in kullanilan
                      and durum_of.get(s, {}).get(v, "sonuc_yok") not in (*HATASIZ_CEVAP_YOK, "sonuc_yok")), None)
        if yedek is None:
            out.append({**satir, "sonuc": "eksik", "birim_id": None, "neden": f"cevap yok ({d}); uygun yedek kalmadı"})
        else:
            kullanilan.add(yedek)
            out.append({**satir, "sonuc": "yedekle_degistirildi", "birim_id": f"{yedek}@{s}",
                        "neden": f"cevap yok ({d})"})
    return out


def plan_yaz(path: Path = PLAN_PATH) -> dict:
    if path.exists():
        raise FileExistsError(f"{path.name} zaten var; üzerine yazılmaz (plan sonuçlardan önce sabitlenir).")
    plan = plan_olustur(puanlama.eval_set())
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return plan


# ---------------------------------------------------------------- körleştirilmiş etiket formu

def etiket_formu(birimler: list[tuple[str, hakem.HakemGirdisi]], tohum: int, rubrik: dict, baslik: str
                 ) -> tuple[str, dict, dict]:
    """(form markdown, anahtar, boş etiket şablonu). Formda sağlayıcı, model, otomatik puan ve hakem kararı YOKTUR;
    sıra karıştırılır ve birimler rastgele form kimliği alır. Anahtar (form_id → birim_id) ayrı dosyadadır."""
    rng = random.Random(tohum)
    sirali = list(birimler)
    rng.shuffle(sirali)
    kimlikler = rng.sample(range(100, 1000), len(sirali))
    anahtar, satirlar = {}, [f"# {baslik}", "",
                             "Her birim için rubriğe göre bir etiket seçin: `dogru`, `kismen_dogru`, `yanlis` ya da "
                             "`degerlendirilemez`. Yalnızca gösterilen soru, cevap ve alıntılara bakın. Etiketi "
                             "şablon JSON dosyasına yazın; anahtar dosyasını etiketleme bitmeden açmayın.", "",
                             "## Rubrik", "", hakem.rubrik_metni(rubrik), ""]
    for (birim_id, g), k in zip(sirali, kimlikler, strict=True):
        fid = f"F-{k}"
        anahtar[fid] = birim_id
        satirlar += [f"## {fid}", "", "**Soru:**", "", g.soru, "", "**Cevap:**", "", g.cevap, ""]
        satirlar += ["**Alıntılar:**", ""] + ([f"{a['no']}. ({a['makale']}, s.{a['sayfa']}) \"{a['metin']}\""
                                               for a in g.alintilar] or ["(alıntı yok)"]) + [""]
        if g.vaka_sorusu:
            satirlar += [f"**Vakaya özel soru:** {g.vaka_sorusu}", ""]
        if g.baglam is not None:
            satirlar += ["**Modelin gördüğü bağlam (S6):**", ""] + (
                [f"G{b['no']}. ({b['makale']}, s.{b['sayfa']}) {b['metin']}" for b in g.baglam]
                or ["(modele hiç parça verilmedi)"]) + [""]
        else:
            satirlar += ["*Modelin gördüğü bağlam bu kayıtta yok (S6 = bilinmiyor).*", ""]
        if g.ret_cevabi:
            satirlar += ["*Bu bir \"kanıt yok\" cevabıdır: bağlam yeterliyse cevap haksız rettir.*", ""]
        satirlar += ["**Etiket:** ______   **Gerekçe (1–2 cümle):** ______", "", "---", ""]
    sablon = {"aciklama": "İNSAN etiketleri. Otomatik kural puanından ve LLM hakem kararından AYRIDIR.",
              "rubrik_surumu": rubrik["surum"], "etiketleyen": None, "tarih": None, "kesin": False,
              "etiketler": [{"form_id": f, "etiket": None, "gerekce": None} for f in sorted(anahtar)]}
    return "\n".join(satirlar), {"tohum": tohum, "form_id_birim": anahtar}, sablon


def ayar_formu_yaz(plan: dict, out_dir: Path = ETIKET_DIR, sonuc_dir: Path = ROOT / "eval" / "sonuclar") -> list[Path]:
    data = puanlama.eval_set()
    cases = {c["id"]: c for c in data["vakalar"]}
    birimler = []
    for b in plan["ayar"]:
        kayit = next(r for r in json.loads((sonuc_dir / b["kaynak_dosya"]).read_text(encoding="utf-8"))["vakalar"]
                     if r["id"] == b["vaka"])
        g = hakem.girdi_olustur(cases[b["vaka"]], kayit)
        if g is not None:
            birimler.append((b["birim_id"], g))
    form, anahtar, sablon = etiket_formu(birimler, plan["tohum"], hakem.rubrik_yukle(),
                                         "Ayar kümesi (A) — körleştirilmiş insan etiketi formu")
    out_dir.mkdir(parents=True, exist_ok=True)
    yollar = [out_dir / "ayar_pilot_formu.md", out_dir / "ayar_pilot_anahtar.json",
              out_dir / "ayar_pilot_etiketleri.json"]
    for y in yollar:
        if y.exists():
            raise FileExistsError(f"{y.name} zaten var; üzerine yazılmaz.")
    yollar[0].write_text(puanlama.sanitize_text(form), encoding="utf-8")
    yollar[1].write_text(json.dumps(anahtar, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    yollar[2].write_text(json.dumps(sablon, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return yollar


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m eval.ornekleme")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--plan", action="store_true")
    g.add_argument("--ayar-formu", action="store_true")
    a = p.parse_args(argv)
    try:
        if a.plan:
            plan = plan_yaz()
            print(f"Yazıldı: {PLAN_PATH.relative_to(ROOT)} — D: {len(plan['dogrulama'])} birim, A: {len(plan['ayar'])}")
        else:
            plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
            for y in ayar_formu_yaz(plan):
                print(f"Yazıldı: {y.relative_to(ROOT)}")
    except FileExistsError as e:
        print(f"Durduruldu: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
