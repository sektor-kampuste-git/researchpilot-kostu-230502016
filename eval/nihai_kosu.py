"""Nihai Gemini/Groq koşusu için kesintiye dayanıklı sarmalayıcı (dondurulan `eval/calistir.py` DEĞİŞMEZ).

`calistir.run` sonucu yalnız en sonda yazar. Burada her vaka biter bitmez diske yazılır; koşu yarıda kalırsa aynı komut
(yeni günlük adıyla) biten vakaları diskten okur, yeniden istemez. Vaka sırası, istemler, puanlama ve kayıt biçimi
`calistir`'inkidir. Tamamlanınca 39 vakanın hepsi tek sonuç dosyasında olur.

- Altyapı hatasında (429, 5xx, zaman aşımı, bağlantı, gömme) koşu durur; o vaka "bitmiş" sayılmaz ama denemesi
  `denemeler.jsonl` dosyasında kalır. Yanlış cevap ve doğrulama hatası SONUÇTUR: saklanır, yeniden denenmez.
- `--tekrar N`: YALNIZ HTTP 503'te (sunucu isteği açıkça reddetti) bekler ve aynı toplam sınır içinde sürdürür.
  429, zaman aşımı, bağlantı kopması ve diğer hatalarda durur. Varsayılan 0: hiç sürdürmez.
- Sonucu belirsiz kalan istek (cevap gelmedi ya da süreç öldü) kendiliğinden tekrarlanmaz: o vaka bitmediyse yeni koşu
  `--belirsiz-onay <VAKA>` ister.
- Kayıtlar yalnız aynı imzayla (sağlayıcı, model, ayarlar, eval seti, uygulama kodu, istemler) yeniden kullanılır.
- Her LLM isteği gönderilmeden önce günlüğe yazılır ve sınıra sayılır (bkz. `hakem_kosu`). Gömme istekleri LLM
  sınırına girmez; vaka kaydındaki `gomme_istegi` alanındadır.
- Şema düzeltme isteğinden önce de `--aralik` kadar beklenir; bu bekleme o çağrının ölçülen gecikmesine eklenir
  (günlükteki `sure_sn` yalnız isteğin kendisidir).

    python -m eval.nihai_kosu --saglayici groq --kategori soru_cevap,zorlayici,getirme --gunluk <ad> --sinir 50 --aralik 60
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from eval import calistir, dondurma, puanlama
from eval.hakem_kosu import Bekci, Gunluk

PARCA_DIR = calistir.SONUC_DIR / "parcalar"
ALTYAPI = {"quota", "rate_limit", "timeout", "auth", "bad_request", "connection", "server", "not_found", "unknown",
           "embedding"}
IMZA_DISI = {"tracing.py", "security.py", "config.py", "quota.py"}    # cevabı belirlemez (arayüz/izleme/okuma)


def durduran(durum: str) -> bool:
    """Groq'un 400 json_validate_failed cevabı model hatasıdır, koşuyu durdurmaz."""
    return durum not in ("HTTP 200", "HTTP 400")


def altyapi_hatasi(rec: dict) -> bool:
    turler = {rec.get("hata_turu"), *(rec.get("kismi_hata_turleri") or [])}
    return bool(turler & ALTYAPI) or rec["durum"] in ("ic_hata", "calistirilmadi") or bool(rec.get("gomme_hatasi"))


def imza(env) -> str:
    kok = calistir.ROOT / "researchpilot"
    dosyalar = [p for p in sorted([*kok.glob("*.py"), *kok.glob("prompts/*.md")]) if p.name not in IMZA_DISI]
    p = [json.dumps(calistir.provider_info(env.provider), sort_keys=True), str(env.embed_tag),
         str(env.llm.inner.max_tokens), dondurma.ozet(puanlama.EVAL_PATH), dondurma.ozet(Path(calistir.__file__)),
         dondurma.ozet(Path(puanlama.__file__)), *(f"{d.name}:{dondurma.ozet(d)}" for d in dosyalar)]
    return hashlib.sha256("\n".join(p).encode("utf-8")).hexdigest()


def _yaz(yol: Path, veri: bytes) -> None:
    gecici = yol.with_name(yol.name + ".tmp")
    with gecici.open("wb") as f:
        f.write(veri)
        f.flush()
        os.fsync(f.fileno())
    os.replace(gecici, yol)


class Depo:
    """Biten vakalar: <dizin>/<VAKA>.pkl (kayıt + o vakanın ürettiği analizler; yalnız bu araç yazar ve okur)."""

    def __init__(self, dizin: Path):
        self.dizin = dizin
        dizin.mkdir(parents=True, exist_ok=True)

    def oku(self, vaka_id: str, im: str) -> dict | None:
        yol = self.dizin / f"{vaka_id}.pkl"
        if not yol.exists():
            return None
        d = pickle.loads(yol.read_bytes())
        if d["imza"] != im:
            raise SystemExit(f"Durduruldu: {yol.name} farklı ayar ya da kodla üretilmiş; karıştırılmaz.")
        return d

    def yaz(self, vaka_id: str, im: str, rec: dict, analizler: dict, sahipler: dict) -> None:
        _yaz(self.dizin / f"{vaka_id}.pkl",
             pickle.dumps({"imza": im, "kayit": rec, "analizler": analizler, "sahipler": sahipler}))

    def deneme(self, rec: dict) -> None:
        ozet = {k: rec.get(k) for k in ("id", "durum", "hata_turu", "kismi_hata_turleri", "kullanim")}
        with (self.dizin / "denemeler.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), **ozet},
                               ensure_ascii=False) + "\n")


def belirsizler(dizin: Path) -> set[str]:
    """Önceki günlüklerde sonucu belirsiz isteği olan ve hâlâ bitmemiş vakalar."""
    out = set()
    for yol in dizin.glob("istek_gunlugu_*.jsonl"):
        s = [json.loads(x) for x in yol.read_text(encoding="utf-8").splitlines()]
        cevapli = {x["no"] for x in s if x["olay"] == "sonuc" and x["durum"].startswith("HTTP")}
        out |= {x["birim"] for x in s if x["olay"] == "gonderiliyor" and x["no"] not in cevapli}
    return {v for v in out if not (dizin / f"{v}.pkl").exists()}


def sarmala(asil, depo: Depo, bekci: Bekci, out):
    def classify(vaka, env, fn, baglam):
        im = imza(env)
        if (d := depo.oku(vaka["id"], im)) is not None:
            env.analyses.update(d["analizler"])
            env.analysis_owner.update(d["sahipler"])
            out(f"  {vaka['id']:5} (diskten)")
            return d["kayit"]
        bekci.birim, once = vaka["id"], set(env.analyses)
        rec = asil(vaka, env, fn, baglam)
        depo.deneme(rec)
        if altyapi_hatasi(rec):
            env.llm.stop_reason = env.llm.stop_reason or f"{vaka['id']}: {rec.get('hata_turu') or rec['durum']}"
        else:
            yeni = [k for k in env.analyses if k not in once]
            depo.yaz(vaka["id"], im, puanlama.sanitize(rec), {k: env.analyses[k] for k in yeni},
                     {k: env.analysis_owner[k] for k in yeni})
        return rec
    return classify


def kos(a, *, istemci=None, out=print, **kw) -> dict:
    d = dondurma.dogrula()
    if not (d["durum"] == "dondu" and d["uyumlu"]) and not a.taslak_izni:
        raise SystemExit("Durduruldu: değerlendirme malzemesi dondurulmamış; nihai koşu başlatılmaz.")
    dizin = a.dizin / a.saglayici
    depo = Depo(dizin)
    g = Gunluk(dizin / f"istek_gunlugu_{a.gunluk}.jsonl", durduran)
    if g.satirlar:
        raise SystemExit(f"Durduruldu: {g.yol.name} zaten var. Her onaylı koşu yeni günlük adı ister.")
    if onaysiz := belirsizler(dizin) - set((a.belirsiz_onay or "").split(",")):
        raise SystemExit(f"Durduruldu: {', '.join(sorted(onaysiz))} için önceki isteğin sonucu belirsiz; tekrar "
                         "göndermek için --belirsiz-onay gerekir.")
    b = Bekci(g, a.sinir, a.aralik, istemci)
    argv = ["--saglayici", a.saglayici, "--bekleme-sn", str(a.aralik)]
    argv += ["--vaka", a.vaka] if a.vaka else []
    argv += ["--kategori", a.kategori] if a.kategori else []
    argv += ["--bm25"] if a.bm25 else []
    asil = calistir.classify
    calistir.classify = sarmala(asil, depo, b, out)
    try:
        r = calistir.run(calistir.parse_args(argv), client_factory=b.fabrika, out_dir=dizin / "oturumlar", out=out, **kw)
    finally:
        calistir.classify = asil
        b.kapat()
    eksik = [v["id"] for v in r["vakalar"] if altyapi_hatasi(v)]
    out(f"LLM isteği: {g.gonderilen}/{a.sinir}. Eksik vaka: {', '.join(eksik) or 'yok'}. "
        f"Durdurma: {r['meta']['durdurma_sebebi'] or 'yok'}")
    tum = {v["id"] for v in puanlama.eval_set()["vakalar"]}
    if not eksik and {v["id"] for v in r["vakalar"]} == tum:
        yol = calistir.result_path(a.sonuc_dizini, r["meta"]["tarih"], a.saglayici)
        shutil.copyfile(r["dosya"], yol)
        shutil.copyfile(Path(r["dosya"]).with_suffix(".md"), yol.with_suffix(".md"))
        r["nihai_dosya"] = str(yol)
        out(f"TAM KOŞU ({len(tum)} vaka): {yol.name}")
    son = next((s["durum"] for s in reversed(g.satirlar) if s["olay"] == "sonuc"), None)
    r["gonderilen"], r["yalniz_503"] = g.gonderilen, bool(eksik) and son == "HTTP 503"
    return r


def surdur(a, *, uyu=time.sleep, out=print, **kw) -> dict:
    """kos() + yalnız 503'te bekleyip sürdürme; tüm turların isteği tek `--sinir` içinde sayılır."""
    ad, kalan = a.gunluk, a.sinir
    for tur in range(a.tekrar + 1):
        a.gunluk, a.sinir = (ad if tur == 0 else f"{ad}-t{tur}"), kalan
        r = kos(a, out=out, **kw)
        kalan -= r["gonderilen"]
        if not r["yalniz_503"] or kalan <= 0 or tur == a.tekrar:
            break
        out(f"503: {a.tekrar_bekleme:.0f} sn sonra sürdürülecek (tur {tur + 1}/{a.tekrar}, kalan istek {kalan}).")
        uyu(a.tekrar_bekleme)
    return r


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="python -m eval.nihai_kosu")
    p.add_argument("--saglayici", choices=sorted(calistir.SAGLAYICI_IPUCU), required=True)
    p.add_argument("--vaka")
    p.add_argument("--kategori")
    p.add_argument("--gunluk", required=True, help="Bu onaylı koşunun adı, ör. 2026-12-23-1")
    p.add_argument("--sinir", type=int, required=True, help="Bu koşudaki en fazla LLM HTTP isteği")
    p.add_argument("--aralik", type=float, required=True, help="LLM istekleri arası en az saniye")
    p.add_argument("--tekrar", type=int, default=0, help="503 sonrası en fazla kaç kez sürdürülsün")
    p.add_argument("--tekrar-bekleme", type=float, default=60.0, help="503 sonrası bekleme (sn)")
    p.add_argument("--belirsiz-onay", help="Sonucu belirsiz isteği tekrarlanabilecek vakalar, ör. SC03,AN02")
    p.add_argument("--bm25", action="store_true")
    p.add_argument("--taslak-izni", action="store_true", help="Dondurma olmadan (yalnız prova)")
    p.add_argument("--dizin", type=Path, default=PARCA_DIR)
    p.add_argument("--sonuc-dizini", type=Path, default=calistir.SONUC_DIR)
    return p.parse_args(argv)


if __name__ == "__main__":
    if sys.platform == "win32":                    # koşu sürerken bilgisayar uykuya geçmesin
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    surdur(parse_args())
