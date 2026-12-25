"""TESLIM.md dosyasından teslim raporunun PDF'ini üretir. Ağ ve API kullanmaz.

    python scripts/teslim_pdf.py

Metnin tek kaynağı TESLIM.md'dir; PDF elle düzenlenmez. Demo videosu hazır olunca TESLIM.md'deki "Demo videosu" satırına
bağlantı yazılır ve bu komut yeniden çalıştırılır. Bir sayfa taşarsa ya da toplam 6 sayfayı aşarsa betik PDF yazmadan durur.

Gerekenler: `markdown-it-py` (`instructor` ile kurulur) ve Chrome ya da Edge. Tarayıcı bulunamazsa yolu TESLIM_TARAYICI ortam
değişkenine yazılır. TESLIM.md içindeki `<!-- pdf:sayfa -->` yeni sayfa açar, `<!-- pdf:sinif=... -->` sonraki tablonun
biçimini seçer; ikisi de GitHub'da görünmez.
"""
from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from markdown_it import MarkdownIt

KOK = Path(__file__).resolve().parents[1]
KAYNAK = KOK / "TESLIM.md"
HEDEF = KOK / "docs" / "teslim" / "ResearchPilot_Teslim.pdf"
STIL = KOK / "docs" / "teslim" / "rapor.css"
REPO = "https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016/blob/main/"
SAYFA_SINIRI = 6
ALTBILGI = "ResearchPilot · Proje teslim raporu · Sude Çakır, 230502016"
OLCUM = """<script>
addEventListener('load', () => {  // görseller yüklenmeden ölçülürse sayfa boş görünür
  const oran = e => Math.ceil(100 * e.scrollHeight / e.parentElement.querySelector('.alan').clientHeight);
  document.documentElement.dataset.doluluk = [...document.querySelectorAll('.icerik')].map(oran).join(',');
});</script>"""


def tarayici() -> str:
    """Kurulu Chrome ya da Edge'in yolu; önce TESLIM_TARAYICI'ya bakılır, hiçbiri yoksa SystemExit verir."""
    adaylar = [os.environ.get("TESLIM_TARAYICI"), shutil.which("google-chrome"), shutil.which("chromium"),
               r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
               "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    for aday in adaylar:
        if aday and Path(aday).exists():
            return aday
    raise SystemExit("Chrome ya da Edge bulunamadı. Yolunu TESLIM_TARAYICI ortam değişkenine yazın.")


def _sekil(eslesme: re.Match) -> str:
    kaynak, alt, baslik = eslesme["kaynak"], eslesme["alt"], eslesme["baslik"]
    if kaynak.endswith(".svg"):  # gömülü SVG'nin metni PDF'te seçilebilir kalır
        gorsel = (KOK / kaynak).read_text(encoding="utf-8")
    else:
        gorsel = f'<img src="{(KOK / kaynak).as_uri()}" alt="{alt}">'
    return f'<figure class="{Path(kaynak).stem}">{gorsel}<figcaption>{baslik}</figcaption></figure>'


def _baglanti(eslesme: re.Match) -> str:
    """Göreli bağlantıyı GitHub adresine çevirir, çünkü PDF'te göreli yol açılmaz. Hedef dosya yoksa betiği durdurur."""
    adres = html.unescape(eslesme[1])
    if adres.startswith(("http://", "https://", "#")):
        return eslesme[0]
    if not (KOK / adres.split("#")[0]).exists():
        raise SystemExit(f"TESLIM.md içinde bozuk bağlantı: {adres}")
    return f'href="{REPO}{adres}"'


def govde(metin: str) -> str:
    """Markdown metnini, her `<!-- pdf:sayfa -->` bölümü ayrı bir A4 sayfası olan HTML'e çevirir."""
    cevirici = MarkdownIt("commonmark", {"html": True, "typographer": True}).enable(["table", "smartquotes"])
    sayfalar = metin.split("<!-- pdf:sayfa -->")
    parcalar = []
    for no, sayfa in enumerate(sayfalar, 1):
        h = cevirici.render(sayfa)
        h = re.sub(r"<!-- pdf:sinif=(\w+) -->\s*<table>", r'<table class="\1">', h)
        h = re.sub(r'<p><img src="(?P<kaynak>[^"]+)" alt="(?P<alt>[^"]*)" ?/?></p>\s*<p>(?P<baslik><strong>Şekil.*?)</p>',
                   _sekil, h, flags=re.S)
        h = re.sub(r'href="([^"]+)"', _baglanti, h)
        parcalar.append(f'<section class="sayfa s{no}"><div class="alan"></div><div class="icerik">{h}</div>'
                        f'<footer><span>{ALTBILGI}</span><span>{no} / {len(sayfalar)}</span></footer></section>')
    return "\n".join(parcalar)


def main() -> None:
    """PDF'i üretir ve HEDEF'in üzerine yazar.

    Sayfa sınırı aşılırsa, bir sayfa taşarsa ya da tarayıcı sayfayı ölçemezse dosyaya dokunmadan SystemExit verir.
    """
    metin = KAYNAK.read_text(encoding="utf-8")
    sayfa_sayisi = metin.count("<!-- pdf:sayfa -->") + 1
    if sayfa_sayisi > SAYFA_SINIRI:
        raise SystemExit(f"Rapor {sayfa_sayisi} sayfa; sınır {SAYFA_SINIRI}.")
    belge = (f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>ResearchPilot proje teslim raporu</title>'
             f'<meta name="author" content="Sude Çakır"><style>{STIL.read_text(encoding="utf-8")}</style></head>'
             f'<body>{govde(metin)}{OLCUM}</body></html>')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as gecici:
        sayfa = Path(gecici) / "rapor.html"
        sayfa.write_text(belge, encoding="utf-8")
        komut = [tarayici(), "--headless=new", f"--user-data-dir={gecici}/profil", "--no-first-run"]
        dom = subprocess.run([*komut, "--dump-dom", sayfa.as_uri()], capture_output=True, timeout=90).stdout.decode("utf-8")
        olcum = re.search(r'data-doluluk="([\d,]+)"', dom)
        if not olcum:
            raise SystemExit("Sayfa ölçülemedi; tarayıcı çalışmadı.")
        doluluk = [int(x) for x in olcum[1].split(",")]
        print("Sayfa doluluğu (%):", *doluluk)
        if max(doluluk) > 100:
            raise SystemExit("Bir sayfa taşıyor; PDF yazılmadı.")
        gecici_pdf = Path(gecici) / "rapor.pdf"
        subprocess.run([*komut, "--no-pdf-header-footer", f"--print-to-pdf={gecici_pdf}", sayfa.as_uri()],
                       capture_output=True, timeout=120, check=True)
        HEDEF.write_bytes(gecici_pdf.read_bytes())
    print(f"Yazıldı: {HEDEF.relative_to(KOK)} ({HEDEF.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    sys.exit(main())
