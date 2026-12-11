from __future__ import annotations

import hmac
from typing import Literal

from pydantic import (
    AliasChoices,
    AnyHttpUrl,
    Field,
    TypeAdapter,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

_HTTP_URL_ADAPTER = TypeAdapter(AnyHttpUrl)


class Settings(BaseSettings):
    """Конфигурация сервиса collector (ТЗ 3.6, НФТ-1, НФТ-9)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_name: str = "real-estate-pro-collector"
    app_version: str = "0.1.0"

    core_api_url: str = Field(
        default="http://core-api:8000",
        alias="CORE_API_URL",
    )
    # Mock-сервер mock-avito (contracts.md §4, compose-профиль `mock`).
    # Пустое значение — сервер не используется, сбор идёт из встроенного дампа.
    mock_source_url: str | None = Field(
        default="http://mock-avito:8002",
        alias="MOCK_SOURCE_URL",
    )
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        alias="REDIS_URL",
        repr=False,
    )

    request_timeout_sec: float = Field(
        default=5.0,
        ge=0.5,
        le=60.0,
        alias="COLLECTOR_HTTP_TIMEOUT_SEC",
    )
    connect_timeout_sec: float = Field(
        default=3.0,
        ge=0.5,
        le=30.0,
        alias="COLLECTOR_CONNECT_TIMEOUT_SEC",
    )
    health_timeout_sec: float = Field(
        default=2.0,
        ge=0.2,
        le=10.0,
        alias="COLLECTOR_HEALTH_TIMEOUT_SEC",
    )
    rate_limit_rps: float = Field(
        default=10.0,
        gt=0.0,
        le=1000.0,
        alias="COLLECTOR_RATE_LIMIT_RPS",
    )
    rate_limit_burst: int = Field(
        default=10,
        ge=1,
        le=1000,
        alias="COLLECTOR_RATE_LIMIT_BURST",
    )
    http_max_retries: int = Field(
        default=2,
        ge=0,
        le=10,
        alias="COLLECTOR_HTTP_MAX_RETRIES",
    )
    retry_backoff_sec: float = Field(
        default=0.25,
        ge=0.0,
        le=10.0,
        alias="COLLECTOR_RETRY_BACKOFF_SEC",
    )

    collect_interval_sec: int = Field(
        default=900,
        gt=0,
        le=86400,
        alias="COLLECTOR_INTERVAL_SEC",
    )

    mock_mode: bool = Field(default=True, alias="MOCK_MODE")
    mock_publish_mode: Literal["batch", "stream"] = Field(
        default="batch",
        alias="MOCK_PUBLISH_MODE",
    )
    mock_seed: int = Field(
        default=42, ge=0, alias="MOCK_SEED"
    )  # для встроенного stream-генератора
    mock_stream_min_sec: float = Field(
        default=5.0,
        ge=0.0,
        le=300.0,
        alias="MOCK_STREAM_MIN_SEC",
    )
    mock_stream_max_sec: float = Field(
        default=30.0,
        ge=0.0,
        le=600.0,
        alias="MOCK_STREAM_MAX_SEC",
    )
    # Дамп RawListing для MockAdapter (ФТ-1.8); путь относительно CWD.
    mock_dump_path: str = Field(
        default="data/mock_dump.json",
        alias="MOCK_DUMP_PATH",
    )

    # Реквизиты внешнего источника при MOCK_MODE=false (НФТ-1, ФТ-1.2); схема
    # ответа — contracts.md §4. Пустые значения значат «не заданы».
    source_api_url: str | None = Field(default=None, alias="SOURCE_API_URL")
    source_api_token: str | None = Field(
        default=None,
        alias="SOURCE_API_TOKEN",
        repr=False,
    )

    # Повторы доставки после начальной попытки (ФТ-1.6): до пяти.
    core_api_max_retries: int = Field(
        default=5,
        ge=0,
        le=10,
        alias="CORE_API_MAX_RETRIES",
    )

    admin_key: str = Field(
        default="",
        validation_alias=AliasChoices("COLLECTOR_ADMIN_KEY", "ADMIN_KEY"),
        repr=False,
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        alias="COLLECTOR_LOG_LEVEL",
    )

    @field_validator("core_api_url", "mock_source_url", "source_api_url", mode="before")
    @classmethod
    def _validate_http_url(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            # Необязательные адреса пустыми значат «не задан» (Compose передаёт
            # их пустыми строками); обязательный CORE_API_URL так не пройдёт.
            return None
        raw = value.strip() if isinstance(value, str) else value
        validated = _HTTP_URL_ADAPTER.validate_python(raw)
        if not validated.host:
            raise ValueError("URL должен содержать хост")
        return str(validated).rstrip("/")

    @field_validator("source_api_token", mode="before")
    @classmethod
    def _empty_token_is_none(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None  # SOURCE_API_TOKEN не задан
        return value

    @field_validator("mock_publish_mode", mode="before")
    @classmethod
    def _normalize_publish_mode(cls, value: object) -> str:
        return str(value).strip().lower()

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: object) -> str:
        return str(value).strip().upper()

    @field_validator("admin_key", mode="before")
    @classmethod
    def _strip_admin_key(cls, value: object) -> str:
        if value is None:
            return ""
        return str(value).strip()

    @model_validator(mode="after")
    def _validate_ranges(self) -> Settings:
        if self.mock_stream_max_sec < self.mock_stream_min_sec:
            raise ValueError("MOCK_STREAM_MAX_SEC должен быть >= MOCK_STREAM_MIN_SEC")
        if self.connect_timeout_sec > self.request_timeout_sec:
            raise ValueError(
                "COLLECTOR_CONNECT_TIMEOUT_SEC не должен превышать "
                "COLLECTOR_HTTP_TIMEOUT_SEC"
            )
        return self

    @property
    def admin_enabled(self) -> bool:
        return bool(self.admin_key)

    def verify_admin_key(self, supplied: str | None) -> bool:
        """Constant-time проверка X-Admin-Key; пустой ADMIN_KEY запрещает доступ."""
        if not self.admin_key or supplied is None:
            return False
        expected_bytes = self.admin_key.encode("utf-8", "replace")
        supplied_bytes = supplied.encode("utf-8", "replace")
        return hmac.compare_digest(supplied_bytes, expected_bytes)


settings = Settings()
