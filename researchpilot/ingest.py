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
    # Başlığın kaynağı: "künye" (örnek derlem), "pdf-düzen" (ilk sayfa yazı düzeni), "pdf-bilgi" (PDF metadata),
    # "dosya-adı" (güvenilir başlık bulunamadı), "kullanıcı" (arayüzde düzenlendi)
    title_source: str = "künye"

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


# --- Başlık çıkarma -----------------------------------------------------------------------------
# Genel ilke: akademik makalede başlık, ilk sayfada en büyük yazıyla basılmış (döndürülmemiş) metin
# bloğudur. Elenenler: dikey yan damgalar (arXiv), kısa dergi künyesi/logo satırları, adres/DOI kalıpları.
# Lisans/telif notları normal metin boyutunda olduğu için en büyük blok seçimine girmez
# (manuel testte bulundu: eski yöntem "Attention Is All You Need" başlığına lisans notunu katıyordu).
TITLE_MIN_WORDS = 3
TITLE_MAX_CHARS = 250
_MASTHEAD = re.compile(r"\b(journal|proceedings|conference|workshop|transactions|symposium|dergisi|"
                       r"volume|issue|issn|arxiv|doi|preprint)\b", re.IGNORECASE)
_NOT_TITLE = re.compile(r"https?://|www\.|@|\bdoi\s*:|\barxiv\s*:|©|\bcopyright\b|\blicen[cs]e\b|"
                        r"\bpermission\b|\ball rights reserved\b", re.IGNORECASE)
_PLACEHOLDER_META = re.compile(r"^(title|untitled|başlıksız|document\d*|microsoft word\b.*|.*\.(pdf|docx?|tex))$",
                               re.IGNORECASE)


@dataclass
class _Block:
    size: float
    lines: list[str]

    @property
    def text(self) -> str:
        return _join(self.lines)


def _layout_blocks(page) -> list[_Block]:
    """İlk sayfadaki metni (yazı boyutu, satır, blok) olarak grupla; döndürülmüş metni at."""
    frags: list[list] = []

    def visit(text, cm, tm, font, size):
        if not text.strip():
            if frags and text:
                frags[-1][2] += text
            return
        a, b = tm[0] * cm[0] + tm[1] * cm[2], tm[0] * cm[1] + tm[1] * cm[3]
        c, d = tm[2] * cm[0] + tm[3] * cm[2], tm[2] * cm[1] + tm[3] * cm[3]
        if abs(b) > 1e-3 or abs(c) > 1e-3 or a <= 0:
            return  # döndürülmüş/aynalanmış metin (ör. arXiv yan damgası)
        y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
        frags.append([round(size * abs(d), 1), y, text])

    page.extract_text(visitor_text=visit)
    lines: list[list] = []  # [boyut, y, metin]
    for size, y, text in frags:
        if lines and abs(lines[-1][0] - size) <= 0.3 and abs(lines[-1][1] - y) < 0.5 * size:
            lines[-1][2] += text
        else:
            lines.append([size, y, text])
    blocks: list[tuple[_Block, float]] = []  # (blok, son satırın y'si)
    for size, y, text in lines:
        if blocks and abs(blocks[-1][0].size - size) <= 0.3 and 0 < blocks[-1][1] - y <= 1.8 * size:
            blocks[-1][0].lines.append(text)
            blocks[-1] = (blocks[-1][0], y)
        else:
            blocks.append((_Block(size, [text]), y))
    return [b for b, _ in blocks]


def _join(parts: list[str]) -> str:
    return re.sub(r"\s+", " ", " ".join(parts)).strip()


def _first_language_part(block: _Block) -> str:
    """İki dilli başlık bloklarında (Türkçe + İngilizce) yalnızca ilk dildeki başlığı al."""
    if len(block.lines) < 2:
        return block.text
    first = detect_lang(_join(block.lines[:2]))
    for k in range(1, len(block.lines)):
        head, tail = _join(block.lines[:k]), _join(block.lines[k:])
        # Kısa satırlar ("Analizi") dil tespiti için güvenilmez: yalnızca ≥3 kelimelik satırda bölünür.
        if (len(block.lines[k].split()) >= TITLE_MIN_WORDS
                and detect_lang(block.lines[k]) != first and detect_lang(tail) != first
                and len(head.split()) >= TITLE_MIN_WORDS and len(tail.split()) >= TITLE_MIN_WORDS
                and tail[:1].isupper()):
            return head
    return block.text


def is_plausible_title(text: str) -> bool:
    words = text.split()
    if not (TITLE_MIN_WORDS <= len(words) and 10 <= len(text) <= TITLE_MAX_CHARS):
        return False
    if _NOT_TITLE.search(text):
        return False
    if _MASTHEAD.search(text) and len(words) <= 6:
        return False  # kısa dergi/konferans künyesi satırı
    return sum(ch.isalpha() for ch in text) >= 0.6 * len(text.replace(" ", ""))


def _clean_title(text: str) -> str:
    text = fix_latex_accents(_HYPHEN_BREAK.sub(r"\1\2", text))
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"[\s*†‡∗]+$", "", text)  # sondaki dipnot işaretleri


def title_from_layout(page) -> str | None:
    try:
        blocks = _layout_blocks(page)
    except Exception:  # noqa: BLE001 — düzen okunamazsa sonraki yönteme geçilir
        return None
    if not blocks:
        return None
    # Asıl metin boyutu: en çok karakterin basıldığı boyut. Başlık bundan belirgin biçimde büyük olmalı;
    # tek boyutlu PDF'lerde rastgele bir paragraf başlık sanılmaz (dosya adına düşülür).
    weight: Counter = Counter()
    for b in blocks:
        weight[b.size] += len(b.text)
    body_size = weight.most_common(1)[0][0]
    candidates = [b for b in blocks if b.size >= body_size + 1.0
                  and is_plausible_title(_clean_title(_first_language_part(b)))]
    if not candidates:
        return None
    largest = max(b.size for b in candidates)
    best = next(b for b in candidates if b.size == largest)  # en büyük yazılı ilk blok
    return _clean_title(_first_language_part(best))


def guess_title(reader: PdfReader, filename: str) -> tuple[str, str]:
    """(başlık, kaynak). Sıra: ilk sayfa yazı düzeni → PDF metadata → dosya adı."""
    title = title_from_layout(reader.pages[0])
    if title:
        return title, "pdf-düzen"
    try:
        meta = _clean_title(str((reader.metadata or {}).get("/Title") or ""))
    except Exception:  # noqa: BLE001 — bozuk metadata başlık için önemli değil
        meta = ""
    if meta and not _PLACEHOLDER_META.match(meta) and is_plausible_title(meta):
        return meta, "pdf-bilgi"
    return Path(filename).stem.replace("_", " ").strip() or filename, "dosya-adı"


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
    title_source = "künye"
    if not title:
        title, title_source = guess_title(reader, filename)
    return Document(
        doc_id=f"doc-{digest[:12]}",
        title=title,
        filename=filename,
        pages=tuple(Page(i + 1, t) for i, t in enumerate(cleaned)),
        lang=detect_lang(" ".join(cleaned)),
        sha256=digest,
        source=source,
        title_source=title_source,
    )
