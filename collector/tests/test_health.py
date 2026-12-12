"""Health-эндпоинты (НФТ-8): живость и готовность с деградацией."""

import asyncio
import time

import httpx
import pytest
from conftest import FakeRedis

READY_TIMEOUT = "0.2"  # минимум COLLECTOR_HEALTH_TIMEOUT_SEC — для проверок лимита


def ready_ok(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/health/ready":
        return httpx.Response(200, json={"status": "ready"})
    return httpx.Response(404, json={"error": "not_found", "message": "нет"})


async def hang() -> None:
    await asyncio.Event().wait()  # зависание: ни ответа, ни отказа


@pytest.mark.anyio
async def test_live(wired_app, make_settings):
    client = wired_app(make_settings(), lambda r: httpx.Response(200, json={}))
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json()["service"] == "collector"
    assert response.json()["status"] == "ok"


@pytest.mark.anyio
async def test_ready_ok_dicts_degraded(wired_app, make_settings):
    client = wired_app(make_settings(), ready_ok)
    response = await client.get("/health/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["core_api"] is True
    assert body["redis"] is True
    # Справочники Core API недоступны (404), но готовность не валят —
    # нормализация деградирует (USD-only), а не останавливается.
    assert body["dicts"] is False


@pytest.mark.anyio
async def test_ready_core_api_probe_is_its_readiness_under_health_timeout(
    wired_app, make_settings
):
    seen: list[tuple[str, httpx.Timeout]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.path, request.extensions["timeout"]))
        return ready_ok(request)

    client = wired_app(make_settings(COLLECTOR_HEALTH_TIMEOUT_SEC="0.7"), handler)
    await client.get("/health/ready")

    # Готовность Core API — его /health/ready через CoreApiClient.check_health
    # с таймаутом из настройки, а не с зашитым в пробу.
    assert [path for path, _timeout in seen] == ["/health/ready"]
    assert seen[0][1]["read"] == 0.7 and seen[0][1]["connect"] == 0.7


@pytest.mark.anyio
async def test_ready_degraded_on_core_outage(wired_app, make_settings):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    client = wired_app(make_settings(), handler)
    response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["core_api"] is False


@pytest.mark.anyio
async def test_ready_degraded_on_redis_down(wired_app, make_settings):
    client = wired_app(make_settings(), ready_ok, FakeRedis(fail=True))
    response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["redis"] is False


@pytest.mark.anyio
@pytest.mark.parametrize("hung", ["core", "redis"])
async def test_ready_returns_503_when_probe_exceeds_limit(
    wired_app, make_settings, hung
):
    async def handler(request: httpx.Request) -> httpx.Response:
        if hung == "core" and request.url.path == "/health/ready":
            await hang()
        return ready_ok(request)

    class HungRedis(FakeRedis):
        async def ping(self) -> bool:
            if hung == "redis":
                await hang()
            return await super().ping()

    settings = make_settings(COLLECTOR_HEALTH_TIMEOUT_SEC=READY_TIMEOUT)
    client = wired_app(settings, handler, HungRedis())
    started = time.monotonic()
    response = await client.get("/health/ready")

    # Вся проба ограничена лимитом, Redis — не исключением.
    assert time.monotonic() - started < 2
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    # Не завершившаяся в срок проверка — null, вторая успела.
    assert body["core_api"] is (None if hung == "core" else True)
    assert body["redis"] is (None if hung == "redis" else True)
