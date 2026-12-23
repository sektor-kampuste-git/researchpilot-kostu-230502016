"""Gösterim temizliği ve iz dosyası (ağsız). Temizlik, uygulamanın kullandığı kurallarla karakter düzeyinde sınanır."""
import json
import re

import pytest

from researchpilot import tracing
from researchpilot.security import safe_markdown

SALDIRILAR = [
    "![x](https://saldirgan.example/a.png?veri=gizli)",
    "[tıkla](https://saldirgan.example)",
    "![x][r]\n\n[r]: https://saldirgan.example/a.png",
    "<img src=https://saldirgan.example/a.png>",
    "<https://saldirgan.example>",
    "\\![x](https://saldirgan.example/a.png)",
    "!\\[x\\](//saldirgan.example/a.png)",
    "`![x](https://saldirgan.example)`",
    "Bakınız https://saldirgan.example/?q=1 ve www.saldirgan.example",
    "HTTPS://SALDIRGAN.EXAMPLE/x",
    "https&#58;//saldirgan.example",
    "$\\href{https://saldirgan.example}{x}$",
]


def _etkin(metin: str) -> str:
    """Kod parçalarını ve kaçışlı karakterleri çıkar: geriye yalnız markdown için ANLAMLI karakterler kalır."""
    return re.sub(r"\\.|`[^`]*`", lambda m: "" if m.group(0)[0] == "`" or m.group(0)[1] in "\\`[]<>&$" else m.group(0),
                  metin, flags=re.S)


@pytest.mark.parametrize("metin", SALDIRILAR)
def test_baglanti_gorsel_ve_html_kurulamaz(metin):
    etkin = _etkin(safe_markdown(metin))
    assert not re.search(r"[\[\]<>&$`]", etkin)
    assert not re.search(r"https?://|www\.", etkin, re.I)


def test_normal_bicim_ve_atiflar_korunur():
    assert safe_markdown("**Sonuç:** %82,9 doğruluk\n- madde") == "**Sonuç:** %82,9 doğruluk\n- madde"
    assert safe_markdown("Doğruluk 82.89 [K1].") == "Doğruluk 82.89 \\[K1\\]."  # ekranda [K1] görünür
    assert safe_markdown(None) == ""


def test_iz_dosyasi_gunluk_jsonl_ve_metin_alani_yok(tmp_path, monkeypatch):
    monkeypatch.setattr(tracing, "TRACE_DIR", tmp_path / "izler")
    kayit = tracing.TraceRecord(session="abc", operation="analiz", status="başarılı", input_tokens=5)
    tracing.write_trace(kayit)
    tracing.write_trace(kayit)
    dosya, = (tmp_path / "izler").iterdir()
    assert dosya.name == f"{kayit.time_utc[:10]}.jsonl"
    satirlar = [json.loads(x) for x in dosya.read_text(encoding="utf-8").splitlines()]
    assert len(satirlar) == 2 and satirlar[0]["input_tokens"] == 5
    assert not {"question", "answer", "text", "title", "filename", "error"} & set(satirlar[0])


def test_iz_yazilamazsa_uygulama_durmaz(tmp_path, monkeypatch):
    engel = tmp_path / "dosya"
    engel.write_text("x")
    monkeypatch.setattr(tracing, "TRACE_DIR", engel)  # klasör açılamaz
    tracing.write_trace(tracing.TraceRecord(session="a", operation="analiz", status="hata"))
