import asyncio
import json
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from app.outbox import publish_listing_event, run_outbox_worker
from asyncpg.exceptions import UndefinedTableError
from redis.exceptions import ConnectionError as RedisConnectionError
from sqlalchemy.exc import ProgrammingError


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def payload():
    return {
        "event_id": "550e8400-e29b-41d4-a716-446655440000",
        "id": 123,
        "source": "mock",
        "deal_type": "rent",
        "country": "BY",
        "city": "Minsk",
        "rooms": 1,
        "price": Decimal("9007199254740991.25"),
        "currency": "USD",
        "price_usd": 9007199254740991,
        "address": "ул. Примерная, 1",
        "url": "https://example.com/listing/123",
        "created_at": "2026-11-19T10:00:00Z",
    }


@pytest.mark.anyio
async def test_publish_listing_event_sends_payload_to_stream(payload):
    redis = AsyncMock()

    await publish_listing_event(redis, payload)

    redis.xadd.assert_awaited_once()
    stream, fields = redis.xadd.await_args.args
    assert stream == "listings.new"
    assert set(fields) == {"data"}
    assert isinstance(fields["data"], str)
    assert json.loads(fields["data"], parse_float=Decimal) == payload


@pytest.mark.anyio
async def test_publish_listing_event_propagates_error_and_allows_retry(payload):
    redis = AsyncMock()
    redis.xadd.side_effect = [RedisConnectionError("Redis недоступен"), "1-0"]

    with pytest.raises(RedisConnectionError):
        await publish_listing_event(redis, payload)

    await publish_listing_event(redis, payload)

    first, retry = redis.xadd.await_args_list
    assert retry == first
    stream, fields = first.args
    assert stream == "listings.new"
    assert json.loads(fields["data"])["event_id"] == payload["event_id"]


@pytest.mark.anyio
async def test_worker_backs_off_failed_redis_operations_independently(
    payload, caplog, monkeypatch
):
    stop = asyncio.Event()
    store = AsyncMock()
    redis = AsyncMock()
    now = 0.0
    published_at = []
    invalidation_attempts = []

    async def advance_time(waiting, *, timeout):
        nonlocal now
        waiting.close()
        now += timeout
        if now >= 130:
            stop.set()
        raise TimeoutError

    monkeypatch.setattr("app.outbox.monotonic", lambda: now, raising=False)
    monkeypatch.setattr(
        "app.outbox.asyncio",
        SimpleNamespace(wait_for=advance_time, timeout=asyncio.timeout),
    )

    redis.xadd.side_effect = [RedisConnectionError("stream unavailable"), "1-0"]
    redis.incr.side_effect = [RedisConnectionError("cache unavailable")] * 7 + [
        1,
        RedisConnectionError("cache unavailable again"),
    ]

    async def publish_next(publish):
        if now == 0 or (now >= 2 and not published_at):
            await publish(payload)
            published_at.append(now)
            return True
        return False

    async def invalidate_next(invalidate):
        invalidation_attempts.append(now)
        if len(invalidation_attempts) == 10:
            stop.set()
            return False
        await invalidate()
        return True

    store.publish_next.side_effect = publish_next

    await run_outbox_worker(store, redis, stop, invalidate_next=invalidate_next)

    assert published_at == [2]
    assert invalidation_attempts == [0, 1, 3, 7, 15, 31, 61, 91, 92, 93]
    assert [r.getMessage() for r in caplog.records if r.name == "app.outbox"] == [
        "Outbox publish failed: stream unavailable",
        "Outbox cache_invalidate failed: cache unavailable",
        "Outbox cache_invalidate failed: cache unavailable",
    ]


@pytest.mark.anyio
async def test_worker_retries_after_database_connection_refused():
    stop = asyncio.Event()
    store = AsyncMock()
    redis = AsyncMock()

    async def publish_next(publish):
        if store.publish_next.await_count == 1:
            raise ConnectionRefusedError("PostgreSQL временно недоступен")
        stop.set()
        return False

    store.publish_next.side_effect = publish_next

    await asyncio.wait_for(
        run_outbox_worker(store, redis, stop, poll_interval=0.01),
        timeout=2,
    )

    assert store.publish_next.await_count == 2
    redis.xadd.assert_not_awaited()


@pytest.mark.anyio
async def test_worker_retries_after_missing_outbox_table(caplog):
    stop = asyncio.Event()
    store = AsyncMock()
    redis = AsyncMock()
    missing_table = ProgrammingError(
        "SELECT id FROM core.outbox_events",
        {},
        UndefinedTableError('relation "core.outbox_events" does not exist'),
    )

    async def publish_next(publish):
        if store.publish_next.await_count == 1:
            raise missing_table
        stop.set()
        return False

    store.publish_next.side_effect = publish_next

    await asyncio.wait_for(
        run_outbox_worker(store, redis, stop, poll_interval=0.01),
        timeout=2,
    )

    assert store.publish_next.await_count == 2
    assert any(
        record.exc_info and record.exc_info[1] is missing_table
        for record in caplog.records
    )
    redis.xadd.assert_not_awaited()


@pytest.mark.anyio
async def test_worker_coalesces_cache_invalidations_without_delaying_publish(
    monkeypatch,
):
    stop = asyncio.Event()
    store = AsyncMock()
    redis = AsyncMock()
    current_time = 0.0
    invalidated_at = []

    monkeypatch.setattr("app.outbox.monotonic", lambda: current_time)

    async def publish_next(_publish):
        nonlocal current_time
        current_time += 0.25
        if current_time >= 2.5:
            stop.set()
        return True

    async def invalidate_next(invalidate):
        await invalidate()
        invalidated_at.append(current_time)
        return True

    store.publish_next.side_effect = publish_next

    await run_outbox_worker(
        store,
        redis,
        stop,
        poll_interval=0.25,
        invalidate_next=invalidate_next,
    )

    assert store.publish_next.await_count == 10
    assert invalidated_at == [0.25, 1.25, 2.25]
    assert redis.incr.await_count == 3


@pytest.mark.anyio
async def test_worker_invalidates_cache_between_listing_publications():
    stop = asyncio.Event()
    store = AsyncMock()
    redis = AsyncMock()
    pending_listings = [{"listing_id": 101}, {"listing_id": 102}]
    pending_invalidation = True

    async def publish_next(publish):
        if not pending_listings:
            return False

        await publish(pending_listings.pop(0))
        if not pending_listings and not pending_invalidation:
            stop.set()
        return True

    async def invalidate_next(invalidate):
        nonlocal pending_invalidation

        if not pending_invalidation:
            return False

        await invalidate()
        pending_invalidation = False
        if not pending_listings:
            stop.set()
        return True

    store.publish_next.side_effect = publish_next

    async with asyncio.timeout(2):
        await run_outbox_worker(
            store,
            redis,
            stop,
            poll_interval=0.01,
            invalidate_next=invalidate_next,
        )

    assert [call[0] for call in redis.mock_calls] == ["xadd", "incr", "xadd"]
