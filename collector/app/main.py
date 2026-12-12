"""Точка входа Collector: сборка приложения, фоновые циклы (расписание
или stream-режим), health, админ-эндпоинты и UI.

Два HTTP-клиента: CoreApiClient (app.core_client, с rate limiter и
ретраями НФТ-9) — для чтения UI и readiness-пробы Core API; отдельный
httpx.AsyncClient — для конвейера сбора (справочники, доставка
publisher'а, опрос источника).
Фоновые задачи переживают разовые сбои (НФТ-8), повторы доставки — в
app.publisher.
"""

import asyncio
import logging
import random
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import redis.asyncio as redis
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.adapters.mock import MockAdapter
from app.admin import router as admin_router
from app.config import settings
from app.core_client import CoreApiClient
from app.dedup import RedisDedup
from app.dicts import DictsService
from app.error_handlers import register_error_handlers
from app.health import router as health_router
from app.logging_setup import setup_logging
from app.publisher import CoreApiPublisher
from app.rate_limit import AsyncTokenBucketRateLimiter
from app.runner import CollectRunner
from app.ui import router as ui_router

logger = logging.getLogger(__name__)


def wire_state(
    application: FastAPI,
    config,
    http: httpx.AsyncClient,
    redis_client,
    core_client: CoreApiClient,
) -> None:
    """Создаёт общие компоненты конвейера на app.state. Вынесено отдельно,
    чтобы тесты могли подставить fake-клиенты перед сборкой runner."""
    dicts = DictsService(http, config.core_api_url)
    application.state.settings = config
    application.state.http = http
    application.state.redis = redis_client
    application.state.core_client = core_client
    application.state.dicts = dicts
    application.state.runner = CollectRunner(
        config,
        http,
        dicts,
        RedisDedup(redis_client),
        CoreApiPublisher(http, config.core_api_url, config.core_api_max_retries),
        MockAdapter(
            config.mock_dump_path,
            rng=random.Random(config.mock_seed),  # seed встроенного stream-генератора
        ),
        # Ограничение частоты запросов к источнику (ТЗ 1.4, 4.5).
        rate_limiter=AsyncTokenBucketRateLimiter(
            rate_per_sec=config.rate_limit_rps, capacity=config.rate_limit_burst
        ),
    )


def _start_background(
    runner: CollectRunner, config, stop: asyncio.Event
) -> asyncio.Task:
    if config.mock_publish_mode == "stream":
        # ФТ-1.8: планировщик пакетного сбора отключён; ручной импорт набора
        # через POST /collect/run остаётся доступным.
        return asyncio.create_task(runner.stream_loop(stop))
    return asyncio.create_task(runner.schedule_loop(stop))


@asynccontextmanager
async def run_app(
    application: FastAPI,
    config,
    http: httpx.AsyncClient,
    redis_client,
    core_client: CoreApiClient,
) -> AsyncIterator[None]:
    """Работа приложения на готовых клиентах: сборка конвейера, прогрев
    справочников, фоновая задача (расписание или stream) и остановка."""
    wire_state(application, config, http, redis_client, core_client)
    # Прогрев справочников; недоступность — не фатальна.
    await application.state.dicts.refresh()
    stop = asyncio.Event()
    task = _start_background(application.state.runner, config, stop)
    logger.info("Collector запущен")
    try:
        yield
    finally:
        stop.set()
        # Фоновая задача и активный цикл — под общим лимитом: зависшая
        # stream-итерация не мешает сервису остановиться (НФТ-9).
        await application.state.runner.shutdown(background=task)
        logger.info("Collector остановлен")


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    setup_logging(settings.log_level)
    if not settings.admin_key:
        logger.warning(
            "ADMIN_KEY пуст — служебные маршруты закрыты (fail-closed, НФТ-1/НФТ-3)"
        )
    if settings.mock_mode:
        logger.info(
            "MOCK_MODE=true — источник mock: mock-сервер %s, без него встроенный дамп",
            settings.mock_source_url or "не задан",
        )
    else:
        logger.info(
            "MOCK_MODE=false — внешний источник %s, без него mock",
            settings.source_api_url or "не задан",
        )

    client = CoreApiClient(
        base_url=settings.core_api_url,
        timeout_sec=settings.request_timeout_sec,
        connect_timeout_sec=settings.connect_timeout_sec,
        health_timeout_sec=settings.health_timeout_sec,
        rate_limit_rps=settings.rate_limit_rps,
        rate_limit_burst=settings.rate_limit_burst,
        max_retries=settings.http_max_retries,
        retry_backoff_sec=settings.retry_backoff_sec,
    )
    pipeline_timeout = httpx.Timeout(
        settings.request_timeout_sec, connect=settings.connect_timeout_sec
    )
    async with httpx.AsyncClient(timeout=pipeline_timeout) as http:
        redis_client = redis.from_url(settings.redis_url)
        try:
            async with run_app(application, settings, http, redis_client, client):
                yield
        finally:
            await redis_client.aclose()
            await client.aclose()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)
register_error_handlers(app)
app.include_router(health_router)
app.include_router(admin_router)
app.include_router(ui_router)
app.mount(
    "/static",
    StaticFiles(directory=str(Path(__file__).resolve().parent / "static")),
    name="static",
)
