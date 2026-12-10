"""Test yardımcıları: ağsız, bağımlılıksız sentetik PDF üretimi."""
from __future__ import annotations

import io

import pytest
from pypdf import PdfReader, PdfWriter


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_pdf(pages: list[str], line_chars: int = 85) -> bytes:
    """Her sayfası verilen (ASCII) metni içeren geçerli bir PDF üretir. Boş metin = metinsiz sayfa."""
    objects: list[bytes] = []
    page_ids = [3 + 2 * i for i in range(len(pages))]
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>".encode())
    font_id = 3 + 2 * len(pages)
    for i, text in enumerate(pages):
        words, lines, cur = text.split(), [], ""
        for w in words:
            if cur and len(cur) + 1 + len(w) > line_chars:
                lines.append(cur)
                cur = w
            else:
                cur = f"{cur} {w}".strip()
        if cur:
            lines.append(cur)
        body = "BT /F1 10 Tf 40 800 Td 13 TL " + " ".join(f"({_escape(ln)}) Tj T*" for ln in lines) + " ET"
        content_id = page_ids[i] + 1
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents {content_id} 0 R "
                       f"/Resources << /Font << /F1 {font_id} 0 R >> >> >>".encode())
        stream = body.encode("latin-1")
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for n, obj in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{n} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for off in offsets:
        out.write(f"{off:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def encrypt_pdf(data: bytes, password: str = "gizli") -> bytes:
    writer = PdfWriter()
    for page in PdfReader(io.BytesIO(data)).pages:
        writer.add_page(page)
    writer.encrypt(password)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


SAYFA_1 = ("Bu calismada Turkce duygu analizi icin BERTurk modeli kullanildi. "
           "Veri seti 15000 urun yorumundan olusmaktadir. Model F1 skoru 0.91 olarak raporlanmistir. ")
SAYFA_2 = ("Sinirliliklar bolumunde veri setinin tek bir alana ait oldugu belirtilmistir. "
           "Gelecek calismalarda farkli alanlardan veri toplanmasi onerilmektedir. ")


@pytest.fixture
def ornek_pdf() -> bytes:
    return make_pdf([SAYFA_1 * 3, SAYFA_2 * 3, "Kaynakca ve ekler. " * 10])


def make_layout_pdf(first_page: list[tuple[str, float, float, float, bool]], extra_pages: list[str] = (),
                    title_meta: str | None = None) -> bytes:
    """İlk sayfası yazı düzeniyle tanımlı PDF: (metin, yazı boyutu, x, y, döndürülmüş_mü).
    Gerçek makale düzenlerini (lisans notu, büyük başlık, arXiv yan damgası, dergi künyesi) taklit eder."""
    from pypdf import PdfWriter as _W
    from pypdf.generic import NameObject, TextStringObject
    body = []
    for text, size, x, y, rotated in first_page:
        matrix = "0 1 -1 0" if rotated else "1 0 0 1"
        body.append(f"BT /F1 {size} Tf {matrix} {x} {y} Tm ({_escape(text)}) Tj ET")
    rest = make_pdf(list(extra_pages)) if extra_pages else None
    base = make_pdf(["x"])  # tek sayfalık iskelet; içeriği aşağıda değiştirilir
    reader = PdfReader(io.BytesIO(base))
    writer = _W()
    writer.append(reader)
    from pypdf.generic import DecodedStreamObject
    stream = DecodedStreamObject()
    stream.set_data(" ".join(body).encode("latin-1"))
    writer.pages[0][NameObject("/Contents")] = writer._add_object(stream)
    if rest:
        writer.append(PdfReader(io.BytesIO(rest)))
    if title_meta is not None:
        writer.add_metadata({"/Title": TextStringObject(title_meta)})
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


GOVDE = ("The dominant sequence transduction models are based on complex recurrent or convolutional neural "
         "networks that include an encoder and a decoder. ")
