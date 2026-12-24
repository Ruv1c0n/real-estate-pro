from __future__ import annotations

import pytest
from app.config import Settings
from pydantic import ValidationError


def test_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in (
        "CORE_API_URL",
        "MOCK_SOURCE_URL",
        "REDIS_URL",
        "COLLECTOR_HTTP_TIMEOUT_SEC",
        "COLLECTOR_CONNECT_TIMEOUT_SEC",
        "COLLECTOR_HEALTH_TIMEOUT_SEC",
        "COLLECTOR_RATE_LIMIT_RPS",
        "COLLECTOR_RATE_LIMIT_BURST",
        "COLLECTOR_HTTP_MAX_RETRIES",
        "COLLECTOR_RETRY_BACKOFF_SEC",
        "COLLECTOR_INTERVAL_SEC",
        "MOCK_MODE",
        "MOCK_PUBLISH_MODE",
        "MOCK_SEED",
        "MOCK_STREAM_MIN_SEC",
        "MOCK_STREAM_MAX_SEC",
        "COLLECTOR_ADMIN_KEY",
        "ADMIN_KEY",
        "COLLECTOR_LOG_LEVEL",
        "SOURCE_API_URL",
        "SOURCE_API_TOKEN",
        "MOCK_DUMP_PATH",
        "CORE_API_MAX_RETRIES",
    ):
        monkeypatch.delenv(var, raising=False)

    cfg = Settings(_env_file=None)
    assert cfg.core_api_url == "http://core-api:8000"
    assert cfg.mock_source_url == "http://mock-avito:8002"
    assert cfg.mock_mode is True
    assert cfg.mock_publish_mode == "batch"
    assert cfg.mock_seed == 42
    assert cfg.collect_interval_sec == 900
    assert cfg.request_timeout_sec == 5.0
    assert cfg.connect_timeout_sec == 3.0
    assert cfg.health_timeout_sec == 2.0
    assert cfg.rate_limit_rps == 10.0
    assert cfg.rate_limit_burst == 10
    assert cfg.http_max_retries == 2
    assert cfg.retry_backoff_sec == 0.25
    assert cfg.admin_enabled is False
    assert cfg.log_level == "INFO"
    assert cfg.mock_dump_path == "data/mock_dump.json"
    assert cfg.source_api_url is None
    assert cfg.source_api_token is None
    assert cfg.core_api_max_retries == 5


def test_settings_env_overrides_and_normalization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MOCK_MODE", "false")
    monkeypatch.setenv("MOCK_PUBLISH_MODE", " STREAM ")
    monkeypatch.setenv("COLLECTOR_INTERVAL_SEC", "120")
    monkeypatch.setenv("COLLECTOR_HTTP_TIMEOUT_SEC", "8.0")
    monkeypatch.setenv("COLLECTOR_CONNECT_TIMEOUT_SEC", "2.5")
    monkeypatch.setenv("COLLECTOR_RATE_LIMIT_RPS", "4.5")
    monkeypatch.setenv("COLLECTOR_RATE_LIMIT_BURST", "3")
    monkeypatch.setenv("COLLECTOR_HTTP_MAX_RETRIES", "4")
    monkeypatch.setenv("CORE_API_MAX_RETRIES", "2")
    monkeypatch.setenv("SOURCE_API_URL", "http://mock-avito:8002/")
    monkeypatch.setenv("SOURCE_API_TOKEN", "source-token")
    monkeypatch.setenv("COLLECTOR_LOG_LEVEL", "warning")
    monkeypatch.setenv("ADMIN_KEY", "secret-token")

    cfg = Settings(_env_file=None)
    assert cfg.mock_mode is False
    assert cfg.mock_publish_mode == "stream"
    assert cfg.collect_interval_sec == 120
    assert cfg.request_timeout_sec == 8.0
    assert cfg.connect_timeout_sec == 2.5
    assert cfg.rate_limit_rps == 4.5
    assert cfg.rate_limit_burst == 3
    assert cfg.http_max_retries == 4
    assert cfg.core_api_max_retries == 2
    assert cfg.source_api_url == "http://mock-avito:8002"
    assert cfg.source_api_token == "source-token"
    assert cfg.log_level == "WARNING"
    assert cfg.admin_enabled is True
    assert cfg.verify_admin_key("secret-token") is True
    assert cfg.verify_admin_key("wrong") is False
    assert cfg.verify_admin_key("клùm") is False
    assert cfg.verify_admin_key(None) is False


def test_collector_admin_key_overrides_shared_admin_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ADMIN_KEY", "shared-key")
    monkeypatch.setenv("COLLECTOR_ADMIN_KEY", "collector-only")
    cfg = Settings(_env_file=None)
    assert cfg.verify_admin_key("collector-only") is True
    assert cfg.verify_admin_key("shared-key") is False


def test_settings_fail_fast_on_invalid_values(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bad_cases = [
        ("MOCK_PUBLISH_MODE", "realtime"),
        ("COLLECTOR_INTERVAL_SEC", "0"),
        ("COLLECTOR_RATE_LIMIT_RPS", "-1"),
        ("COLLECTOR_RATE_LIMIT_BURST", "0"),
        ("COLLECTOR_HTTP_TIMEOUT_SEC", "0.1"),
        ("COLLECTOR_HEALTH_TIMEOUT_SEC", "0.1"),
        ("CORE_API_URL", "ftp://core-api:8000"),
        ("CORE_API_URL", "https://"),
        ("CORE_API_URL", "http://"),
        ("MOCK_SOURCE_URL", "https://"),
        ("MOCK_SOURCE_URL", "avito:8002"),
        ("SOURCE_API_URL", "ftp://avito.example"),
        ("SOURCE_API_URL", "http://"),
        ("MOCK_STREAM_MIN_SEC", "40"),
    ]
    for env_key, env_val in bad_cases:
        monkeypatch.setenv(env_key, env_val)
        with pytest.raises(ValidationError):
            Settings(_env_file=None)
        monkeypatch.delenv(env_key, raising=False)


def test_empty_optional_source_settings_mean_not_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Compose передаёт незаданные реквизиты пустыми строками — сервис обязан
    # стартовать и работать на встроенном mock, а не упасть с ValidationError.
    for key in ("SOURCE_API_URL", "SOURCE_API_TOKEN", "MOCK_SOURCE_URL"):
        monkeypatch.setenv(key, "")

    cfg = Settings(_env_file=None)

    assert cfg.source_api_url is None
    assert cfg.source_api_token is None
    assert cfg.mock_source_url is None  # mock-сервер не задан — только встроенный дамп


def test_empty_core_api_url_fails_fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORE_API_URL", "")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_hide_secrets_from_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    secret = "super-secret-admin-key-value"
    redis_secret = "redis://:redis-password@redis:6379/0"
    monkeypatch.setenv("ADMIN_KEY", secret)
    monkeypatch.setenv("REDIS_URL", redis_secret)

    cfg = Settings(_env_file=None)
    rendered = repr(cfg)
    assert secret not in rendered
    assert "redis-password" not in rendered
