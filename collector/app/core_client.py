from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import httpx

from app.rate_limit import AsyncTokenBucketRateLimiter
from app.retry import parse_retry_after

_RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})
# Ответы, для которых учитывается Retry-After (RFC 9110 §10.2.3): 429 —
# «слишком много запросов», 503 — «сервис недоступен, повторите через…».
_RETRY_AFTER_STATUS_CODES = frozenset({429, 503})


@dataclass(frozen=True)
class CoreApiError(Exception):
    """Ошибка обращения к Core API (сеть, таймаут или HTTP >= 400)."""

    status_code: int
    error_code: str
    message: str


class CoreApiClient:
    """HTTP-клиент к Core API (таймаут вызова, rate limit и ретраи, НФТ-9)."""

    def __init__(
        self,
        base_url: str,
        timeout_sec: float = 5.0,
        *,
        connect_timeout_sec: float = 3.0,
        health_timeout_sec: float = 2.0,
        rate_limit_rps: float = 10.0,
        rate_limit_burst: int = 10,
        rate_limiter: AsyncTokenBucketRateLimiter | None = None,
        max_retries: int = 2,
        retry_backoff_sec: float = 0.25,
        sleeper: Callable[[float], Awaitable[None]] | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._timeout_sec = timeout_sec
        self._connect_timeout_sec = connect_timeout_sec
        self._health_timeout_sec = health_timeout_sec
        self._max_retries = max(0, max_retries)
        self._retry_backoff_sec = max(0.0, retry_backoff_sec)
        self._sleeper = sleeper or asyncio.sleep
        self._rate_limiter = rate_limiter or AsyncTokenBucketRateLimiter(
            rate_per_sec=rate_limit_rps,
            capacity=rate_limit_burst,
        )
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            timeout=httpx.Timeout(
                timeout_sec,
                connect=min(connect_timeout_sec, timeout_sec),
            ),
            transport=transport,
            headers={"Accept": "application/json"},
        )

    @property
    def rate_limiter(self) -> AsyncTokenBucketRateLimiter:
        return self._rate_limiter

    async def aclose(self) -> None:
        await self._client.aclose()

    def _retry_delay(
        self, attempt: int, response: httpx.Response | None = None
    ) -> float | None:
        """Задержка до повтора; None — повтор невозможен: пауза из
        Retry-After дольше бюджета вызова, сокращать её нельзя (как и
        publisher не режет паузу до потолка), попытка завершается
        исходной ошибкой.
        """
        if response is not None and response.status_code in _RETRY_AFTER_STATUS_CODES:
            parsed = parse_retry_after(response.headers.get("retry-after"))
            if parsed is not None:
                return None if parsed > self._timeout_sec else parsed
        return min(self._retry_backoff_sec * (2**attempt), self._timeout_sec)

    async def _get_json_with_retries(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> Any:
        last_exc: CoreApiError | None = None

        for attempt in range(self._max_retries + 1):
            await self._rate_limiter.acquire()
            try:
                response = await self._client.get(path, params=params)
            except httpx.TimeoutException as exc:
                last_exc = CoreApiError(
                    status_code=504,
                    error_code="core_api_timeout",
                    message=(
                        "Core API не ответил вовремя. Повторите запрос чуть позже."
                    ),
                )
                if attempt < self._max_retries:
                    delay = self._retry_delay(attempt)
                    if delay > 0:
                        await self._sleeper(delay)
                    continue
                raise last_exc from exc
            except httpx.HTTPError as exc:
                last_exc = CoreApiError(
                    status_code=503,
                    error_code="core_api_unavailable",
                    message="Сервис объявлений временно недоступен.",
                )
                if attempt < self._max_retries:
                    delay = self._retry_delay(attempt)
                    if delay > 0:
                        await self._sleeper(delay)
                    continue
                raise last_exc from exc

            if response.status_code >= 400:
                error_code = f"http_{response.status_code}"
                message = "Не удалось получить данные от Core API."
                try:
                    payload = response.json()
                    if isinstance(payload, dict):
                        error_code = str(payload.get("error") or error_code)
                        message = str(
                            payload.get("message") or payload.get("detail") or message
                        )
                except ValueError:
                    pass

                err = CoreApiError(
                    status_code=response.status_code,
                    error_code=error_code,
                    message=message,
                )
                if (
                    response.status_code in _RETRYABLE_STATUS_CODES
                    and attempt < self._max_retries
                ):
                    delay = self._retry_delay(attempt, response)
                    if delay is None:
                        raise err  # Retry-After дольше бюджета вызова
                    if delay > 0:
                        await self._sleeper(delay)
                    last_exc = err
                    continue
                raise err

            try:
                return response.json()
            except ValueError as exc:
                raise CoreApiError(
                    status_code=502,
                    error_code="invalid_json",
                    message="Core API вернул некорректный ответ.",
                ) from exc

        assert last_exc is not None
        raise last_exc

    async def _get_json(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> Any:
        try:
            async with asyncio.timeout(self._timeout_sec):
                return await self._get_json_with_retries(path, params=params)
        except TimeoutError as exc:
            raise CoreApiError(
                status_code=504,
                error_code="core_api_timeout",
                message="Core API не ответил вовремя. Повторите запрос чуть позже.",
            ) from exc

    async def check_health(self) -> bool:
        """Readiness-проверка Core API.

        Использует отдельный короткий таймаут (`health_timeout_sec`) и выполняется
        вне пользовательского rate limiter и без ретраев, чтобы проба `/health/ready`
        отвечала быстро и не блокировалась трафиком каталога.
        """
        readiness_timeout = httpx.Timeout(
            self._health_timeout_sec,
            connect=min(self._health_timeout_sec, self._connect_timeout_sec),
        )
        try:
            response = await self._client.get(
                "/health/ready",
                timeout=readiness_timeout,
            )
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    async def list_listings(self, params: dict[str, Any]) -> dict[str, Any]:
        clean = {k: v for k, v in params.items() if v is not None and v != ""}
        data = await self._get_json("/api/v1/listings", params=clean)
        if not isinstance(data, dict):
            raise CoreApiError(
                502,
                "invalid_payload",
                "Неожиданный формат списка объявлений.",
            )
        return data

    async def get_listing(self, listing_id: int) -> dict[str, Any]:
        data = await self._get_json(f"/api/v1/listings/{listing_id}")
        if not isinstance(data, dict):
            raise CoreApiError(
                502,
                "invalid_payload",
                "Неожиданный формат карточки объявления.",
            )
        return data

    async def list_countries(self) -> list[dict[str, Any]]:
        data = await self._get_json("/api/v1/countries")
        return data if isinstance(data, list) else []

    async def list_cities(self, country: str | None = None) -> list[dict[str, Any]]:
        params = {"country": country} if country else None
        data = await self._get_json("/api/v1/cities", params=params)
        return data if isinstance(data, list) else []

    async def list_sources(self) -> list[dict[str, Any]]:
        data = await self._get_json("/api/v1/sources")
        return data if isinstance(data, list) else []

    async def list_currencies(self) -> list[dict[str, Any]]:
        data = await self._get_json("/api/v1/currencies")
        return data if isinstance(data, list) else []
