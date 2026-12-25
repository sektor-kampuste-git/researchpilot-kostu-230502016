"""İz kaydı (SPEC KK18): her model işlemi ve işlemin her HTTP isteği için kim, ne zaman, hangi model, kaç token, sonuç ne.

İki kayıt türü vardır ve `operation_id` ile bağlanır:
- `TraceRecord`: kullanıcının başlattığı işlemin toplamı (eski satırlarla aynı biçim).
- `RequestRecord` (`kind="istek"`): sağlayıcıya gönderilen TEK istek. Yeniden deneme, düzeltme, yedek sağlayıcı, zaman
  aşımı ve bağlantı hatası ayrı satırdır. Toplam ve tekil satırlar birlikte toplanmamalıdır (çift sayım olur).
  Makale arama (gömme) istekleri `kind="gömme"` ile AYRI tutulur; işlem toplamlarına ve oturum hakkına girmez.
  24 Ara 2026 öncesi dosyalarda gömme satırı yoktur: bu, gömme isteği yapılmadığı anlamına gelmez.

Gizlilik: soru, cevap, belge metni, makale başlığı ve dosya adı KAYDEDİLMEZ; kayıtlarda bunlar için alan yoktur. İstek
gövdesi hiç okunmaz, cevap gövdesinden yalnız `usage` sayıları alınır; gömme vektörleri saklanmaz. Hata metni değil, hata türü yazılır.
Kayıtlar oturumda tutulur (arayüz yalnız kendi oturumunu gösterir) ve `izler/YYYY-AA-GG.jsonl` dosyasına eklenir.
Streamlit Cloud'da disk geçicidir: dosya, uygulama yeniden başlayınca silinir.
"""
from __future__ import annotations

import json
import logging
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from researchpilot.quota import HTTP_CLIENT_TYPES, QuotaExceeded

log = logging.getLogger("researchpilot.tracing")
TRACE_DIR = Path(__file__).resolve().parent.parent / "izler"  # .gitignore'da
_LOCK = threading.Lock()
EMBEDDING = "gömme"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class TraceRecord:
    """Kullanıcının başlattığı bir işlemin toplam satırı.

    Soru, cevap, belge metni, başlık ve dosya adı için bilerek alan yoktur. Toplamlar, aynı işlemin `RequestRecord`
    satırlarıyla birlikte toplanmaz (çift sayım olur).
    """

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
    time_utc: str = field(default_factory=_now)
    operation_id: str = ""  # 24 Ara 2026 öncesi satırlarda yoktur: o işlemlerin tekil kaydı da yoktur
    unknown_usage: int = 0  # token sayısı bildirilmeyen istekler; token toplamları bunları içermez


@dataclass
class RequestRecord:
    """Sağlayıcıya giden tek HTTP isteği.

    Gönderimden önce açılır, cevap gelince tamamlanır; bu yüzden `TraceRecord`'un aksine değiştirilebilir. None, "ölçülmedi"
    demektir ve sıfır sayılmaz.
    """

    operation_id: str
    session: str
    operation: str
    sequence: int                     # işlem içindeki sıra (1'den başlar)
    provider: str                     # isteğin gerçekten gittiği sağlayıcı ve model
    model: str
    stage: str = ""                   # uygulamanın sabit aşama adı (ör. "Yöntem"); model ya da belge metni değil
    prompt_version: str = ""
    retry: int = 0                    # SDK'nın yeniden deneme numarası (429, 5xx, zaman aşımı); 0 = ilk gönderim
    correction: bool = False          # doğrulanamayan çıktı için düzeltme isteği
    fallback: bool = False            # yedek sağlayıcıya gitti
    status: str = "gönderildi"        # başarılı / geçersiz çıktı (cevap geldi, kullanılamadı) / hata
    http_status: int | None = None    # None: cevap gelmedi
    error_kind: str = ""
    input_tokens: int | None = None   # None: bildirilmedi (sıfır tüketim demek DEĞİLDİR)
    output_tokens: int | None = None
    latency_ms: int = 0
    time_utc: str = field(default_factory=_now)
    kind: str = "istek"               # istek (üretken model) / gömme (makale arama; çıktı token'ı yoktur)

    @property
    def usage_known(self) -> bool:
        """Maliyet hesabına yetecek token bilgisi var mı? Gömmede girdi, üretken modelde girdi ve çıktı gerekir."""
        return self.input_tokens is not None and (self.kind == EMBEDDING or self.output_tokens is not None)


def write_trace(record: TraceRecord | RequestRecord) -> None:
    """Kaydı günlük JSONL dosyasına ekle. Disk hatası uygulamayı durdurmaz."""
    line = json.dumps(asdict(record), ensure_ascii=False)
    try:
        with _LOCK:
            TRACE_DIR.mkdir(parents=True, exist_ok=True)
            with open(TRACE_DIR / f"{record.time_utc[:10]}.jsonl", "a", encoding="utf-8") as f:
                f.write(line + "\n")
    except OSError as exc:
        log.warning("İz dosyasına yazılamadı: %s", type(exc).__name__)


# ---------------------------------------------------------------- tekil istekler

_UNUSABLE = {"validation", "length", "empty", "bad_output"}  # cevap geldi ama kullanılamadı (LLMError.kind)


def _http_error_kind(status: int) -> str:
    """HTTP durum kodunu izlerde kullanılan hata türüne çevirir; 400'den küçük kodda boş metin döner."""
    if status < 400:
        return ""
    if status >= 500:
        return "server"
    return {401: "auth", 403: "auth", 404: "not_found", 408: "timeout", 429: "rate_limit"}.get(status, "bad_request")


def _count(value: Any) -> int | None:
    """Hizmetin bildirdiği token sayısı; eksik, negatif ya da sayı olmayan değer None olur, sıfıra çevrilmez."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


class RequestLog:
    """Tek bir kullanıcı işleminin istekleri. Aynı istemciyi kullanan oturumlar karışmaz: etkin günlük `ContextVar`
    içindedir, her oturum kendi iş parçacığında çalışır."""

    def __init__(self, session: str, operation: str):
        self.session, self.operation = session, operation
        self.operation_id = uuid.uuid4().hex[:12]
        self.records: list[RequestRecord] = []     # yalnız üretken model istekleri
        self.embeddings: list[RequestRecord] = []  # makale arama istekleri; model toplamlarına karışmaz
        self._stage, self._version, self._correction = "", "", False
        self._call_start = 0  # etkin model çağrısının ilk kaydı

    @property
    def unknown_usage(self) -> int:
        """Token sayısı bildirilmeyen üretken model isteği sayısı; gömme istekleri dahil değildir."""
        return sum(not r.usage_known for r in self.records)

    @contextmanager
    def call(self, stage: str, prompt_version: str, correction: bool = False) -> Iterator[None]:
        """Bir model çağrısı: düzeltme, yeniden deneme ve yedek nedeniyle birden çok HTTP isteği içerebilir."""
        self._stage, self._version, self._correction = stage, prompt_version, correction
        self._call_start = len(self.records)
        try:
            yield
        except Exception as exc:
            kind = getattr(exc, "kind", "")
            if kind in _UNUSABLE and len(self.records) > self._call_start:
                last = self.records[-1]
                last.status, last.error_kind = "geçersiz çıktı", kind
            raise

    def _start(self, provider: str, model: str, fallback: bool, retry: int) -> RequestRecord:
        """Yeni üretken model isteği için kayıt açar ve isteğin türünü önceki kayıtlardan çıkarır.

        Aynı çağrıda, SDK'nın yeniden denemesi olmayan ikinci istek düzeltme sayılır; başarılı görünen önceki kayıt da
        "geçersiz çıktı" yapılır.
        """
        same = [r for r in self.records[self._call_start:] if r.fallback == fallback]
        correction = self._correction
        if same and retry:
            correction = same[-1].correction
        elif same:  # aynı çağrıda, yeniden deneme olmayan ikinci istek: önceki çıktı şemadan geçmedi (Instructor)
            correction = True
            if same[-1].status == "başarılı":
                same[-1].status, same[-1].error_kind = "geçersiz çıktı", "validation"
        record = RequestRecord(self.operation_id, self.session, self.operation, len(self.records) + 1, provider, model,
                               stage=self._stage, prompt_version=self._version, retry=retry, correction=correction,
                               fallback=fallback)
        self.records.append(record)
        return record

    def _start_embedding(self, provider: str, model: str, retry: int) -> RequestRecord:
        record = RequestRecord(self.operation_id, self.session, self.operation, len(self.embeddings) + 1, provider, model,
                               stage="Makale arama", retry=retry, kind=EMBEDDING)
        self.embeddings.append(record)
        return record


_ACTIVE: ContextVar[RequestLog | None] = ContextVar("researchpilot_request_log", default=None)


@contextmanager
def collect_requests(request_log: RequestLog) -> Iterator[RequestLog]:
    """Blok içinde gönderilen istekler `request_log`'a yazılır; işlem hata verse de satırlar dosyaya eklenir."""
    token = _ACTIVE.set(request_log)
    try:
        yield request_log
    finally:
        _ACTIVE.reset(token)
        for record in [*request_log.records, *request_log.embeddings]:
            write_trace(record)


def _finish(record: RequestRecord, response: Any) -> None:
    """Durum kodunu ve yalnız `usage` sayılarını al. Ayrıştırılamayan cevap 'bilinmiyor' kalır, uygulama etkilenmez."""
    try:
        record.http_status = int(response.status_code)
        record.error_kind = _http_error_kind(record.http_status)
        record.status = "hata" if record.error_kind else "başarılı"
        body = response.json()
        usage = body.get("usage") or {}
        if record.kind == EMBEDDING:
            # Boş olmayan metnin token'ı sıfır olamaz: 0, ölçüm değil "bildirilmedi" sayılır.
            record.input_tokens = _count(usage.get("prompt_tokens")) or _count(usage.get("total_tokens")) or None
            if not record.error_kind and not body.get("data"):
                record.status, record.error_kind = "geçersiz çıktı", "empty"
            return
        record.input_tokens, record.output_tokens = _count(usage.get("prompt_tokens")), _count(usage.get("completion_tokens"))
    except Exception as exc:  # noqa: BLE001 — iz kaydı model cevabını asla bozmaz
        log.debug("Kullanım bilgisi okunamadı: %s", type(exc).__name__)


def watch_requests(openai_client: Any, provider: str, model: str, *, fallback: bool = False,
                   embedding: bool = False) -> bool:
    """İstemcinin her HTTP gönderimini etkin günlüğe yaz (SDK'nın yeniden denemeleri de `send`'den geçer).

    İstek, cevap ve hatalar olduğu gibi geçer. Kota dolu olduğu için gönderilmeyen istek kaydedilmez."""
    http = getattr(openai_client, "_client", None)
    if not isinstance(http, HTTP_CLIENT_TYPES):
        return False
    send = http.send

    def observed(request: Any, *args: Any, **kwargs: Any) -> Any:
        active = _ACTIVE.get()
        if active is None:
            return send(request, *args, **kwargs)
        retry = request.headers.get("x-stainless-retry-count", "0")
        retry_no = int(retry) if retry.isdigit() else 0
        record = (active._start_embedding(provider, model, retry_no) if embedding
                  else active._start(provider, model, fallback, retry_no))
        t0 = time.perf_counter()
        try:
            response = send(request, *args, **kwargs)
        except QuotaExceeded:
            (active.embeddings if embedding else active.records).remove(record)
            raise
        except BaseException as exc:
            timed_out = any(c.__name__ == "TimeoutException" for c in type(exc).__mro__)
            record.status, record.error_kind = "hata", "timeout" if timed_out else "connection"
            record.latency_ms = round((time.perf_counter() - t0) * 1000)
            raise
        record.latency_ms = round((time.perf_counter() - t0) * 1000)
        _finish(record, response)
        return response

    http.send = observed
    return True


def watch_llm(llm: Any) -> None:
    """`LLMClient`'ın birincil ve yedek istemcisini izle (istemci kurulduktan sonra bir kez)."""
    for cfg, fallback in ((llm.primary, False), (llm.fallback, True)):
        if cfg is not None:
            watch_requests(llm._clients[id(cfg)], cfg.name, cfg.model, fallback=fallback)


def watch_embedder(embedder: Any) -> None:
    """Gömme istemcisini izle (kurulduktan sonra bir kez). Önbellekten karşılanan metin istek göndermez, kaydedilmez."""
    watch_requests(getattr(embedder, "_client", None), embedder.cfg.name, embedder.cfg.model, embedding=True)


class TracedLLM:
    """Model çağrısına aşama adı ve istem sürümü ekler; çağrının kendisini değiştirmez.

    `describe(response_model)` → (aşama, istem sürümü, düzeltme mi)."""

    def __init__(self, llm: Any, request_log: RequestLog, describe: Callable[[Any], tuple[str, str, bool]]):
        self._llm, self._log, self._describe = llm, request_log, describe

    def structured(self, messages: list[dict], response_model: Any, **kwargs: Any) -> Any:
        with self._log.call(*self._describe(response_model)):
            return self._llm.structured(messages, response_model, **kwargs)

    def chat(self, messages: list[dict], **kwargs: Any) -> Any:
        with self._log.call(*self._describe(None)):
            return self._llm.chat(messages, **kwargs)

    def __getattr__(self, name: str) -> Any:
        """Burada tanımlı olmayan öznitelikler (ör. `primary`, `quota`) sarılan istemciden okunur."""
        return getattr(self._llm, name)
