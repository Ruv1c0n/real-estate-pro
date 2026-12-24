"""Readiness-эндпоинт collector'а (НФТ-8): /health/ready — готовность
(Core API и Redis). Живость — /health и /health/live в app.ui.
Core API проверяется его собственной готовностью (CoreApiClient.check_health
— короткий таймаут, вне лимита пользовательских запросов). Вся проба
целиком ограничена COLLECTOR_HEALTH_TIMEOUT_SEC: не завершившаяся в срок
проверка считается проваленной. Справочники отражаются в ответе, но
готовность не валят: нормализация деградирует (USD-записи проходят),
а не останавливается."""

import asyncio
import logging
from collections.abc import Awaitable

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health/ready")
async def ready(request: Request) -> JSONResponse:
    settings = request.app.state.settings
    limit = settings.health_timeout_sec
    core_ok, redis_ok = await asyncio.gather(
        _within(limit, request.app.state.core_client.check_health()),
        _within(limit, _probe_redis(request.app.state.redis)),
    )
    ready_ok = core_ok is True and redis_ok is True
    return JSONResponse(
        {
            "status": "ok" if ready_ok else "degraded",
            "core_api": core_ok,  # None — проверка не завершилась в срок
            "redis": redis_ok,
            "dicts": request.app.state.dicts.snapshot is not None,
        },
        status_code=200 if ready_ok else 503,
    )


async def _within(limit: float, probe: Awaitable[bool]) -> bool | None:
    """Результат проверки или None, если она не завершилась за limit секунд."""
    try:
        return await asyncio.wait_for(probe, timeout=limit)
    except TimeoutError:
        logger.warning("Readiness-проверка не завершилась за %.1f с", limit)
        return None


async def _probe_redis(redis_client) -> bool:
    try:
        await redis_client.ping()
    except Exception:
        logger.debug("Redis readiness probe failed", exc_info=True)
        return False
    return True
