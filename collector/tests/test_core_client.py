from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest
from app.core_client import CoreApiClient, CoreApiError
from app.rate_limit import AsyncTokenBucketRateLimiter


def test_rate_limiter_enforces_burst_and_refill() -> None:
    now = 100.0
    slept: list[float] = []

    def clock() -> float:
        return now

    async def sleeper(delay: float) -> None:
        nonlocal now
        slept.append(delay)
        now += delay

    limiter = AsyncTokenBucketRateLimiter(
        rate_per_sec=2.0,
        capacity=2,
        clock=clock,
        sleeper=sleeper,
    )

    async def run() -> None:
        assert await limiter.acquire() == 0.0
        assert await limiter.acquire() == 0.0
        wait = await limiter.acquire()
        assert wait == pytest.approx(0.5)
        assert slept == [pytest.approx(0.5)]

    asyncio.run(run())


def test_rate_limiter_rejects_invalid_params() -> None:
    with pytest.raises(ValueError):
        AsyncTokenBucketRateLimiter(rate_per_sec=0.0, capacity=1)
    with pytest.raises(ValueError):
        AsyncTokenBucketRateLimiter(rate_per_sec=5.0, capacity=0)

    limiter = AsyncTokenBucketRateLimiter(rate_per_sec=5.0, capacity=2)
    with pytest.raises(ValueError):
        asyncio.run(limiter.acquire(tokens=3))


def test_core_client_retries_429_honors_retry_after() -> None:
    # Пауза в пределах бюджета вызова: ждём ровно указанное, не бэкофф.
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(
                429,
                headers={"Retry-After": "2"},
                json={"error": "rate_limited", "message": "too many requests"},
            )
        return httpx.Response(
            200,
            json=[{"code": "USD", "rate_to_usd": 1}],
        )

    async def fake_sleep(delay: float) -> None:
        delays.append(delay)

    client = CoreApiClient(
        base_url="http://core-api.test",
        timeout_sec=3.0,
        rate_limiter=AsyncTokenBucketRateLimiter(rate_per_sec=100.0, capacity=10),
        max_retries=2,
        retry_backoff_sec=0.1,
        sleeper=fake_sleep,
        transport=httpx.MockTransport(handler),
    )

    async def run() -> list[dict]:
        try:
            return await client.list_currencies()
        finally:
            await client.aclose()

    currencies = asyncio.run(run())
    assert attempts == 2
    assert delays == [2.0]
    assert currencies == [{"code": "USD", "rate_to_usd": 1}]


def test_core_client_aborts_when_retry_after_exceeds_timeout() -> None:
    # Retry-After: 120 при таймауте вызова 3 с: паузу сокращать нельзя,
    # попытка завершается исходной ошибкой (429) без повторного запроса.
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(
            429,
            headers={"Retry-After": "120"},
            json={"error": "rate_limited", "message": "too many requests"},
        )

    async def fake_sleep(delay: float) -> None:
        delays.append(delay)

    client = CoreApiClient(
        base_url="http://core-api.test",
        timeout_sec=3.0,
        rate_limiter=AsyncTokenBucketRateLimiter(rate_per_sec=100.0, capacity=10),
        max_retries=2,
        retry_backoff_sec=0.1,
        sleeper=fake_sleep,
        transport=httpx.MockTransport(handler),
    )

    async def run() -> None:
        try:
            await client.list_currencies()
        finally:
            await client.aclose()

    with pytest.raises(CoreApiError) as exc_info:
        asyncio.run(run())
    assert exc_info.value.status_code == 429
    assert attempts == 1
    assert delays == []


def test_core_client_retries_503_with_retry_after() -> None:
    # 503 тоже несёт Retry-After — раньше он учитывался только для 429.
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(
                503,
                headers={"Retry-After": "2"},
                json={"error": "unavailable", "message": "try later"},
            )
        return httpx.Response(200, json=[])

    async def fake_sleep(delay: float) -> None:
        delays.append(delay)

    client = CoreApiClient(
        base_url="http://core-api.test",
        timeout_sec=3.0,
        rate_limiter=AsyncTokenBucketRateLimiter(rate_per_sec=100.0, capacity=10),
        max_retries=2,
        retry_backoff_sec=0.1,
        sleeper=fake_sleep,
        transport=httpx.MockTransport(handler),
    )

    async def run() -> list[dict]:
        try:
            return await client.list_countries()
        finally:
            await client.aclose()

    assert asyncio.run(run()) == []
    assert attempts == 2
    assert delays == [2.0]


def test_core_client_retries_429_with_http_date_retry_after() -> None:
    # HTTP-дата разбирается тем же app.retry, что и Retry-After доставки;
    # пауза по дате в пределах бюджета вызова.
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            retry_after = format_datetime(
                datetime.now(UTC).replace(microsecond=0) + timedelta(seconds=4),
                usegmt=True,
            )
            return httpx.Response(
                429,
                headers={"Retry-After": retry_after},
                json={"error": "rate_limited", "message": "too many requests"},
            )
        return httpx.Response(200, json=[])

    async def fake_sleep(delay: float) -> None:
        delays.append(delay)

    client = CoreApiClient(
        base_url="http://core-api.test",
        timeout_sec=5.0,
        rate_limiter=AsyncTokenBucketRateLimiter(rate_per_sec=100.0, capacity=10),
        max_retries=2,
        retry_backoff_sec=0.1,
        sleeper=fake_sleep,
        transport=httpx.MockTransport(handler),
    )

    async def run() -> list[dict]:
        try:
            return await client.list_countries()
        finally:
            await client.aclose()

    assert asyncio.run(run()) == []
    assert attempts == 2
    # HTTP-дата хранит целые секунды: пауза 3–4 с, в пределах бюджета 5 с.
    assert delays == [pytest.approx(3.5, abs=0.55)]


def test_core_client_does_not_retry_422_validation_error() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(
            422,
            json={"error": "validation_error", "message": "country required"},
        )

    client = CoreApiClient(
        base_url="http://core-api.test",
        timeout_sec=2.0,
        rate_limiter=AsyncTokenBucketRateLimiter(rate_per_sec=100.0, capacity=10),
        max_retries=3,
        transport=httpx.MockTransport(handler),
    )

    async def run() -> None:
        try:
            await client.list_listings({"city": "Minsk"})
        finally:
            await client.aclose()

    with pytest.raises(CoreApiError) as exc:
        asyncio.run(run())

    assert attempts == 1
    assert exc.value.status_code == 422
    assert exc.value.error_code == "validation_error"
    assert exc.value.message == "country required"


def test_core_client_retries_timeout_and_raises_504() -> None:
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        raise httpx.ReadTimeout("timed out", request=request)

    async def fake_sleep(delay: float) -> None:
        delays.append(delay)

    client = CoreApiClient(
        base_url="http://core-api.test",
        timeout_sec=2.0,
        rate_limiter=AsyncTokenBucketRateLimiter(rate_per_sec=100.0, capacity=10),
        max_retries=2,
        retry_backoff_sec=0.1,
        sleeper=fake_sleep,
        transport=httpx.MockTransport(handler),
    )

    async def run() -> None:
        try:
            await client.list_countries()
        finally:
            await client.aclose()

    with pytest.raises(CoreApiError) as exc:
        asyncio.run(run())

    assert attempts == 3
    assert delays == [0.1, 0.2]
    assert exc.value.status_code == 504
    assert exc.value.error_code == "core_api_timeout"


def test_core_client_total_timeout_includes_rate_limiter_wait() -> None:
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json=[])

    # Лимит 0.2 req/sec (5 с на токен при исчерпанном bucket), общий таймаут 0.08 с.
    limiter = AsyncTokenBucketRateLimiter(rate_per_sec=0.2, capacity=1)
    client = CoreApiClient(
        base_url="http://core-api.test",
        timeout_sec=0.08,
        connect_timeout_sec=0.05,
        rate_limiter=limiter,
        max_retries=1,
        transport=httpx.MockTransport(handler),
    )

    async def run() -> None:
        try:
            # Первый вызов забирает единственный токен и проходит.
            await client.list_countries()
            # Второй вызов ждёт токен и падает по общему timeout_sec.
            with pytest.raises(CoreApiError) as exc:
                await client.list_countries()
            assert exc.value.status_code == 504
            assert exc.value.error_code == "core_api_timeout"
        finally:
            await client.aclose()

    asyncio.run(run())
    assert calls == 1


def test_core_client_check_health_bypasses_rate_limiter_and_uses_short_timeout() -> (
    None
):
    seen_timeouts: list[httpx.Timeout] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/health/ready"
        seen_timeouts.append(request.extensions["timeout"])
        return httpx.Response(200, json={"status": "ready"})

    # Исчерпываем пользовательский bucket полностью.
    limiter = AsyncTokenBucketRateLimiter(rate_per_sec=0.1, capacity=1)
    asyncio.run(limiter.acquire())

    client = CoreApiClient(
        base_url="http://core-api.test",
        timeout_sec=10.0,
        connect_timeout_sec=3.0,
        health_timeout_sec=1.5,
        rate_limiter=limiter,
        transport=httpx.MockTransport(handler),
    )

    async def run() -> None:
        try:
            results = await asyncio.gather(
                client.check_health(),
                client.check_health(),
                client.check_health(),
            )
            assert results == [True, True, True]
        finally:
            await client.aclose()

    asyncio.run(run())
    assert len(seen_timeouts) == 3
    assert all(t["read"] == 1.5 and t["connect"] == 1.5 for t in seen_timeouts)
