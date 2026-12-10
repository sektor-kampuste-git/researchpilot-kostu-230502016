"""PDF alma: doğrulama, sayfa sayfa metin çıkarma ve temizleme (SPEC KK1, KK2).

PDF ve içeriği güvenilmeyen veridir. Burada yalnızca metin çıkarılır; hiçbir içerik çalıştırılmaz.
Taranmış (görüntü) PDF'ler için OCR kapsam dışıdır; metin çıkarılamazsa anlaşılır hata verilir.
"""
from __future__ import annotations

import hashlib
import io
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

PDF_SIGNATURE = b"%PDF-"
MIN_TEXT_CHARS = 200  # Bütün belgede bundan az metin varsa "metin çıkarılamadı" sayılır.


class IngestError(Exception):
    """Kullanıcıya gösterilebilir PDF hatası."""


@dataclass(frozen=True)
class Page:
    number: int  # PDF'in fiziksel sayfa numarası, 1'den başlar
    text: str


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    filename: str
    pages: tuple[Page, ...]
    lang: str  # "tr" | "en"
    sha256: str
    source: str = "yüklenen"  # "örnek" | "yüklenen"

    @property
    def page_count(self) -> int:
        return len(self.pages)


def validate_pdf_bytes(data: bytes, filename: str, max_mb: int) -> None:
    """Uzantı, imza ve boyut kontrolü. Okumadan önce çalışır (KK1)."""
    if not filename.lower().endswith(".pdf"):
        raise IngestError(f"'{filename}' bir PDF dosyası değil. Yalnızca .pdf dosyaları yüklenebilir.")
    if not data:
        raise IngestError(f"'{filename}' boş bir dosya.")
    if len(data) > max_mb * 1024 * 1024:
        raise IngestError(f"'{filename}' {len(data) / 1024 / 1024:.1f} MB; sınır {max_mb} MB.")
    if not data.lstrip()[:5].startswith(PDF_SIGNATURE):
        raise IngestError(f"'{filename}' geçerli bir PDF değil (dosya imzası eşleşmiyor).")


_HYPHEN_BREAK = re.compile(r"(\w)-\n(\w)")
_SPACES = re.compile(r"[ \t ]+")
# LaTeX ile üretilen PDF'lerde Türkçe harfler ayrık aksan olarak çıkar: "Bo˘gaziçi", "S¸evval", "H¨urriyet".
_LATEX_ACCENTS = re.compile(r"([˘¸¨˙])\s?([A-Za-z])|([A-Za-z])\s?([¸])(?: (?=[a-zçğıöşü]))?")
_ACCENT_MAP = {
    ("˘", "g"): "ğ", ("˘", "G"): "Ğ", ("¨", "u"): "ü", ("¨", "U"): "Ü", ("¨", "o"): "ö", ("¨", "O"): "Ö",
    ("˙", "I"): "İ", ("¸", "s"): "ş", ("¸", "S"): "Ş", ("¸", "c"): "ç", ("¸", "C"): "Ç",
}


def fix_latex_accents(text: str) -> str:
    """Ayrık aksanları Türkçe harflere çevir; ﬁ/ﬂ gibi bağlı harfleri NFKC ile aç."""
    def repl(m: re.Match) -> str:
        if m.group(1):  # aksan harften önce: ˘g
            return _ACCENT_MAP.get((m.group(1), m.group(2)), m.group(0))
        return _ACCENT_MAP.get((m.group(4), m.group(3)), m.group(0))  # cedilla harften sonra: S¸ (ardından gelen fazla boşluk da atılır: 'C¸ akıcı')
    return unicodedata.normalize("NFKC", _LATEX_ACCENTS.sub(repl, text))


def _normalize_lines(text: str) -> list[str]:
    text = _HYPHEN_BREAK.sub(r"\1\2", fix_latex_accents(text).replace("\r", "\n"))
    return [_SPACES.sub(" ", line).strip() for line in text.split("\n")]


def _repeated_lines(pages_lines: list[list[str]]) -> set[str]:
    """Sayfaların yarısından fazlasında tekrar eden kısa satırlar (üst/alt bilgi) atılır."""
    if len(pages_lines) < 3:
        return set()
    counts = Counter(line for lines in pages_lines for line in set(lines) if line and len(line) <= 120)
    threshold = len(pages_lines) / 2
    return {line for line, n in counts.items() if n > threshold}


def clean_pages(raw_pages: list[str]) -> list[str]:
    """Tireyle bölünmüş kelimeleri birleştir, üst/alt bilgileri at, satırları tek paragrafa indir."""
    pages_lines = [_normalize_lines(t) for t in raw_pages]
    repeated = _repeated_lines(pages_lines)
    cleaned = []
    for lines in pages_lines:
        kept = [ln for ln in lines if ln and ln not in repeated and not ln.isdigit()]
        cleaned.append(" ".join(kept).strip())
    return cleaned


_TR_CHARS = set("çğıöşüÇĞİÖŞÜ")
_TR_WORDS = {"ve", "bir", "bu", "ile", "için", "olarak", "da", "de", "çalışmada", "olan", "veri"}
_EN_WORDS = {"the", "and", "of", "to", "in", "is", "for", "with", "that", "we", "this"}


def detect_lang(text: str) -> str:
    """Kaba dil tespiti (tr/en): Türkçe karakter oranı + sık kelimeler. Sınırlı ama bağımlılıksız."""
    sample = text[:20000]
    words = re.findall(r"\w+", sample.lower())
    tr_score = sum(w in _TR_WORDS for w in words) + 3 * sum(ch in _TR_CHARS for ch in sample) / 10
    en_score = sum(w in _EN_WORDS for w in words)
    return "tr" if tr_score > en_score else "en"


def _guess_title(reader: PdfReader, first_page: str, filename: str) -> str:
    meta_title = ""
    try:
        meta_title = (reader.metadata.title or "").strip() if reader.metadata else ""
    except Exception:  # noqa: BLE001 — bozuk metadata başlık tahmini için önemli değil
        meta_title = ""
    if 8 <= len(meta_title) <= 250 and not meta_title.lower().endswith((".pdf", ".docx", ".doc")):
        return meta_title
    candidate = first_page[:200].strip()
    return candidate if len(candidate) >= 8 else Path(filename).stem


def load_pdf(data: bytes, filename: str, *, max_mb: int, max_pages: int,
             title: str | None = None, source: str = "yüklenen") -> Document:
    """PDF baytlarını doğrula ve sayfa sayfa temiz metne çevir."""
    validate_pdf_bytes(data, filename, max_mb)
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise IngestError(f"'{filename}' parola korumalı; şifreli PDF'ler desteklenmiyor.")
        page_count = len(reader.pages)
        if page_count == 0:
            raise IngestError(f"'{filename}' hiç sayfa içermiyor.")
        if page_count > max_pages:
            raise IngestError(f"'{filename}' {page_count} sayfa; sınır {max_pages} sayfa.")
        raw_pages = [(p.extract_text() or "") for p in reader.pages]
    except IngestError:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError, OSError) as exc:
        raise IngestError(f"'{filename}' okunamadı; dosya bozuk olabilir.") from exc

    cleaned = clean_pages(raw_pages)
    if sum(len(t) for t in cleaned) < MIN_TEXT_CHARS:
        raise IngestError(f"'{filename}' içinden metin çıkarılamadı (taranmış/görüntü PDF olabilir; OCR desteklenmiyor).")

    digest = hashlib.sha256(data).hexdigest()
    first_text = next((t for t in cleaned if t), "")
    return Document(
        doc_id=f"doc-{digest[:12]}",
        title=title or _guess_title(reader, first_text, filename),
        filename=filename,
        pages=tuple(Page(i + 1, t) for i, t in enumerate(cleaned)),
        lang=detect_lang(" ".join(cleaned)),
        sha256=digest,
        source=source,
    )
