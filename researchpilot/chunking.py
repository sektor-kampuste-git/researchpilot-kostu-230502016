"""Sayfa içi parçalama (SPEC KK2).

Bir parça hiçbir zaman iki sayfaya yayılmaz; bu sayede her atıf tek ve kesin bir sayfa numarası taşır.
Sayfa metni cümlelere bölünür, cümleler hedef uzunluğa kadar birleştirilir, komşu parçalar arasında
cümle düzeyinde örtüşme bırakılır. Başlangıç değerleri (≈900 karakter, ≈150 örtüşme) Faz 4'te
eval ile karşılaştırılacak.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from researchpilot.ingest import Document

# Cümle sonu: . ! ? ardından boşluk ve büyük harf/rakam/açılış işareti (Türkçe büyük harfler dahil).
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9\"'(\[])")
MIN_CHUNK_CHARS = 40


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    page: int
    order: int  # belge içindeki sıra
    text: str


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_SPLIT.split(text) if s.strip()]


def _hard_split(sentence: str, size: int) -> list[str]:
    """Hedeften uzun tek bir 'cümle' (ör. tablo satırları) kelime sınırından bölünür."""
    words, parts, current = sentence.split(" "), [], ""
    for w in words:
        if current and len(current) + 1 + len(w) > size:
            parts.append(current)
            current = w
        else:
            current = f"{current} {w}".strip()
    if current:
        parts.append(current)
    return parts


def chunk_page(text: str, target_chars: int = 900, overlap_chars: int = 150) -> list[str]:
    if overlap_chars >= target_chars:
        raise ValueError("Örtüşme, hedef parça boyutundan küçük olmalı.")
    sentences = []
    for s in split_sentences(text):
        sentences.extend(_hard_split(s, target_chars) if len(s) > target_chars else [s])

    chunks: list[str] = []
    window: list[str] = []
    for s in sentences:
        if window and len(" ".join(window + [s])) > target_chars:
            chunks.append(" ".join(window))
            # Örtüşme: önceki parçanın son cümlelerinden overlap_chars kadarını taşı.
            carry: list[str] = []
            for prev in reversed(window):
                if len(" ".join([prev] + carry)) > overlap_chars:
                    break
                carry.insert(0, prev)
            # Örtüşme + yeni cümle hedefi aşıyorsa örtüşmeden vazgeç (parça boyutu sınırı korunur).
            window = carry if len(" ".join(carry + [s])) <= target_chars else []
        window.append(s)
    if window:
        tail = " ".join(window)
        if chunks and len(tail) < MIN_CHUNK_CHARS and len(chunks[-1]) + 1 + len(tail) <= target_chars:
            chunks[-1] = f"{chunks[-1]} {tail}"  # çok kısa kuyruk, aynı sayfadaki önceki parçaya eklenir
        else:
            chunks.append(tail)
    return [c for c in chunks if len(c) >= MIN_CHUNK_CHARS or len(chunks) == 1]


def chunk_document(doc: Document, target_chars: int = 900, overlap_chars: int = 150) -> list[Chunk]:
    out: list[Chunk] = []
    for page in doc.pages:
        if not page.text:
            continue
        for i, text in enumerate(chunk_page(page.text, target_chars, overlap_chars)):
            out.append(Chunk(f"{doc.doc_id}:p{page.number}:c{i}", doc.doc_id, page.number, len(out), text))
    return out
