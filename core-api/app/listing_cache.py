import asyncio
import hashlib
import json
import logging
from collections.abc import Awaitable, Callable
from decimal import Decimal
from time import monotonic

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.listing_filters import ListingFilters

CACHE_VERSION_KEY = "cache:version"
CACHE_REDIS_TIMEOUT_SECONDS = 0.3
CACHE_WARNING_INTERVAL_SECONDS = 60
CACHE_MAX_PAGE = 10
CACHE_MAX_PAGE_SIZE = 50
CACHE_MAX_ENTRY_BYTES = 256 * 1024

logger = logging.getLogger(__name__)


def _decimal_for_key(value: Decimal) -> str:
    if value.is_zero():
        return "0"

    sign, digits, exponent = value.as_tuple()
    digits_text = "".join(str(digit) for digit in digits)
    significant = digits_text.rstrip("0")
    exponent += len(digits_text) - len(significant)
    return f"{'-' if sign else ''}{significant}e{exponent}"


def listing_cache_key(filters: ListingFilters, version: int) -> str:
    values = filters.model_dump(exclude_none=True)
    normalized = {
        name: _decimal_for_key(value) if isinstance(value, Decimal) else value
        for name, value in values.items()
    }
    payload = json.dumps(
        normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return f"cache:listings:v{version}:{digest}"


class ListingPageCache:
    def __init__(
        self,
        redis: Redis,
        ttl_seconds: int,
        has_pending_invalidation: Callable[[], Awaitable[bool]],
    ) -> None:
        self._redis = redis
        self._ttl_seconds = ttl_seconds
        self._has_pending_invalidation = has_pending_invalidation
        self._next_warning_at = float("-inf")

    def _warn_about_cache_failure(
        self, exc: RedisError | ValueError | TimeoutError
    ) -> None:
        now = monotonic()
        if now >= self._next_warning_at:
            self._next_warning_at = now + CACHE_WARNING_INTERVAL_SECONDS
            logger.warning(
                "Listings cache unavailable; serving from DB: %s",
                str(exc) or type(exc).__name__,
            )

    async def get_or_load(
        self, filters: ListingFilters, load: Callable[[], Awaitable[str]]
    ) -> str:
        if filters.page > CACHE_MAX_PAGE or filters.size > CACHE_MAX_PAGE_SIZE:
            return await load()

        key = None
        cached = None

        try:
            async with asyncio.timeout(CACHE_REDIS_TIMEOUT_SECONDS):
                version = await self._redis.get(CACHE_VERSION_KEY)
                if version is None:
                    initialized = await self._redis.set(CACHE_VERSION_KEY, "0", nx=True)
                    version = (
                        "0" if initialized else await self._redis.get(CACHE_VERSION_KEY)
                    )
                if version is not None:
                    key = listing_cache_key(filters, int(version))
                    cached = await self._redis.get(key)
        except (RedisError, ValueError, TimeoutError) as exc:
            self._warn_about_cache_failure(exc)
            return await load()

        if cached is not None:
            if await self._has_pending_invalidation():
                return await load()

            try:
                async with asyncio.timeout(CACHE_REDIS_TIMEOUT_SECONDS):
                    current_version = await self._redis.get(CACHE_VERSION_KEY)
            except (RedisError, TimeoutError) as exc:
                self._warn_about_cache_failure(exc)
            else:
                if current_version == version:
                    return cached

            return await load()

        body = await load()
        if key is not None and len(body.encode("utf-8")) <= CACHE_MAX_ENTRY_BYTES:
            try:
                async with asyncio.timeout(CACHE_REDIS_TIMEOUT_SECONDS):
                    await self._redis.set(key, body, ex=self._ttl_seconds)
            except (RedisError, TimeoutError) as exc:
                self._warn_about_cache_failure(exc)
        return body
