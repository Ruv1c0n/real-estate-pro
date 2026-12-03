import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.core_client import CoreApiClient
from app.ui import router as ui_router

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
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
    application.state.settings = settings
    application.state.core_client = client
    try:
        yield
    finally:
        await client.aclose()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(ui_router)
