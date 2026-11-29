from __future__ import annotations

import asyncio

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


def test_core_client_retries_429_with_retry_after_cap() -> None:
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(
                429,
                headers={"Retry-After": "120"},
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
    assert delays == [3.0]
    assert currencies == [{"code": "USD", "rate_to_usd": 1}]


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
