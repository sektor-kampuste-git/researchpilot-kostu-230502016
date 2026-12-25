"""Uygulama geneli günlük istek sınırı (ücretsiz API kotasının korunması).

Neden: herkese açık bir dağıtımda oturum başına sınır (MAX_REQUESTS_PER_SESSION) sayfa yenilenerek
sıfırlanabilir. Bu sayaç tüm oturumlarda ortaktır (Streamlit `st.cache_resource` ile tek örnek) ve
Türkiye saatine göre gece yarısı sıfırlanır.

Nasıl sayılır: kota, sağlayıcıya giden **her HTTP isteği gönderilmeden önce** atomik olarak düşülür
(`guard_http_client`, httpx "request" kancası). Böylece aynı noktadan geçen her istek sayılır:
- LLM ve gömme (embedding) istekleri,
- openai SDK'nın kendi yeniden denemeleri (429, 5xx, zaman aşımı) ve Instructor'ın düzeltme denemeleri,
- yedek sağlayıcıya yapılan istekler,
- başarısız olan ve cevabı gelmeyen (zaman aşımı) istekler.
Kota dolmuşsa istek **hiç gönderilmez**. Kontrol ve düşme tek kilit altında yapıldığı için eş zamanlı
oturumlar sınırı aşamaz.

Bilinen sınırlamalar:
- Sayaç süreç belleğindedir; uygulama yeniden başlarsa (uyku sonrası uyanma, yeniden dağıtım,
  platformun süreci yeniden başlatması) sıfırlanır. Kalıcı bir kayıt yoktur.
- Birden fazla süreç (ör. yatay ölçekleme) olsaydı her sürecin ayrı sayacı olurdu; Streamlit Community
  Cloud tek süreçle çalışır (varsayım; belgelerde açıkça yazmıyor).
- Sağlayıcının kendi kotası (Gemini / Groq ücretsiz katman) ayrıca geçerlidir; bu sayaç onun yerine geçmez.
"""
from __future__ import annotations

import threading
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable

import httpx

try:  # openai 3.x varsayılan olarak `httpx` yerine `httpx2` paketinin istemcisini kullanır (alt sınıf değil)
    import httpx2
    HTTP_CLIENT_TYPES: tuple[type, ...] = (httpx.Client, httpx2.Client)
except ImportError:  # pragma: no cover - eski openai sürümleri
    HTTP_CLIENT_TYPES = (httpx.Client,)

TR_TZ = timezone(timedelta(hours=3))  # Türkiye sürekli UTC+3 (yaz saati uygulaması yok)

DAILY_LIMIT_MSG = ("Uygulamanın bugünkü genel istek sınırına ulaşıldı (ücretsiz API kotası koruması). "
                   "Lütfen yarın tekrar deneyin.")


class QuotaExceeded(BaseException):
    """Günlük genel kota dolduğu için HTTP isteği gönderilmedi.

    Bilerek `BaseException`: openai SDK ve Instructor `Exception` türündeki hataları yakalayıp yeniden
    dener ya da sarmalar; bu istisna onlardan geçerek doğrudan bizim istemci sınırımıza ulaşır ve orada
    anlaşılır bir hataya (`LLMError(kind="quota")` / `EmbeddingError`) çevrilir. Böylece kota dolunca
    yeniden deneme ya da yedek sağlayıcı denemesi yapılmaz.
    """


def _today_tr() -> date:
    return datetime.now(TR_TZ).date()


class DailyQuota:
    """İş parçacığı güvenli günlük sayaç. `limit <= 0` sınırı kapatır."""

    def __init__(self, limit: int, *, today: Callable[[], date] = _today_tr):
        self.limit = limit
        self._today = today
        self._lock = threading.Lock()
        self._day: date | None = None
        self._used = 0

    def _roll(self) -> None:
        """Gün değiştiyse sayacı sıfırlar. Kilit almaz: çağıran taraf `_lock`'u tutuyor olmalıdır."""
        day = self._today()
        if day != self._day:
            self._day, self._used = day, 0

    @property
    def enabled(self) -> bool:
        return self.limit > 0

    @property
    def used(self) -> int:
        """Bugün düşülen istek sayısı; başarısız ve cevapsız kalan istekler de dahildir."""
        with self._lock:
            self._roll()
            return self._used

    @property
    def remaining(self) -> int | None:
        """Kalan istek; sınır kapalıysa None."""
        if not self.enabled:
            return None
        return max(0, self.limit - self.used)

    def allows(self, n: int = 1) -> bool:
        """Ön kontrol (arayüz mesajı için): `n` istek daha sığar mı? Kotayı düşmez.

        Asıl sınır `try_acquire` ile her HTTP isteğinde uygulanır; bu kontrol yalnızca işi baştan
        başlatmamak ve kullanıcıya açık bir mesaj göstermek içindir.
        """
        if not self.enabled:
            return True
        with self._lock:
            self._roll()
            return self._used + n <= self.limit

    def try_acquire(self, n: int = 1) -> bool:
        """Atomik kontrol + düşme: yer varsa `n` birim ayır ve True döndür; yoksa hiçbir şey değiştirmeden False."""
        with self._lock:
            self._roll()
            if self.enabled and self._used + n > self.limit:
                return False
            self._used += n
            return True


def guard_http_client(openai_client: Any, quota: DailyQuota) -> bool:
    """openai istemcisinin httpx katmanına kota kancası ekle; her gönderimden önce 1 birim düşülür.

    Kancanın çalıştığı yer `httpx.Client.send` olduğu için SDK'nın her yeniden denemesi ayrı sayılır.
    İstemci httpx kullanmıyorsa (ör. testlerdeki sahte istemci) kanca eklenmez ve False döner.
    """
    http = getattr(openai_client, "_client", None)
    if not isinstance(http, HTTP_CLIENT_TYPES):
        return False

    def _acquire(_request: Any) -> None:
        if not quota.try_acquire(1):
            raise QuotaExceeded(DAILY_LIMIT_MSG)

    hooks = dict(http.event_hooks)
    hooks["request"] = [*hooks.get("request", []), _acquire]
    http.event_hooks = hooks
    return True
