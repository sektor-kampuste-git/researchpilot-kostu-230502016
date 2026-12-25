"""Ortam değişkenlerinden tipli yapılandırma.

Ders sözleşmesi (hocanın `.env.example` dosyası): LLM_BASE_URL, LLM_API_KEY, LLM_MODEL ve
EMBED_BASE_URL, EMBED_API_KEY, EMBED_MODEL. EMBED_* boşsa LLM_* değerleri kullanılır.
ResearchPilot ekleri: ikincil sağlayıcı (LLM_FALLBACK_*), zaman aşımı, yeniden deneme ve kaynak sınırları.

Model adları ve anahtarlar kodda sabitlenmez (SPEC KK12).
"""
from __future__ import annotations

import os
from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass, field


class ConfigError(Exception):
    """Eksik veya hatalı yapılandırma. Mesaj kullanıcıya gösterilebilir (anahtar içermez)."""


@dataclass(frozen=True)
class ProviderConfig:
    """OpenAI uyumlu bir uç nokta. `api_key` repr çıktısında görünmez."""

    name: str
    base_url: str
    model: str
    api_key: str = field(repr=False)
    # Akıl yürüten modeller için (ör. Groq gpt-oss: low/medium/high). None: parametre gönderilmez.
    reasoning_effort: str | None = None


@dataclass(frozen=True)
class Settings:
    """Uygulamanın doğrulanmış, değiştirilemez ayarları (`load_settings` üretir).

    - `fallback` None ise yedek sağlayıcı yoktur.
    - `timeout_s` ve `max_retries` sağlayıcı istemcilerine, `max_tokens` tek model cevabının çıktısına uygulanır.
    - `max_requests_per_session` yalnız üretken model isteklerini sınırlar; `max_requests_per_day` gömme istekleri ve
      yeniden denemeler dahil, bütün oturumların HTTP isteklerini sınırlar.
    """

    primary: ProviderConfig
    fallback: ProviderConfig | None
    embed: ProviderConfig
    embed_dimensions: int | None  # None: modelin varsayılan boyutu
    timeout_s: float
    max_retries: int
    max_tokens: int
    max_upload_mb: int
    max_pages: int
    max_docs: int
    max_requests_per_session: int
    max_requests_per_day: int = 300  # tüm oturumlar için ortak; 0 = kapalı


def _get(env: Mapping[str, str], key: str) -> str:
    return (env.get(key) or "").strip()


def _int(env: Mapping[str, str], key: str, default: int, minimum: int = 1) -> int:
    """Tam sayı değişkeni; boşsa `default`. Sayı değilse ya da `minimum` altındaysa değişkenin adıyla ConfigError verir."""
    raw = _get(env, key)
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(f"{key} bir tam sayı olmalı (şu an: {raw!r}).") from exc
    if value < minimum:
        raise ConfigError(f"{key} en az {minimum} olmalı (şu an: {value}).")
    return value


def _float(env: Mapping[str, str], key: str, default: float) -> float:
    """Sıfırdan büyük sayı değişkeni; boşsa `default`, geçersizse ConfigError."""
    raw = _get(env, key)
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{key} bir sayı olmalı (şu an: {raw!r}).") from exc
    if value <= 0:
        raise ConfigError(f"{key} sıfırdan büyük olmalı.")
    return value


REASONING_EFFORTS = ("low", "medium", "high")


def _effort(env: Mapping[str, str], key: str) -> str | None:
    raw = _get(env, key).lower()
    if not raw:
        return None
    if raw not in REASONING_EFFORTS:
        raise ConfigError(f"{key} şu değerlerden biri olmalı: {', '.join(REASONING_EFFORTS)} (şu an: {raw!r}).")
    return raw


def _primary(env: Mapping[str, str]) -> ProviderConfig:
    """Zorunlu birincil sağlayıcı; eksik değişkenlerin hepsi tek ConfigError mesajında listelenir."""
    missing = [k for k in ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL") if not _get(env, k)]
    if missing:
        raise ConfigError(
            "Birincil model yapılandırması eksik: " + ", ".join(missing)
            + ". Proje kökünde .env.example dosyasını .env olarak kopyalayıp doldurun."
        )
    return ProviderConfig(
        name=_get(env, "LLM_PROVIDER_NAME") or "Birincil sağlayıcı",
        base_url=_get(env, "LLM_BASE_URL"),
        api_key=_get(env, "LLM_API_KEY"),
        model=_get(env, "LLM_MODEL"),
        reasoning_effort=_effort(env, "LLM_REASONING_EFFORT"),
    )


def _fallback(env: Mapping[str, str]) -> ProviderConfig | None:
    """İsteğe bağlı ikincil sağlayıcı; üç değişken de boşsa None.

    Yarım kalmış yapılandırma sessizce yok sayılmaz, ConfigError verir: aksi halde yedekleme çalışıyor sanılırdı.
    """
    keys = ("LLM_FALLBACK_BASE_URL", "LLM_FALLBACK_API_KEY", "LLM_FALLBACK_MODEL")
    present = [k for k in keys if _get(env, k)]
    if not present:
        return None
    if len(present) != len(keys):
        missing = [k for k in keys if k not in present]
        raise ConfigError("İkincil sağlayıcı yapılandırması yarım kalmış; eksik: " + ", ".join(missing) + ".")
    return ProviderConfig(
        name=_get(env, "LLM_FALLBACK_PROVIDER_NAME") or "İkincil sağlayıcı",
        base_url=_get(env, "LLM_FALLBACK_BASE_URL"),
        api_key=_get(env, "LLM_FALLBACK_API_KEY"),
        model=_get(env, "LLM_FALLBACK_MODEL"),
        reasoning_effort=_effort(env, "LLM_FALLBACK_REASONING_EFFORT"),
    )


def _embed(env: Mapping[str, str], primary: ProviderConfig) -> ProviderConfig:
    """Gömme hizmeti. EMBED_MODEL zorunludur; ad, adres ve anahtar boşsa birincil sağlayıcınınkiler kullanılır."""
    model = _get(env, "EMBED_MODEL")
    if not model:
        raise ConfigError("EMBED_MODEL tanımlı değil (örnek: gemini-embedding-001).")
    return ProviderConfig(
        name=_get(env, "EMBED_PROVIDER_NAME") or primary.name,
        base_url=_get(env, "EMBED_BASE_URL") or primary.base_url,
        api_key=_get(env, "EMBED_API_KEY") or primary.api_key,
        model=model,
    )


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Ayarları oku. `env` verilmezse `.env` dosyası yüklenir ve `os.environ` kullanılır."""
    if env is None:
        from dotenv import find_dotenv, load_dotenv

        load_dotenv(find_dotenv(usecwd=True))
        env = os.environ
    primary = _primary(env)
    return Settings(
        primary=primary,
        fallback=_fallback(env),
        embed=_embed(env, primary),
        embed_dimensions=_int(env, "EMBED_DIMENSIONS", 0, minimum=0) or None,
        timeout_s=_float(env, "LLM_TIMEOUT_S", 60.0),
        max_retries=_int(env, "LLM_MAX_RETRIES", 2, minimum=0),
        max_tokens=_int(env, "LLM_MAX_TOKENS", 3000),
        max_upload_mb=_int(env, "MAX_UPLOAD_MB", 20),
        max_pages=_int(env, "MAX_PAGES", 60),
        max_docs=_int(env, "MAX_DOCS", 6),
        max_requests_per_session=_int(env, "MAX_REQUESTS_PER_SESSION", 40),
        max_requests_per_day=_int(env, "MAX_REQUESTS_PER_DAY", 300, minimum=0),
    )


def secrets_to_env(secrets: Mapping[str, object], environ: MutableMapping[str, str]) -> list[str]:
    """Streamlit Secrets (TOML) kök değerlerini ortam değişkenlerine aktar; aktarılan anahtarları döndür.

    - Var olan ortam değişkeni ezilmez (yerelde `.env` / sistem ortamı önceliklidir).
    - Tırnaksız sayılar (`MAX_PAGES = 60`) ve `true/false` da aktarılır; önceden yalnızca metinler
      aktarıldığı için bunlar sessizce yok sayılıp varsayılan değer kullanılıyordu.
    - İç içe TOML tabloları ve listeler ortam değişkeni değildir; atlanır.
    """
    moved = []
    for key, value in secrets.items():
        if key in environ or isinstance(value, Mapping | list | tuple):
            continue
        environ[key] = str(value).lower() if isinstance(value, bool) else str(value)
        moved.append(key)
    return moved
