"""İz kaydı (SPEC KK18): her model işlemi için kim, ne zaman, hangi model, kaç token, ne kadar sürdü, sonuç ne.

Gizlilik: soru, cevap, belge metni, makale başlığı ve dosya adı KAYDEDİLMEZ; `TraceRecord` içinde bunlar için alan yoktur.
Kayıtlar oturumda tutulur (arayüz yalnız kendi oturumunu gösterir) ve `izler/YYYY-AA-GG.jsonl` dosyasına eklenir.
Streamlit Cloud'da disk geçicidir: dosya, uygulama yeniden başlayınca silinir.
"""
from __future__ import annotations

import json
import logging
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger("researchpilot.tracing")
TRACE_DIR = Path(__file__).resolve().parent.parent / "izler"  # .gitignore'da
_LOCK = threading.Lock()


@dataclass(frozen=True)
class TraceRecord:
    session: str            # rastgele oturum kimliği; kullanıcıyla ilişkilendirilmez
    operation: str          # soru-cevap / analiz / karşılaştırma / bağlantı testi
    status: str             # başarılı / eksik / hata
    provider: str = ""
    model: str = ""
    prompt_version: str = ""
    documents: int = 0      # yalnız sayı; kimlik veya başlık yok
    requests: int = 0       # sağlayıcıya giden gerçek HTTP istekleri
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    fallback_used: bool = False
    error_kind: str = ""    # hata türü (ör. rate_limit); hata metni değil
    time_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))


def write_trace(record: TraceRecord) -> None:
    """Kaydı günlük JSONL dosyasına ekle. Disk hatası uygulamayı durdurmaz."""
    line = json.dumps(asdict(record), ensure_ascii=False)
    try:
        with _LOCK:
            TRACE_DIR.mkdir(parents=True, exist_ok=True)
            with open(TRACE_DIR / f"{record.time_utc[:10]}.jsonl", "a", encoding="utf-8") as f:
                f.write(line + "\n")
    except OSError as exc:
        log.warning("İz dosyasına yazılamadı: %s", type(exc).__name__)
