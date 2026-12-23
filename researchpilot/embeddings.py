"""Gömme (embedding) hesaplama ve önbellek.

- Gömme sağlayıcısı üretim sağlayıcısından bağımsızdır (EMBED_*).
- Önbellek anahtarı = sha256(model | boyut | metin). Model veya boyut değişirse eski vektörler
  kullanılmaz; indeks yeni gömmelerle kurulur (sessiz uyumsuzluk olmaz).
- Disk önbelleği YALNIZCA lisansı doğrulanmış örnek derlem için kullanılır. Kullanıcı yüklemelerinin
  gömmeleri bellekte tutulur, diske yazılmaz (karar O7).
- Vektörler birim uzunluğa normalleştirilir (768 boyutta Gemini normalleştirilmemiş vektör döndürür).
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import openai

from researchpilot.config import ProviderConfig
from researchpilot.quota import DAILY_LIMIT_MSG, DailyQuota, QuotaExceeded, guard_http_client


class EmbeddingError(Exception):
    """Gömme hizmeti kullanılamıyor; çağıran taraf yalnızca-BM25 moduna düşebilir."""


def cache_key(model: str, dimensions: int | None, text: str) -> str:
    return hashlib.sha256(f"{model}|{dimensions or 0}|{text}".encode("utf-8")).hexdigest()


def _normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (matrix / norms).astype(np.float32)


class Embedder:
    def __init__(self, cfg: ProviderConfig, *, dimensions: int | None = None, cache_file: Path | None = None,
                 batch_size: int = 32, timeout_s: float = 60.0, max_retries: int = 2,
                 client_factory: Callable[..., Any] = openai.OpenAI, quota: DailyQuota | None = None):
        self.cfg = cfg
        self.dimensions = dimensions
        self.cache_file = cache_file
        self.batch_size = batch_size
        self._client = client_factory(base_url=cfg.base_url, api_key=cfg.api_key,
                                      timeout=timeout_s, max_retries=max_retries)
        self._memory: dict[str, np.ndarray] = {}
        self.api_calls = 0  # başarılı gömme çağrıları (bilgi amaçlı; kota HTTP düzeyinde düşülür)
        if quota is not None:
            guard_http_client(self._client, quota)
        if cache_file and cache_file.exists():
            self._load_disk()

    @property
    def model_tag(self) -> str:
        """İndeksin hangi gömmeyle kurulduğunu etiketler (uyumsuzluk tespiti)."""
        return f"{self.cfg.model}@{self.dimensions or 'varsayılan'}"

    def _load_disk(self) -> None:
        data = np.load(self.cache_file, allow_pickle=False)
        keys = json.loads(self.cache_file.with_suffix(".keys.json").read_text(encoding="utf-8"))
        for k, v in zip(keys, data["vectors"]):
            self._memory[k] = v

    def forget(self, texts: list[str]) -> None:
        """Kullanıcının kaldırdığı belgenin vektörlerini bellekten sil."""
        for t in texts:
            self._memory.pop(cache_key(self.cfg.model, self.dimensions, t), None)

    def save_disk(self) -> None:
        """Yalnızca örnek derlem önbelleği için çağrılır."""
        if not self.cache_file:
            raise ValueError("Disk önbelleği tanımlı değil.")
        keys = list(self._memory)
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(self.cache_file, vectors=np.stack([self._memory[k] for k in keys]))
        self.cache_file.with_suffix(".keys.json").write_text(json.dumps(keys), encoding="utf-8")

    def embed(self, texts: list[str]) -> np.ndarray:
        """Metinleri (n, d) boyutlu, normalleştirilmiş float32 matrise çevir."""
        keys = [cache_key(self.cfg.model, self.dimensions, t) for t in texts]
        missing = [(k, t) for k, t in dict(zip(keys, texts)).items() if k not in self._memory]
        for i in range(0, len(missing), self.batch_size):
            batch = missing[i:i + self.batch_size]
            kwargs = {"dimensions": self.dimensions} if self.dimensions else {}
            try:
                response = self._client.embeddings.create(model=self.cfg.model, input=[t for _, t in batch], **kwargs)
            except QuotaExceeded:
                raise EmbeddingError(DAILY_LIMIT_MSG) from None
            except openai.OpenAIError as exc:
                raise EmbeddingError(f"{self.cfg.name}: gömme hizmetine ulaşılamadı ({type(exc).__name__}).") from None
            self.api_calls += 1
            data = list(response.data)
            if all(d.index is not None for d in data):  # Gemini bazen index=None döndürür: o zaman gelen sıra
                data.sort(key=lambda d: d.index)
            vectors = _normalize(np.array([d.embedding for d in data]))
            if len(vectors) != len(batch):
                raise EmbeddingError("Gömme hizmeti beklenen sayıda vektör döndürmedi.")
            for (k, _), v in zip(batch, vectors):
                self._memory[k] = v
        return np.stack([self._memory[k] for k in keys]) if keys else np.zeros((0, self.dimensions or 0), np.float32)
