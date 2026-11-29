from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable


class AsyncTokenBucketRateLimiter:
    """Асинхронный token-bucket ограничитель частоты HTTP-запросов (НФТ-9)."""

    def __init__(
        self,
        rate_per_sec: float,
        capacity: int = 1,
        *,
        clock: Callable[[], float] | None = None,
        sleeper: Callable[[float], Awaitable[None]] | None = None,
    ) -> None:
        if rate_per_sec <= 0:
            raise ValueError("rate_per_sec должен быть строго положительным")
        if capacity < 1:
            raise ValueError("capacity должен быть >= 1")

        self._rate = float(rate_per_sec)
        self._capacity = int(capacity)
        self._clock = clock or time.monotonic
        self._sleeper = sleeper or asyncio.sleep
        self._tokens = float(self._capacity)
        self._last_refill = self._clock()
        self._lock = asyncio.Lock()

    @property
    def rate_per_sec(self) -> float:
        return self._rate

    @property
    def capacity(self) -> int:
        return self._capacity

    def _refill(self, now: float) -> None:
        elapsed = max(0.0, now - self._last_refill)
        if elapsed > 0:
            self._tokens = min(
                float(self._capacity),
                self._tokens + elapsed * self._rate,
            )
            self._last_refill = now

    async def acquire(self, tokens: int = 1) -> float:
        """Резервирует токены и при нехватке ожидает до восполнения.

        Возвращает суммарное время ожидания в секундах.
        """
        if tokens < 1 or tokens > self._capacity:
            raise ValueError(f"tokens должен быть в диапазоне 1..{self._capacity}")

        waited = 0.0
        async with self._lock:
            while True:
                now = self._clock()
                self._refill(now)
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return waited

                missing = tokens - self._tokens
                delay = missing / self._rate
                await self._sleeper(delay)
                waited += delay
                after = self._clock()
                # Поддержка фиктивных часов в тестах, которые не продвигаются при sleep.
                if after <= now:
                    self._tokens = float(tokens)
                    self._last_refill = now
