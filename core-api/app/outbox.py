import asyncio
import logging
from collections.abc import Awaitable, Callable
from contextlib import suppress
from dataclasses import dataclass
from functools import partial
from time import monotonic
from typing import Protocol

import simplejson
from redis.asyncio import Redis
from redis.exceptions import RedisError
from redis.exceptions import TimeoutError as RedisTimeoutError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from app.listing_cache import CACHE_REDIS_TIMEOUT_SECONDS, CACHE_VERSION_KEY

OUTBOX_REDIS_MAX_BACKOFF_SECONDS = 30.0
OUTBOX_REDIS_WARNING_INTERVAL_SECONDS = 60.0
OUTBOX_CACHE_INVALIDATION_INTERVAL_SECONDS = 1.0

logger = logging.getLogger(__name__)


@dataclass
class _OutboxOperation:
    name: str
    process_next: Callable[[], Awaitable[bool]]
    next_attempt_at: float = float("-inf")
    next_warning_at: float = float("-inf")
    redis_retry_delay: float = 0.0


class OutboxStore(Protocol):
    async def publish_next(
        self,
        publish: Callable[[dict[str, object]], Awaitable[None]],
    ) -> bool: ...

    async def invalidate_next(
        self, invalidate: Callable[[], Awaitable[None]]
    ) -> bool: ...


async def publish_listing_event(redis: Redis, payload: dict[str, object]) -> None:
    data = simplejson.dumps(payload, use_decimal=True, ensure_ascii=False)
    await redis.xadd("listings.new", {"data": data})


async def invalidate_listings_cache(redis: Redis) -> None:
    try:
        async with asyncio.timeout(CACHE_REDIS_TIMEOUT_SECONDS):
            await redis.incr(CACHE_VERSION_KEY)
    except TimeoutError as exc:
        raise RedisTimeoutError(f"INCR {CACHE_VERSION_KEY} timed out") from exc


async def run_outbox_worker(
    store: OutboxStore,
    redis: Redis,
    stop: asyncio.Event,
    *,
    poll_interval: float = 1.0,
    invalidate_next: Callable[[Callable[[], Awaitable[None]]], Awaitable[bool]]
    | None = None,
) -> None:
    publish = partial(publish_listing_event, redis)
    operations = [_OutboxOperation("publish", partial(store.publish_next, publish))]

    if invalidate_next is not None:
        invalidate = partial(invalidate_listings_cache, redis)
        operations.append(
            _OutboxOperation("cache_invalidate", partial(invalidate_next, invalidate))
        )

    while not stop.is_set():
        for operation in operations:
            if monotonic() < operation.next_attempt_at:
                continue

            try:
                processed = await operation.process_next()
            except RedisError as exc:
                delay = (
                    operation.redis_retry_delay * 2
                    if operation.redis_retry_delay
                    else poll_interval
                )
                operation.redis_retry_delay = min(
                    delay, OUTBOX_REDIS_MAX_BACKOFF_SECONDS
                )
                now = monotonic()
                operation.next_attempt_at = now + operation.redis_retry_delay
                if now >= operation.next_warning_at:
                    operation.next_warning_at = (
                        now + OUTBOX_REDIS_WARNING_INTERVAL_SECONDS
                    )
                    logger.warning("Outbox %s failed: %s", operation.name, exc)
            except (OSError, PoolTimeoutError) as exc:
                operation.next_attempt_at = monotonic() + poll_interval
                logger.warning(
                    "Outbox %s database connection unavailable: %s", operation.name, exc
                )
            except Exception:
                operation.next_attempt_at = monotonic() + poll_interval
                logger.exception("Outbox %s failed; will retry", operation.name)
            else:
                operation.redis_retry_delay = 0.0
                delay = 0.0
                if not processed:
                    delay = poll_interval
                elif operation.name == "cache_invalidate":
                    delay = OUTBOX_CACHE_INVALIDATION_INTERVAL_SECONDS
                operation.next_attempt_at = monotonic() + delay

        delay = min(operation.next_attempt_at for operation in operations) - monotonic()
        if delay > 0:
            with suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=delay)
