"""Sağlayıcıdan bağımsız LLM istemcisi (OpenAI uyumlu uç noktalar).

- Tüm model çağrıları buradan geçer; testlerde `client_factory` ile taklit edilir.
- `openai` SDK'nın yerleşik yeniden denemesi (429, 5xx, zaman aşımı) `max_retries` ile kullanılır.
- Geçici hatalarda (kota, zaman aşımı, bağlantı, 5xx) ikincil sağlayıcıya geçilir.
- Yapılandırma hatalarında (yanlış anahtar, model yok) geçiş yapılmaz; kullanıcıya düzeltmesi söylenir.
- Hata mesajları Türkçedir; anahtar ve teknik iz içermez (SPEC KK14).
- `structured()`: Instructor (Mode.JSON) ile Pydantic şemasına uyan çıktı. Doğrulama hatası modele
  geri verilip `validation_retries` kez yeniden denenir; yine geçmezse `LLMError(kind="validation")`.
  Instructor API hatalarını kendi istisnasına sarar; asıl neden açılıp yedek sağlayıcı mantığı korunur.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeVar

import instructor
import openai
from instructor.core.exceptions import InstructorRetryException
from pydantic import BaseModel

from researchpilot.config import ProviderConfig

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Kullanıcıya gösterilebilir model hatası."""

    def __init__(self, message: str, *, kind: str, provider: str | None = None):
        super().__init__(message)
        self.kind = kind
        self.provider = provider


@dataclass(frozen=True)
class LLMResult:
    content: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    fallback_used: bool


# Geçici hatalar: ikincil sağlayıcıyı denemeye değer.
_TRANSIENT = (openai.RateLimitError, openai.APITimeoutError, openai.APIConnectionError, openai.InternalServerError)


def _error_code(exc: openai.APIStatusError) -> tuple[str | None, str]:
    """Sağlayıcı hata gövdesinden kod ve ayrıntı (kullanıcıya gösterilmez; yalnızca sınıflandırma için)."""
    body = exc.body if isinstance(exc.body, dict) else {}
    err = body.get("error", body) if isinstance(body.get("error", body), dict) else {}
    return err.get("code"), str(err.get("failed_generation") or err.get("message") or "")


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
                 client_factory: Callable[..., Any] = openai.OpenAI):
        self.primary = primary
        self.fallback = fallback
        self.max_tokens = max_tokens
        self._clients = {
            id(cfg): client_factory(base_url=cfg.base_url, api_key=cfg.api_key,
                                    timeout=timeout_s, max_retries=max_retries)
            for cfg in (primary, fallback) if cfg is not None
        }
        self._structured: dict[int, Any] = {}  # Instructor sarmalayıcıları; ilk structured() çağrısında kurulur

    def _call(self, cfg: ProviderConfig, messages: list[dict], max_tokens: int, temperature: float,
              fallback_used: bool) -> LLMResult:
        t0 = time.perf_counter()
        response = self._clients[id(cfg)].chat.completions.create(
            model=cfg.model, messages=messages, max_tokens=max_tokens, temperature=temperature,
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
        return self._with_fallback(lambda cfg, fb: self._call(cfg, messages, limit, temperature, fallback_used=fb))

    def _structured_call(self, cfg: ProviderConfig, messages: list[dict], response_model: type[T], context: dict,
                         max_tokens: int, temperature: float, validation_retries: int,
                         fallback_used: bool) -> tuple[T, LLMResult]:
        if id(cfg) not in self._structured:
            self._structured[id(cfg)] = instructor.from_openai(self._clients[id(cfg)], mode=instructor.Mode.JSON)
        t0 = time.perf_counter()
        try:
            parsed, completion = self._structured[id(cfg)].chat.completions.create_with_completion(
                model=cfg.model, messages=messages, response_model=response_model, context=context,
                max_retries=validation_retries, max_tokens=max_tokens, temperature=temperature,
            )
        except InstructorRetryException as exc:
            if isinstance(exc.__cause__, openai.OpenAIError):
                raise exc.__cause__ from None  # API hatası: yedek sağlayıcı mantığına bırak
            raise LLMError(f"{cfg.name}: model çıktısı {exc.n_attempts} denemede de doğrulamayı geçemedi; "
                           "cevap gösterilmiyor (uydurma atıf riskine karşı).", kind="validation",
                           provider=cfg.name) from None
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
        return self._with_fallback(lambda cfg, fb: self._structured_call(
            cfg, messages, response_model, context, limit, temperature, validation_retries + 1, fb))
