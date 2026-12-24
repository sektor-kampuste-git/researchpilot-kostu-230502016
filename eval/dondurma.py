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
    # §16.19: hakem girdisini, doğrulamasını ve raporunu belirleyen diğer kod ve veriler
    "eval/uyum.py",                       # kappa, güven aralığı, rapor girdisi süzgeci
    "eval/calistir.py",                   # parçalama ayarları (CHUNK_*), örnek derlem, EvalLLM bütçe/durma
    "researchpilot/chunking.py",          # parça sınırları ve kimlikleri
    "researchpilot/ingest.py",            # PDF metin temizliği, belge kimliği
    "researchpilot/corpus.py",            # örnek derlem yükleme (SHA-256 denetimi)
    "researchpilot/schemas.py",           # alıntı eşleşmesi (quote_in_passage) — doğrulayıcılar
    "researchpilot/llm.py",               # istek biçimi (sıcaklık, reasoning_effort, yapılandırılmış çıktı)
    "researchpilot/compare.py",           # KR: modelin gördüğü parça sınırı
    "data/corpus/manifest.json",          # örnek PDF'lerin SHA-256 künyesi (PDF'ler yükleme sırasında doğrulanır)
    "eval/etiketler/ayar_pilot_formu.md",           # kesin A/KR-A ayar malzemesi
    "eval/etiketler/ayar_pilot_anahtar.json",
    "eval/etiketler/ayar_pilot_etiketleri.json",
    "eval/etiketler/kr_ayar_formu.md",
    "eval/etiketler/kr_ayar_anahtar.json",
    "eval/etiketler/kr_ayar_etiketleri.json",
)
# Takma adlı yayın (öğrenci onayı, 2026-12-24; EVAL_PLAN §17.13). Bu iki dosyada yalnız `etiketleyen` alanındaki gerçek
# ad takma adla değiştirildi. `dondurma.json` asıl özeti taşımaya devam eder. İstisna bilerek koda sabit yazılıdır, dışarıdan
# okunmaz: yalnız bu yol + bu asıl özet + bu yayın özeti üçlüsü kabul edilir; tek bayt fark yine "farklı" sayılır.
TAKMA_ADLI_YAYIN = {        # yol: (manifestteki asıl SHA-256, yayımlanan dosyanın SHA-256'sı)
    "eval/etiketler/ayar_pilot_etiketleri.json": (
        "3189302a2b3c483798c577479744a986565beee65297441c5b8a2e6b26d5292d",
        "93e2fa1f3ff5e9f407ee928dbcd187d646f5176840d3ee9eab91326cf51b4bf2"),
    "eval/etiketler/kr_ayar_etiketleri.json": (
        "666eafc178a3ff9b5a0fe3dfbccb8c7bbbf43c3642cca5dc7a5e6566710dc134",
        "50b7b37d07c9a92e3b07797894c43bbf8078d94cc462db91dd91d00365f39ec0"),
}
# Manifestte izin verilen hakem yapılandırması alanları (gizli değer YOK: anahtar ve tam URL yazılmaz).
YAPILANDIRMA_IZINLI = ("base_url_host", "model", "reasoning_effort", "max_tokens", "sicaklik", "sema_duzeltme")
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


def hakem_yapilandirmasi_ortamdan(env=None) -> dict:
    """Dondurma anındaki HAKEM_* ayarlarının gizli OLMAYAN özeti (.env okunur; anahtar manifeste yazılmaz)."""
    import os

    from eval import hakem
    if env is None:
        from dotenv import find_dotenv, load_dotenv
        load_dotenv(find_dotenv(usecwd=True))
        env = os.environ
    return hakem.yapilandirma_ozeti(hakem.hakem_ayarlari(env))


def manifest_olustur(durum: str, *, root: Path = ROOT, dosyalar=DOSYALAR, now=lambda: datetime.now(timezone.utc),
                     hakem_yapilandirmasi: dict | None = None) -> dict:
    """`hakem_yapilandirmasi`: hakem.yapilandirma_ozeti() — yalnız YAPILANDIRMA_IZINLI alanlar (gizli değer yok).
    'dondu' için zorunludur."""
    if durum not in DURUMLAR:
        raise ValueError(f"durum {DURUMLAR} içinden olmalı")
    if hakem_yapilandirmasi is not None and set(hakem_yapilandirmasi) != set(YAPILANDIRMA_IZINLI):
        raise ValueError("hakem_yapilandirmasi yalnız şu alanları içerir: " + ", ".join(YAPILANDIRMA_IZINLI))
    if durum == "dondu" and hakem_yapilandirmasi is None:
        raise ValueError("'dondu' manifesti hakem yapılandırması olmadan oluşturulmaz.")
    ozetler = hesapla(dosyalar, root)
    eksik = [d for d, h in ozetler.items() if h is None]
    if eksik:
        raise FileNotFoundError("Dondurulacak dosya eksik: " + ", ".join(eksik))
    evaller = json.loads((root / "eval" / "evaller.json").read_text(encoding="utf-8"))
    rubrik = json.loads((root / "eval" / "hakem_rubrigi_v1.json").read_text(encoding="utf-8"))
    return {"durum": durum, "tarih_utc": now().isoformat(timespec="seconds"), "git_commit": _git_commit(root),
            "kural_surumu": evaller["surum"], "hakem_rubrik_surumu": rubrik["surum"],
            "kaynak_secimi_surumu": kaynak_secimi_surumu(),
            "hakem_yapilandirmasi": hakem_yapilandirmasi,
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
        return {"durum": "yok", "uyumlu": False, "farkli": [], "eksik": [], "kaynak_secimi_surumu": None,
                "hakem_yapilandirmasi": None}
    m = json.loads(path.read_text(encoding="utf-8"))
    farkli, eksik = [], []
    for d, beklenen in m["dosyalar"].items():
        p = root / d
        if not p.exists():
            eksik.append(d)
        elif (h := ozet(p)) != beklenen and TAKMA_ADLI_YAYIN.get(d) != (beklenen, h):
            farkli.append(d)
    if m.get("kaynak_secimi_surumu") != kaynak_secimi_surumu():      # eksik alan da uyuşmazlıktır
        farkli.append("kaynak_secimi_surumu")
    if not isinstance(m.get("hakem_yapilandirmasi"), dict):      # eksik hakem ayarı da uyuşmazlıktır
        farkli.append("hakem_yapilandirmasi")
    return {"durum": m.get("durum", "?"), "uyumlu": not farkli and not eksik, "farkli": farkli, "eksik": eksik,
            "kaynak_secimi_surumu": m.get("kaynak_secimi_surumu"),
            "hakem_yapilandirmasi": m.get("hakem_yapilandirmasi")}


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
    try:
        yapi = hakem_yapilandirmasi_ortamdan()
    except Exception as e:                       # ConfigError vb.; mesaj anahtar içermez
        if a.durum == "dondu":
            print(f"Dondurma için hakem yapılandırması gerekli: {e}", file=sys.stderr)
            return 2
        print(f"Uyarı: hakem yapılandırması okunamadı ({e}); taslak manifest yapılandırmasız yazılıyor.",
              file=sys.stderr)
        yapi = None
    kaydet(manifest_olustur(a.durum, hakem_yapilandirmasi=yapi))
    print(f"Yazıldı: {MANIFEST.relative_to(ROOT)} ({a.durum})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
