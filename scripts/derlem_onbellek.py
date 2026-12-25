"""Örnek derlemin gömmelerini bir kez hesaplayıp data/corpus/gomme_onbellek.npz'ye yazar.

Ücretsiz kota için yavaş çalışır: küçük gruplar, gruplar arası bekleme, kota hatasında 65 sn bekleyip
yeniden deneme. Önbellekte olan parçalar için API çağrısı yapılmaz. Anahtar yazdırılmaz.
Kullanım:  .venv\\Scripts\\python.exe scripts\\derlem_onbellek.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from researchpilot.chunking import chunk_document  # noqa: E402
from researchpilot.config import ConfigError, load_settings  # noqa: E402
from researchpilot.corpus import CHUNK_CHARS, CHUNK_OVERLAP, EMBED_CACHE, load_sample_documents  # noqa: E402
from researchpilot.embeddings import Embedder, EmbeddingError  # noqa: E402

GRUP = 16
BEKLEME_S = 8


def main() -> int:
    """Örnek derlemi gömer ve önbelleği yazar. Önbellekte olmayan parçalar için GERÇEK API isteği gönderir.

    Dönüş: 0 başarı, 1 yapılandırma hatası ya da dört denemede de tamamlanamayan grup. İkinci durumda o ana kadarki vektörler
    kaydedilir; yeniden çalıştırma kaldığı yerden sürer.
    """
    try:
        s = load_settings()
    except ConfigError as exc:
        print(f"Yapılandırma hatası: {exc}")
        return 1
    docs = load_sample_documents(max_mb=s.max_upload_mb, max_pages=s.max_pages)
    metinler = [c.text for d in docs for c in chunk_document(d, CHUNK_CHARS, CHUNK_OVERLAP)]
    e = Embedder(s.embed, dimensions=s.embed_dimensions, cache_file=EMBED_CACHE, batch_size=GRUP,
                 timeout_s=s.timeout_s, max_retries=s.max_retries)
    print(f"{len(docs)} belge, {len(metinler)} parça · model {e.model_tag}")
    t0 = time.perf_counter()
    for i in range(0, len(metinler), GRUP):
        grup = metinler[i:i + GRUP]
        for deneme in range(4):
            onceki = e.api_calls
            try:
                e.embed(grup)
                break
            except EmbeddingError as exc:
                print(f"  {i}: {exc} → 65 sn bekleniyor (deneme {deneme + 1}/4)")
                time.sleep(65)
        else:
            print("Gömme tamamlanamadı; o ana kadarki önbellek kaydediliyor.")
            e.save_disk()
            return 1
        if e.api_calls > onceki and i + GRUP < len(metinler):
            time.sleep(BEKLEME_S)
    e.save_disk()
    print(f"Tamam: {e.api_calls} API çağrısı, {time.perf_counter() - t0:.0f} sn → {EMBED_CACHE.name} "
          f"({EMBED_CACHE.stat().st_size / 1024:.0f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
