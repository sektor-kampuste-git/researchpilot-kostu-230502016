"""Sağlayıcıdan bağımsız LLM istemcisi (OpenAI uyumlu uç noktalar).

- Tüm model çağrıları buradan geçer; testlerde `client_factory` ile taklit edilir.
- `openai` SDK'nın yerleşik yeniden denemesi (429, 5xx, zaman aşımı) `max_retries` ile kullanılır.
- Geçici hatalarda (kota, zaman aşımı, bağlantı, 5xx) ikincil sağlayıcıya geçilir.
- Yapılandırma hatalarında (yanlış anahtar, model yok) geçiş yapılmaz; kullanıcıya düzeltmesi söylenir.
- Hata mesajları Türkçedir; anahtar ve teknik iz içermez (SPEC KK14).
"""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import openai

from researchpilot.config import ProviderConfig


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

    def chat(self, messages: list[dict], *, max_tokens: int | None = None, temperature: float = 0.0) -> LLMResult:
        limit = max_tokens or self.max_tokens
        try:
            return self._call(self.primary, messages, limit, temperature, fallback_used=False)
        except _TRANSIENT as exc:
            if self.fallback is None:
                raise _to_llm_error(exc, self.primary) from None
            primary_error = _to_llm_error(exc, self.primary)
        except openai.OpenAIError as exc:
            raise _to_llm_error(exc, self.primary) from None

        try:
            return self._call(self.fallback, messages, limit, temperature, fallback_used=True)
        except openai.OpenAIError as exc:
            second = _to_llm_error(exc, self.fallback)
            raise LLMError(f"{primary_error} Yedek sağlayıcı da başarısız oldu: {second}",
                           kind=second.kind, provider=self.fallback.name) from None
