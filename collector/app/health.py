"""Readiness-эндпоинт collector'а (НФТ-8): /health/ready — готовность
(Core API и Redis). Живость — /health и /health/live в app.ui.
Справочники отражаются в ответе, но готовность не валят: нормализация
деградирует (USD-записи проходят), а не останавливается."""

import logging

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])

_PROBE_TIMEOUT_SECONDS = 2.0


@router.get("/health/ready")
async def ready(request: Request) -> JSONResponse:
    settings = request.app.state.settings
    core_ok = await _probe(request.app.state.http, f"{settings.core_api_url}/health")
    redis_ok = await _probe_redis(request.app.state.redis)
    dicts_ok = request.app.state.dicts.snapshot is not None
    ready_ok = core_ok and redis_ok
    return JSONResponse(
        {
            "status": "ok" if ready_ok else "degraded",
            "core_api": core_ok,
            "redis": redis_ok,
            "dicts": dicts_ok,
        },
        status_code=200 if ready_ok else 503,
    )


async def _probe(client: httpx.AsyncClient, url: str) -> bool:
    """200 у /health Core API — он жив вместе со своими зависимостями."""
    try:
        response = await client.get(url, timeout=_PROBE_TIMEOUT_SECONDS)
    except httpx.HTTPError:
        return False
    return response.status_code == 200


async def _probe_redis(redis_client) -> bool:
    try:
        await redis_client.ping()
    except Exception:
        logger.debug("Redis readiness probe failed", exc_info=True)
        return False
    return True
