"""Değerlendirme malzemesinin SHA-256 ile dondurulması ve doğrulanması (EVAL_PLAN §15.5, §16.6).

Dondurulan malzeme: kurallar (`evaller.json` + puanlama kodu), hakem istemi, hakem rubriği, hakem kodu (şema ve
karar kuralları), örnekleme kodu ve örnekleme planı. Bunlardan biri değişirse SHA-256 uyuşmaz.

- Özet, satır sonları LF'ye normalleştirilerek hesaplanır: Windows'ta (core.autocrlf) CRLF, GitHub Actions'ta LF
  olarak çıkılan aynı dosya aynı özeti verir.
- `eval/dondurma.json` "dondu" durumundaysa üzerine yazılmaz; değişiklik gerekirse yeni sürüm açılır ve tüm kayıtlı
  cevaplar yeniden puanlanır (§15.5).
- `tests/test_eval_dondurma.py`, manifest varsa her CI koşusunda doğrular: dondurmadan sonra sessiz kural değişikliği
  CI'ı kırmızıya çevirir.

Kullanım:
    python -m eval.dondurma --goster                 # özetleri yazdır, dosya yazma
    python -m eval.dondurma --dogrula                # manifestle karşılaştır (uyuşmazlıkta çıkış kodu 1)
    python -m eval.dondurma --olustur --durum taslak
    python -m eval.dondurma --olustur --durum dondu --onay   # YALNIZCA öğrenci onayıyla
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "eval" / "dondurma.json"
DOSYALAR = (
    "eval/evaller.json",
    "eval/puanlama.py",
    "eval/hakem.py",
    "eval/hakem_istemi_v1.md",
    "eval/hakem_rubrigi_v1.json",
    "eval/ornekleme.py",
    "eval/kalibrasyon/hakem_ornekleme_plani.json",
    "eval/hakem_kr.py",
    "eval/hakem_kr_istemi_v1.md",
    "eval/hakem_kr_rubrigi_v1.json",
    "eval/kalibrasyon/hakem_kr_plani.json",
)
DURUMLAR = ("taslak", "dondu")


def ozet(path: Path) -> str:
    """Satır sonu normalleştirilmiş SHA-256 (tam onaltılık)."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def hesapla(dosyalar=DOSYALAR, root: Path = ROOT) -> dict[str, str | None]:
    return {d: (ozet(root / d) if (root / d).exists() else None) for d in dosyalar}


def _git_commit(root: Path) -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True, text=True,
                              timeout=5, check=True).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def kaynak_secimi_surumu() -> str:
    """Nihai KR koşularının kaynak seçimi sürümü (hakem_kr.KAYNAK_SECIMI_SURUMU; EVAL_PLAN §16.16)."""
    from eval import hakem_kr
    return hakem_kr.KAYNAK_SECIMI_SURUMU


def manifest_olustur(durum: str, *, root: Path = ROOT, dosyalar=DOSYALAR, now=lambda: datetime.now(timezone.utc)) -> dict:
    if durum not in DURUMLAR:
        raise ValueError(f"durum {DURUMLAR} içinden olmalı")
    ozetler = hesapla(dosyalar, root)
    eksik = [d for d, h in ozetler.items() if h is None]
    if eksik:
        raise FileNotFoundError("Dondurulacak dosya eksik: " + ", ".join(eksik))
    evaller = json.loads((root / "eval" / "evaller.json").read_text(encoding="utf-8"))
    rubrik = json.loads((root / "eval" / "hakem_rubrigi_v1.json").read_text(encoding="utf-8"))
    return {"durum": durum, "tarih_utc": now().isoformat(timespec="seconds"), "git_commit": _git_commit(root),
            "kural_surumu": evaller["surum"], "hakem_rubrik_surumu": rubrik["surum"],
            "kaynak_secimi_surumu": kaynak_secimi_surumu(),
            "algoritma": "sha256 (CRLF→LF normalleştirilmiş)", "dosyalar": ozetler}


def kaydet(manifest: dict, path: Path | None = None) -> None:
    path = path or MANIFEST
    if path.exists() and json.loads(path.read_text(encoding="utf-8")).get("durum") == "dondu":
        raise PermissionError(f"{path.name} 'dondu' durumunda; üzerine yazılmaz. Yeni sürüm açın (EVAL_PLAN §15.5).")
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def dogrula(path: Path | None = None, root: Path | None = None) -> dict:
    """{'durum': 'yok'|'taslak'|'dondu', 'uyumlu': bool, 'farkli': [...], 'eksik': [...],
    'kaynak_secimi_surumu': manifestteki sürüm ya da None}. Manifestte sürüm alanı yoksa uyumsuz sayılır."""
    path, root = path or MANIFEST, root or ROOT
    if not path.exists():
        return {"durum": "yok", "uyumlu": False, "farkli": [], "eksik": [], "kaynak_secimi_surumu": None}
    m = json.loads(path.read_text(encoding="utf-8"))
    farkli, eksik = [], []
    for d, beklenen in m["dosyalar"].items():
        p = root / d
        if not p.exists():
            eksik.append(d)
        elif ozet(p) != beklenen:
            farkli.append(d)
    if m.get("kaynak_secimi_surumu") != kaynak_secimi_surumu():      # eksik alan da uyuşmazlıktır
        farkli.append("kaynak_secimi_surumu")
    return {"durum": m.get("durum", "?"), "uyumlu": not farkli and not eksik, "farkli": farkli, "eksik": eksik,
            "kaynak_secimi_surumu": m.get("kaynak_secimi_surumu")}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m eval.dondurma", description=__doc__.splitlines()[0])
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--goster", action="store_true")
    g.add_argument("--dogrula", action="store_true")
    g.add_argument("--olustur", action="store_true")
    p.add_argument("--durum", choices=DURUMLAR, default="taslak")
    p.add_argument("--onay", action="store_true", help="'dondu' için zorunlu: öğrenci onayı alındı")
    a = p.parse_args(argv)
    if a.goster:
        for d, h in hesapla().items():
            print(f"{h or 'EKSİK':64}  {d}")
        return 0
    if a.dogrula:
        r = dogrula()
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r["uyumlu"] else 1
    if a.durum == "dondu" and not a.onay:
        print("Dondurma öğrenci onayı ister: --onay ekleyin.", file=sys.stderr)
        return 2
    kaydet(manifest_olustur(a.durum))
    print(f"Yazıldı: {MANIFEST.relative_to(ROOT)} ({a.durum})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
