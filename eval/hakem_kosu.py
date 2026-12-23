"""Hakem koşularını kesintiye dayanıklı biçimde yürütür (dondurulan `eval/hakem.py` ve `hakem_kr.py` DEĞİŞMEZ).

- Her turda TEK birim çalışır; sonuç dosyası her birimden sonra `--devam` yoluyla (yedek + atomik) yazılır.
- Her HTTP isteği GÖNDERİLMEDEN ÖNCE günlüğe diske işlenir (fsync), sonucu gelince ikinci satır eklenir. Sınır bu
  günlükten sayılır; şema düzeltme istekleri, hatalar ve zaman aşımları da sayılır.
- İlk HTTP hatasında, zaman aşımında ya da bağlantı kopmasında durur. Günlükte hata, sonucu belirsiz istek ya da
  dosyaya geçmemiş cevap varsa yeniden başlatılsa bile istek göndermez; yeni onay (yeni günlük adı) gerekir.
- D kümesi yalnız öğrencinin etiketleri kesinleştiyse koşar: hakem kararı etiketten önce üretilmez.
- Rubrik, istem, model, etiket ve hakem kodu değişmez. Günlüğe anahtar, başlık ya da istek metni yazılmaz.

    python -m eval.hakem_kosu ayar --gunluk <ad> --sinir 12
    python -m eval.hakem_kosu dogrulama --saglayici gemini --sonuc <nihai.json> --parcalar 1,2,3 --gunluk <ad> --sinir 10
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import openai

from eval import etiket_dogrulama, hakem, hakem_kr

SONUC_DIR = hakem_kr.SONUC_DIR
PILOT = "2026-12-12_gemini"


def ayar_plani(dizin: Path) -> list[tuple]:
    """Nihai A (5) ve KR-A (4): (modül, argümanlar, sonuç dosyası, birimler)."""
    return [(hakem, [str(SONUC_DIR / f"{PILOT}.json"), "--vaka", "SC01,SC02,ZR06,ZR09"],
             dizin / f"{PILOT}_hakem_hakem-1.0.json", ["SC01", "SC02", "ZR06", "ZR09"]),
            (hakem, [str(SONUC_DIR / f"{PILOT}_2.json"), "--vaka", "AN01"],
             dizin / f"{PILOT}_2_hakem_hakem-1.0.json", ["AN01"]),
            (hakem_kr, ["--kr-ayar"], dizin / "kr_ayar_hakem_hakem-kr-1.0_ks-1.0.json", ["KRA1", "KRA2", "KRA3", "KRA4"])]


def dogrulama_plani(saglayici: str, sonuc: Path, parcalar: list[int], dizin: Path,
                    etiket_dizini: Path = etiket_dogrulama.ETIKET_DIR) -> list[tuple]:
    """D birimleri anahtar dosyasından; etiketler kesin değilse hakem çalışmaz (körleme)."""
    birimler = []
    for p in parcalar:
        if sorun := etiket_dogrulama.denetle(p, etiket_dizini):
            raise SystemExit(f"Durduruldu: {p}. parçanın etiketleri kesinleşmedi ({len(sorun)} eksik). "
                             "Hakem, etiketler bitmeden çalıştırılmaz.")
        anahtar = json.loads(etiket_dogrulama.yollar(p, etiket_dizini)[1].read_text(encoding="utf-8"))
        birimler += [b.split("@")[0] for b in anahtar["form_id_birim"].values() if b.endswith("@" + saglayici)]
    birimler.sort()
    return [(hakem, [str(sonuc), "--vaka", ",".join(birimler)], dizin / f"{sonuc.stem}_hakem_hakem-1.0.json", birimler)]


class Gunluk:
    def __init__(self, yol: Path, durduran=lambda durum: durum != "HTTP 200"):
        self.yol, self.durduran = yol, durduran
        self.satirlar = [json.loads(s) for s in yol.read_text(encoding="utf-8").splitlines()] if yol.exists() else []

    def ekle(self, **k) -> None:
        k["utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.yol.open("a", encoding="utf-8") as f:
            f.write(json.dumps(k, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.satirlar.append(k)

    @property
    def gonderilen(self) -> int:
        return sum(s["olay"] == "gonderiliyor" for s in self.satirlar)

    def engel(self) -> str | None:
        """Yeni istek göndermeyi yasaklayan durum."""
        sonuclu = {s["no"] for s in self.satirlar if s["olay"] == "sonuc"}
        for s in self.satirlar:
            if s["olay"] == "gonderiliyor" and s["no"] not in sonuclu:
                return f"{s['no']}. isteğin ({s['birim']}) sonucu belirsiz"
            if s["olay"] == "sonuc" and self.durduran(s["durum"]):
                return f"{s['no']}. istek: {s['durum']}"
        return None


class Bekci:
    """httpx kancaları: sınır, 13 sn aralık, tek birim ve ilk hatada durma."""

    def __init__(self, g: Gunluk, sinir: int, aralik: float, istemci=None):
        self.istemci = istemci or openai.OpenAI
        self.g, self.sinir, self.aralik, self.birim, self.son, self.dur = g, sinir, aralik, None, 0.0, None

    def istek(self, r) -> None:
        self.dur = self.dur or self.g.engel() or ("istek sınırı doldu" if self.g.gonderilen >= self.sinir else None)
        if self.dur:
            raise openai.APIConnectionError(message="gönderilmedi: " + self.dur, request=r)
        time.sleep(max(0.0, self.son + self.aralik - time.monotonic()))
        self.no = self.g.gonderilen + 1
        self.g.ekle(olay="gonderiliyor", no=self.no, birim=self.birim,
                    istek_sha256=hashlib.sha256(r.content).hexdigest()[:16])
        self.son = time.monotonic()

    def cevap(self, r) -> None:
        k = {"durum": f"HTTP {r.status_code}", "sure_sn": round(time.monotonic() - self.son, 1)}
        if r.status_code == 200:
            r.read()
            try:
                govde = r.json()
                k.update(icerik=[c["message"] and {x: c["message"].get(x) for x in ("content", "tool_calls")}
                                 for c in govde["choices"]], kullanim=govde.get("usage"))
            except (ValueError, KeyError, TypeError):
                k["icerik"] = None
        self.g.ekle(olay="sonuc", no=self.no, birim=self.birim, **k)

    def kapat(self) -> None:
        """Cevabı hiç gelmeyen istek (zaman aşımı/bağlantı): sunucuda sayılmış olabilir, sınıra dahildir."""
        sonuclu = {s["no"] for s in self.g.satirlar if s["olay"] == "sonuc"}
        for s in list(self.g.satirlar):
            if s["olay"] == "gonderiliyor" and s["no"] not in sonuclu:
                self.g.ekle(olay="sonuc", no=s["no"], birim=s["birim"], durum="zaman aşımı veya bağlantı hatası",
                            sure_sn=round(time.monotonic() - self.son, 1))

    def fabrika(self, **kw):
        c = self.istemci(**kw)
        h = dict(c._client.event_hooks)
        h["request"] = [*h.get("request", []), self.istek]
        h["response"] = [self.cevap, *h.get("response", [])]
        c._client.event_hooks = h
        return c


def durumlar(yol: Path, birimler: list[str]) -> dict[str, dict]:
    d = {b: {"vaka_id": b, "hakem_durumu": "istenmedi"} for b in birimler}
    if yol.exists():
        d.update({b["vaka_id"]: b for b in json.loads(yol.read_text(encoding="utf-8"))["birimler"]})
    return d


def tek_birim(asil, birim: str, onceki: dict[str, dict]):
    """degerlendir yerine geçer: yalnız `birim` istenir, diğer eksiklerin önceki kaydı aynen kalır."""
    def f(girdiler, llm, rubrik, istem):
        return [asil([g], llm, rubrik, istem)[0] if g.vaka_id == birim else onceki[g.vaka_id] for g in girdiler]
    return f


def calistir(plan: list[tuple], gunluk: Path, sinir: int, *, env=None, aralik: float = 13.0, taslak: bool = False,
             istemci=None, out=print) -> int:
    gunluk.parent.mkdir(parents=True, exist_ok=True)
    g = Gunluk(gunluk)
    b = Bekci(g, sinir, aralik, istemci)
    for modul, argv, dosya, birimler in plan:
        for birim in birimler:
            onceki = durumlar(dosya, birimler)
            if onceki[birim]["hakem_durumu"] in hakem.TAMAMLANMIS_DURUMLAR:
                continue
            neden = g.engel() or ("istek sınırı doldu" if g.gonderilen >= sinir else None)
            if not neden and any(s["birim"] == birim for s in g.satirlar):
                neden = f"{birim} için günlükte cevap var ama sonuç dosyasında yok (elle bakılmalı)"
            if neden:
                out(f"DURDU ({birim} öncesi): {neden}. Gönderilen {g.gonderilen}/{sinir}")
                return 1
            b.birim, asil = birim, modul.degerlendir
            modul.degerlendir = tek_birim(asil, birim, onceki)
            try:
                modul.run(argv + ["--bekleme-sn", "0", "--cikti-dizini", str(dosya.parent)]
                          + (["--devam"] if dosya.exists() else []) + (["--taslak-izni"] if taslak else []),
                          env_vars=env, client_factory=b.fabrika, out=out)
            finally:
                modul.degerlendir = asil
                b.kapat()
            out(f"{birim} {durumlar(dosya, birimler)[birim]['hakem_durumu']} | gönderilen {g.gonderilen}/{sinir}")
    out(f"BİTTİ. Gönderilen {g.gonderilen}/{sinir}; engel: {g.engel()}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m eval.hakem_kosu")
    p.add_argument("kume", choices=("ayar", "dogrulama"))
    p.add_argument("--saglayici", choices=("gemini", "groq"))
    p.add_argument("--sonuc", type=Path)
    p.add_argument("--parcalar", default="1,2,3")
    p.add_argument("--gunluk", required=True, help="Bu onaylı koşunun adı, ör. 2026-12-23-1")
    p.add_argument("--sinir", type=int, required=True, help="Bu onaydaki en fazla gerçek istek")
    a = p.parse_args(argv)
    if a.kume == "dogrulama" and not (a.saglayici and a.sonuc):
        p.error("dogrulama için --saglayici ve --sonuc gerekir")
    plan = (ayar_plani(SONUC_DIR) if a.kume == "ayar"
            else dogrulama_plani(a.saglayici, a.sonuc, [int(x) for x in a.parcalar.split(",")], SONUC_DIR))
    os.environ["HAKEM_TIMEOUT_S"] = "240"          # yalnız bu süreç; .env değişmez
    if sys.platform == "win32":                    # koşu sürerken bilgisayar uykuya geçmesin (süreç bitince kalkar)
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    return calistir(plan, SONUC_DIR / "gunlukler" / f"hakem_{a.gunluk}.jsonl", a.sinir)


if __name__ == "__main__":
    raise SystemExit(main())
