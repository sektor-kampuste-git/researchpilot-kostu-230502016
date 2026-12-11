"""Sağlayıcıdan bağımsız LLM istemcisi (OpenAI uyumlu uç noktalar).

- Tüm model çağrıları buradan geçer; testlerde `client_factory` ile taklit edilir.
- `openai` SDK'nın yerleşik yeniden denemesi (429, 5xx, zaman aşımı) `max_retries` ile kullanılır.
- Geçici hatalarda (kota, zaman aşımı, bağlantı, 5xx) ikincil sağlayıcıya geçilir.
- Yapılandırma hatalarında (yanlış anahtar, model yok) geçiş yapılmaz; kullanıcıya düzeltmesi söylenir.
- Hata mesajları Türkçedir; anahtar ve teknik iz içermez (SPEC KK14).
- `structured()`: Instructor (Mode.JSON) ile Pydantic şemasına uyan çıktı. Doğrulama hatası modele
  geri verilip `validation_retries` kez yeniden denenir; yine geçmezse `LLMError(kind="validation")`.
  Instructor API hatalarını kendi istisnasına sarar; asıl neden açılıp yedek sağlayıcı mantığı korunur.
- Muhasebe: her çağrı için sağlayıcıya giden GERÇEK HTTP istek sayısı (SDK'nın 429/5xx yeniden denemeleri,
  Instructor düzeltme denemeleri, yedek sağlayıcıya geçiş dahil), 429 sayısı, toplam token ve duvar saati süresi
  ölçülür. Başarısız çağrının kullanımı da `LLMError.usage` ile döner (manuel testte bulundu: başarısız
  grubun token ve istekleri hiç sayılmıyordu).
"""
from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any, TypeVar

import httpx
import instructor
import openai
from instructor.core.exceptions import IncompleteOutputException, InstructorRetryException
from pydantic import BaseModel

from researchpilot.config import ProviderConfig
from researchpilot.quota import DAILY_LIMIT_MSG, HTTP_CLIENT_TYPES, DailyQuota, QuotaExceeded, guard_http_client

T = TypeVar("T", bound=BaseModel)
log = logging.getLogger("researchpilot.llm")


@dataclass(frozen=True)
class CallUsage:
    """Bir çağrının gerçek kullanımı (başarısız olsa bile)."""

    http_requests: int = 0   # sağlayıcıya giden tüm HTTP istekleri (yeniden denemeler ve 429'lar dahil)
    rate_limited: int = 0    # 429 (hız/kota sınırı) cevabı sayısı
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0      # duvar saati: hız sınırı beklemeleri dahil


class LLMError(Exception):
    """Kullanıcıya gösterilebilir model hatası."""

    def __init__(self, message: str, *, kind: str, provider: str | None = None, usage: CallUsage | None = None):
        super().__init__(message)
        self.kind = kind
        self.provider = provider
        self.usage = usage


@dataclass(frozen=True)
class LLMResult:
    content: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    fallback_used: bool
    http_requests: int = 1
    rate_limited: int = 0


# Geçici hatalar: ikincil sağlayıcıyı denemeye değer.
_TRANSIENT = (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError, openai.InternalServerError)


def _error_code(exc: openai.APIStatusError) -> tuple[str | None, str]:
    """Sağlayıcı hata gövdesinden kod ve ayrıntı (kullanıcıya gösterilmez; yalnızca sınıflandırma için)."""
    body = exc.body if isinstance(exc.body, dict) else {}
    err = body.get("error", body) if isinstance(body.get("error", body), dict) else {}
    return err.get("code"), str(err.get("failed_generation") or err.get("message") or "")


def _usage_tokens(completion: Any) -> CallUsage:
    u = getattr(completion, "usage", None)
    return CallUsage(input_tokens=(getattr(u, "prompt_tokens", 0) or 0) if u else 0,
                     output_tokens=(getattr(u, "completion_tokens", 0) or 0) if u else 0)


def _extra(cfg: ProviderConfig) -> dict:
    return {"extra_body": {"reasoning_effort": cfg.reasoning_effort}} if cfg.reasoning_effort else {}


def _to_llm_error(exc: Exception, provider: ProviderConfig) -> LLMError:
    p = provider.name
    if isinstance(exc, openai.AuthenticationError):
        return LLMError(f"{p}: API anahtarı geçersiz veya yetkisiz. .env dosyasındaki anahtarı kontrol edin.",
                        kind="auth", provider=p)
    if isinstance(exc, openai.NotFoundError):
        return LLMError(f"{p}: '{provider.model}' modeli bulunamadı. Model adını sağlayıcının listesinden doğrulayın.",
                        kind="not_found", provider=p)
    if isinstance(exc, openai.RateLimitError):
        return LLMError(f"{p}: kullanım kotası veya hız sınırı aşıldı. Biraz bekleyip tekrar deneyin.",
                        kind="rate_limit", provider=p)
    if isinstance(exc, openai.APITimeoutError):
        return LLMError(f"{p}: istek zaman aşımına uğradı.", kind="timeout", provider=p)
    if isinstance(exc, openai.APIConnectionError):
        return LLMError(f"{p}: sağlayıcıya bağlanılamadı. İnternet bağlantınızı kontrol edin.",
                        kind="connection", provider=p)
    if isinstance(exc, openai.InternalServerError):
        return LLMError(f"{p}: sağlayıcı geçici bir sunucu hatası verdi.", kind="server", provider=p)
    if isinstance(exc, openai.BadRequestError):
        code, detail = _error_code(exc)
        if code == "json_validate_failed" and "max completion tokens" in detail:
            # Groq JSON modu: çıktı token sınırında kesilirse kesik metni değil 400 döndürür (canlı testte bulundu).
            return LLMError(f"{p}: cevap, çıktı token sınırına (LLM_MAX_TOKENS) sığmadan kesildi. Daha kısa bir "
                            "soru deneyin, daha az makale seçin veya sınırı yükseltin.", kind="length", provider=p)
        if code == "json_validate_failed":
            return LLMError(f"{p}: model geçerli JSON biçiminde cevap üretemedi. Tekrar deneyin.",
                            kind="bad_output", provider=p)
        return LLMError(f"{p}: istek sağlayıcı tarafından reddedildi (geçersiz istek).", kind="bad_request", provider=p)
    return LLMError(f"{p}: beklenmeyen bir model hatası oluştu.", kind="unknown", provider=p)


class LLMClient:
    """Birincil sağlayıcıyı dener; geçici hatada (varsa) ikincil sağlayıcıya geçer."""

    def __init__(self, primary: ProviderConfig, fallback: ProviderConfig | None = None, *,
                 timeout_s: float = 60.0, max_retries: int = 2, max_tokens: int = 1200,
                 client_factory: Callable[..., Any] = openai.OpenAI, quota: DailyQuota | None = None):
        self.primary = primary
        self.fallback = fallback
        self.max_tokens = max_tokens
        self.quota = quota  # günlük genel kota: her HTTP isteğinden önce atomik olarak düşülür
        self._clients = {
            id(cfg): client_factory(base_url=cfg.base_url, api_key=cfg.api_key,
                                    timeout=timeout_s, max_retries=max_retries)
            for cfg in (primary, fallback) if cfg is not None
        }
        self._structured: dict[int, Any] = {}  # Instructor sarmalayıcıları; ilk structured() çağrısında kurulur
        # İstek sayaçları iş parçacığına özel: Streamlit'te her oturum kendi iş parçacığında çalışır,
        # paylaşılan istemcide oturumların sayıları karışmaz.
        self._local = threading.local()
        for client in self._clients.values():
            http = getattr(client, "_client", None)  # openai SDK'nın kullandığı httpx istemcisi
            # Önceden yalnızca `httpx.Client` aranıyordu; openai 3.x'in varsayılan istemcisi `httpx2.Client`
            # olduğu için kanca gerçek istemcide hiç kurulmuyordu (gerçek istek / 429 sayımı ölçülmüyordu).
            if isinstance(http, HTTP_CLIENT_TYPES):
                hooks = dict(http.event_hooks)
                hooks["response"] = [*hooks.get("response", []), self._count_response]
                http.event_hooks = hooks
            if quota is not None:
                guard_http_client(client, quota)

    def _count_response(self, response: httpx.Response) -> None:
        c = self._counts()
        c[0] += 1
        if response.status_code == 429:
            c[1] += 1

    def _counts(self) -> list[int]:
        if not hasattr(self._local, "counts"):
            self._local.counts = [0, 0]
        return self._local.counts

    def _measured(self, run: Callable[[], Any], result_of: Callable[[Any], LLMResult],
                  with_result: Callable[[Any, LLMResult], Any]) -> Any:
        """Çağrıyı çalıştır; gerçek istek/429/süreyi sonuca ya da hataya ekle."""
        req0, rl0 = self._counts()
        t0 = time.perf_counter()
        try:
            try:
                out = run()
            except LLMError:
                raise
            except QuotaExceeded:
                # Kota dolu: istek gönderilmedi; yeniden deneme ve yedek sağlayıcı denemesi yapılmaz.
                raise LLMError(DAILY_LIMIT_MSG, kind="quota") from None
            except Exception as exc:  # noqa: BLE001 — kullanıcıya ham traceback gösterilmez (manuel test 4, K2)
                # Log'a yalnızca tür adı yazılır: istisna metni model çıktısı/belge metni içerebilir.
                log.error("Beklenmeyen model hatası: %s", type(exc).__name__)
                raise LLMError("Model çağrısı beklenmeyen bir nedenle başarısız oldu. Lütfen tekrar deneyin; "
                               "sorun sürerse diğer sağlayıcıyı seçin.", kind="unknown") from None
        except LLMError as err:
            req, rl = self._counts()[0] - req0, self._counts()[1] - rl0
            prev = err.usage or CallUsage()
            err.usage = CallUsage(http_requests=req, rate_limited=rl, input_tokens=prev.input_tokens,
                                  output_tokens=prev.output_tokens,
                                  latency_ms=round((time.perf_counter() - t0) * 1000))
            raise
        req, rl = self._counts()[0] - req0, self._counts()[1] - rl0
        res = replace(result_of(out), http_requests=max(req, 1), rate_limited=rl,
                      latency_ms=round((time.perf_counter() - t0) * 1000))
        return with_result(out, res)

    def _call(self, cfg: ProviderConfig, messages: list[dict], max_tokens: int, temperature: float,
              fallback_used: bool) -> LLMResult:
        t0 = time.perf_counter()
        response = self._clients[id(cfg)].chat.completions.create(
            model=cfg.model, messages=messages, max_tokens=max_tokens, temperature=temperature, **_extra(cfg),
        )
        usage = response.usage
        content = (response.choices[0].message.content or "").strip()
        if not content:
            # Akıl yürüten modeller token bütçesini gizli akıl yürütmeye harcayıp boş cevap verebilir.
            # Boş cevap sessizce "başarılı" sayılmaz (SPEC KK15 ilkesi).
            raise LLMError(f"{cfg.name}: model boş cevap döndürdü (bitiş nedeni: "
                           f"{response.choices[0].finish_reason}). Token sınırını artırmak gerekebilir.",
                           kind="empty", provider=cfg.name)
        return LLMResult(
            content=content,
            provider=cfg.name,
            model=cfg.model,
            input_tokens=(usage.prompt_tokens or 0) if usage else 0,
            output_tokens=(usage.completion_tokens or 0) if usage else 0,
            latency_ms=round((time.perf_counter() - t0) * 1000),
            fallback_used=fallback_used,
        )

    def _with_fallback(self, call: Callable[[ProviderConfig, bool], Any]) -> Any:
        """Birincili dene; geçici API hatasında (varsa) ikinciliye geç."""
        try:
            return call(self.primary, False)
        except _TRANSIENT as exc:
            if self.fallback is None:
                raise _to_llm_error(exc, self.primary) from None
            primary_error = _to_llm_error(exc, self.primary)
        except openai.OpenAIError as exc:
            raise _to_llm_error(exc, self.primary) from None

        try:
            return call(self.fallback, True)
        except openai.OpenAIError as exc:
            second = _to_llm_error(exc, self.fallback)
            raise LLMError(f"{primary_error} Yedek sağlayıcı da başarısız oldu: {second}",
                           kind=second.kind, provider=self.fallback.name) from None

    def chat(self, messages: list[dict], *, max_tokens: int | None = None, temperature: float = 0.0) -> LLMResult:
        limit = max_tokens or self.max_tokens
        return self._measured(
            lambda: self._with_fallback(lambda cfg, fb: self._call(cfg, messages, limit, temperature, fallback_used=fb)),
            lambda r: r, lambda _, r: r)

    def _structured_call(self, cfg: ProviderConfig, messages: list[dict], response_model: type[T], context: dict,
                         max_tokens: int, temperature: float, validation_retries: int,
                         fallback_used: bool) -> tuple[T, LLMResult]:
        if id(cfg) not in self._structured:
            self._structured[id(cfg)] = instructor.from_openai(self._clients[id(cfg)], mode=instructor.Mode.JSON)
        t0 = time.perf_counter()
        try:
            parsed, completion = self._structured[id(cfg)].chat.completions.create_with_completion(
                model=cfg.model, messages=messages, response_model=response_model, context=context,
                # Instructor max_retries = YENİDEN deneme sayısı (toplam deneme = 1 + max_retries). Önceden
                # +1 verildiği için 1 yerine 2 düzeltme denemesi yapılıyordu (manuel testte "3 deneme" görüldü).
                max_retries=validation_retries, max_tokens=max_tokens, temperature=temperature, **_extra(cfg),
            )
        except IncompleteOutputException as exc:
            # finish_reason=length: Instructor bunu yeniden denemeden doğrudan fırlatır (manuel test 4, K1).
            # Akıl yürüten modellerde gizli akıl yürütme token'ları da çıktı sınırına dahildir.
            log.warning("%s: yapılandırılmış çıktı token sınırında kesildi (max_tokens=%d)", cfg.name, max_tokens)
            raise LLMError(f"{cfg.name}: cevap, çıktı token sınırına (LLM_MAX_TOKENS) sığmadan kesildi.",
                           kind="length", provider=cfg.name,
                           usage=_usage_tokens(getattr(exc, "last_completion", None))) from None
        except InstructorRetryException as exc:
            if isinstance(exc.__cause__, openai.OpenAIError):
                raise exc.__cause__ from None  # API hatası: yedek sağlayıcı mantığına bırak
            # Instructor kullanımı denemeler boyunca toplar: başarısız denemelerin token'ları da sayılır.
            u = getattr(getattr(exc, "last_completion", None), "usage", None)
            raise LLMError(f"{cfg.name}: model çıktısı {exc.n_attempts} denemede de doğrulamayı geçemedi; "
                           "cevap gösterilmiyor (uydurma atıf riskine karşı).", kind="validation",
                           provider=cfg.name,
                           usage=CallUsage(input_tokens=(u.prompt_tokens or 0) if u else 0,
                                           output_tokens=(u.completion_tokens or 0) if u else 0)) from None
        usage = completion.usage
        return parsed, LLMResult(
            content=completion.choices[0].message.content or "",
            provider=cfg.name, model=cfg.model,
            input_tokens=(usage.prompt_tokens or 0) if usage else 0,
            output_tokens=(usage.completion_tokens or 0) if usage else 0,
            latency_ms=round((time.perf_counter() - t0) * 1000),
            fallback_used=fallback_used,
        )

    def structured(self, messages: list[dict], response_model: type[T], *, context: dict,
                   max_tokens: int | None = None, temperature: float = 0.0,
                   validation_retries: int = 1) -> tuple[T, LLMResult]:
        """Şemaya uyan ve bağlamla doğrulanmış çıktı + kullanım bilgisi."""
        limit = max_tokens or self.max_tokens
        return self._measured(
            lambda: self._with_fallback(lambda cfg, fb: self._structured_call(
                cfg, messages, response_model, context, limit, temperature, validation_retries, fb)),
            lambda out: out[1], lambda out, r: (out[0], r))
