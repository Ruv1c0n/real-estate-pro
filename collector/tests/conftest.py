"""Общие фикстуры и fake-объекты для тестов collector'а (без сети и БД).

Поезд шагов: #99 — фикстуры источника и дампы/записи, #100 — Redis-стаб и
мини-Core API, #101 — сборка приложения, источник mock-avito и runner.
"""

import asyncio
import json
import random
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import httpx
import pytest
from app.adapters.mock import MockAdapter
from app.config import Settings
from app.core_client import CoreApiClient
from app.dedup import RedisDedup
from app.dicts import DictsService
from app.main import app as collector_app
from app.main import wire_state
from app.rate_limit import AsyncTokenBucketRateLimiter
from app.runner import CollectRunner

FIXTURES_DIR = Path(__file__).parent / "fixtures"
DUMP_PATH = Path(__file__).resolve().parents[1] / "data" / "mock_dump.json"
CORE_API = "http://core-api.test"
MOCK_SOURCE = "http://mock-avito.test"  # адрес mock-сервера в тестах

Handler = Callable[[httpx.Request], "httpx.Response"]


class FakeRedis:
    """Мини-стаб redis.asyncio.Redis: SET sismember/sadd и ping."""

    def __init__(self, fail: bool = False) -> None:
        self.sets: dict[str, set[str]] = {}
        self.fail = fail

    async def sismember(self, key: str, member: str) -> bool:
        if self.fail:
            raise ConnectionError("redis down")
        return member in self.sets.get(key, set())

    async def sadd(self, key: str, member: str) -> int:
        if self.fail:
            raise ConnectionError("redis down")
        members = self.sets.setdefault(key, set())
        if member in members:
            return 0
        members.add(member)
        return 1

    async def ping(self) -> bool:
        if self.fail:
            raise ConnectionError("redis down")
        return True


# Справочник — как в миграции core-api 0001_core_schema.py (ФТ-2.4, ТЗ 3.7).
DICT_COUNTRIES = ["BY", "RU", "PL", "KZ", "GE"]
DICT_CITIES: dict[str, list[tuple[str, list[str]]]] = {
    "BY": [("Minsk", ["Минск", "Мінск", "minsk"]), ("Brest", ["Брест", "brest"])],
    "RU": [
        ("Moscow", ["Москва", "мск", "moscow"]),
        ("Saint Petersburg", ["Санкт-Петербург", "спб", "piter"]),
    ],
    "PL": [("Warsaw", ["Варшава", "warszawa"]), ("Krakow", ["Краков", "kraków"])],
    "KZ": [("Astana", ["Астана", "нур-султан"]), ("Almaty", ["Алматы", "алма-ата"])],
    "GE": [("Tbilisi", ["Тбилиси", "tbilisi"]), ("Batumi", ["Батуми", "batumi"])],
}
DICT_SOURCES = ["mock", "avito"]
DICT_CURRENCIES = {
    "USD": Decimal(1),
    "BYN": Decimal("0.31"),
    "RUB": Decimal("0.011"),
    "PLN": Decimal("0.25"),
    "EUR": Decimal("1.10"),
    "KZT": Decimal("0.0021"),
    "GEL": Decimal("0.37"),
}


class FakeCoreApi:
    """Мини-Core API для сквозных тестов конвейера: справочники (ФТ-2.4),
    дубль по (source, external_id) → 200 и проверка price_usd по курсу
    (ТЗ 3.2/3.3) — те же правила, что в core-api/app/postgres_listing_store.py.
    """

    def __init__(self, *, dictionaries: bool = True) -> None:
        self.dictionaries = dictionaries
        self.listings: dict[tuple[str, str], dict] = {}
        self.posts: list[dict] = []
        self.requests: list[httpx.Request] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        path = request.url.path
        if path in ("/health", "/health/ready"):
            return httpx.Response(200, json={"status": "ok"})
        if request.method == "POST" and path == "/api/v1/listings":
            return self._post(request)
        if request.method == "GET":
            if not self.dictionaries:  # справочники ещё не отдаются (деградация)
                return self._error(404, "not_found", "справочники недоступны")
            return self._get(path, request)
        return self._error(404, "not_found", "Ресурс не найден")

    def _get(self, path: str, request: httpx.Request) -> httpx.Response:
        if path == "/api/v1/countries":
            return httpx.Response(
                200, json=[{"code": code, "name": code} for code in DICT_COUNTRIES]
            )
        if path == "/api/v1/sources":
            return httpx.Response(
                200, json=[{"code": code, "name": code} for code in DICT_SOURCES]
            )
        if path == "/api/v1/currencies":
            return httpx.Response(
                200,
                json=[
                    {"code": code, "rate_to_usd": float(rate)}
                    for code, rate in DICT_CURRENCIES.items()
                ],
            )
        if path == "/api/v1/cities":
            country = request.url.params["country"]
            return httpx.Response(
                200,
                json=[
                    {"country": country, "name": name, "aliases": aliases}
                    for name, aliases in DICT_CITIES.get(country, [])
                ],
            )
        return self._error(404, "not_found", "Ресурс не найден")

    def _post(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        self.posts.append(body)
        error = self._validation_error(body)
        if error is not None:
            return self._error(422, "validation_error", error)
        key = (body["source"], body["external_id"])
        existing = self.listings.get(key)
        if existing is not None:  # дубль — без новой записи и события
            return httpx.Response(200, json={"id": existing["id"], "created": False})
        stored = {**body, "id": len(self.listings) + 1}
        self.listings[key] = stored
        return httpx.Response(201, json={"id": stored["id"], "created": True})

    @staticmethod
    def _validation_error(body: dict) -> str | None:
        source = str(body.get("source", ""))
        country = str(body.get("country", ""))
        city = str(body.get("city", ""))
        if source not in DICT_SOURCES:
            return f"source {source} не найден"
        if country not in DICT_COUNTRIES:
            return f"country {country} не найден"
        if city not in dict(DICT_CITIES[country]):
            return f"city {city} не найден в {country}"
        currency = str(body.get("currency", ""))
        if currency not in DICT_CURRENCIES:
            return f"currency {currency} не найден"
        # Core API читает JSON-число как float и приводит к Decimal.
        price = body["price"]
        price = (
            Decimal(repr(price)) if isinstance(price, float) else Decimal(str(price))
        )
        expected = int(
            (price * DICT_CURRENCIES[currency]).quantize(
                Decimal(1), rounding=ROUND_HALF_UP
            )
        )
        if body["price_usd"] != expected:
            return f"price_usd не соответствует курсу {currency}: ожидается {expected}"
        return None

    @staticmethod
    def _error(status: int, error: str, message: str) -> httpx.Response:
        return httpx.Response(status, json={"error": error, "message": message})


NOW = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)


def source_item(item_id: str, published: datetime, **overrides) -> dict:
    """Элемент ответа источника в форме contracts.md §4."""
    item = {
        "id": item_id,
        "deal_type": "rent",
        "title": "2-к квартира, 45 м²",
        "price": 450,
        "currency": "USD",
        "country": "BY",
        "city": "Minsk",
        "address": "Минск, ул. Мира, 5",
        "rooms": 2,
        "area": 45.0,
        "floor": 3,
        "description": "Описание",
        "images": [],
        "published_at": published.isoformat(),
        "url": f"http://mock-avito.test/item/{item_id}",
    }
    item.update(overrides)
    return item


def source_items(count: int = 5) -> list[dict]:
    """count записей, от свежей к старой: NOW, NOW-1 ч, NOW-2 ч…"""
    return [
        source_item(str(number), NOW - timedelta(hours=number - 1))
        for number in range(1, count + 1)
    ]


class FakeSource:
    """mock-сервер с постраничной выдачей — свежие первыми (contracts.md §4)."""

    def __init__(self, items: list[dict] | None = None, *, status: int = 200) -> None:
        self.items = items if items is not None else source_items()
        self.status = status
        self.pages: list[int] = []
        self.authorization: list[str | None] = []

    def publish(self, item: dict) -> None:
        self.items.insert(0, item)

    def handler(self, request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        size = int(request.url.params["size"])
        self.pages.append(page)
        self.authorization.append(request.headers.get("Authorization"))
        if self.status != 200:
            return httpx.Response(
                self.status, json={"error": "chaos", "message": "fail"}
            )
        start = (page - 1) * size
        return httpx.Response(
            200,
            json={
                "items": self.items[start : start + size],
                "total": len(self.items),
                "page": page,
                "size": size,
            },
        )


def routed(**handlers: Handler) -> Handler:
    """Транспорт, раздающий запросы по хостам; неизвестный хост — отказ сети."""

    def handler(request: httpx.Request) -> httpx.Response:
        target = handlers.get(request.url.host)
        if target is None:
            raise httpx.ConnectError(f"no route to {request.url.host}", request=request)
        return target(request)

    return handler


def unreachable(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("connection refused", request=request)


def _routes(
    settings: Settings,
    core_handler: Handler | None,
    source_handler: Handler | None,
    external_handler: Handler | None = None,
) -> Handler:
    """Core API — всегда; mock-сервер и внешний API — если их адреса заданы в
    настройках (без обработчика источник считается недоступным)."""
    handlers: dict[str, Handler] = {"core-api.test": core_handler or _created_handler}
    if settings.mock_source_url:
        handlers[httpx.URL(settings.mock_source_url).host] = (
            source_handler or unreachable
        )
    if settings.source_api_url:
        handlers[httpx.URL(settings.source_api_url).host] = (
            external_handler or unreachable
        )
    return routed(**handlers)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def fake_redis() -> FakeRedis:
    return FakeRedis()


@pytest.fixture
def make_settings(tmp_path: Path):
    def factory(**overrides) -> Settings:
        values = {
            "MOCK_MODE": "true",
            "ADMIN_KEY": "",
            "MOCK_SOURCE_URL": "",
            "MOCK_DUMP_PATH": str(tmp_path / "dump.json"),
            "COLLECTOR_INTERVAL_SEC": "3600",
            "CORE_API_URL": CORE_API,
            "REDIS_URL": "redis://localhost:6379/0",
        }
        values.update(overrides)
        return Settings(**values)

    return factory


@pytest.fixture
async def wired_app():
    """Фабрика HTTP-клиента поверх collector-app с fake-зависимостями."""
    clients: list[httpx.AsyncClient] = []

    def factory(
        settings: Settings,
        handler: Handler | None = None,
        redis: FakeRedis | None = None,
        source_handler: Handler | None = None,
        external_handler: Handler | None = None,
    ):
        core = httpx.AsyncClient(
            transport=httpx.MockTransport(
                _routes(settings, handler, source_handler, external_handler)
            )
        )
        # Клиент чтения (UI, readiness) — поверх тех же маршрутов.
        core_client = CoreApiClient(
            base_url=settings.core_api_url,
            health_timeout_sec=settings.health_timeout_sec,
            rate_limiter=AsyncTokenBucketRateLimiter(
                rate_per_sec=settings.rate_limit_rps, capacity=settings.rate_limit_burst
            ),
            transport=httpx.MockTransport(
                _routes(settings, handler, source_handler, external_handler)
            ),
        )
        wire_state(collector_app, settings, core, redis or FakeRedis(), core_client)
        asgi = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=collector_app),
            base_url="http://collector.test",
        )
        clients.extend([core, core_client, asgi])
        return asgi

    yield factory

    for client in clients:
        await client.aclose()


@pytest.fixture
def make_runner():
    """Фабрика CollectRunner с подставляемым publisher'ом и дампом."""

    def factory(
        settings: Settings,
        publisher,
        *,
        core_handler: Handler | None = None,
        dedup: RedisDedup | None = None,
        redis: FakeRedis | None = None,
        dump_records: list[dict] | None = None,
        rng_seed: int = 1,
        source_handler: Handler | None = None,
        external_handler: Handler | None = None,
    ) -> tuple[CollectRunner, httpx.AsyncClient]:
        if dump_records is not None:
            write_dump(Path(settings.mock_dump_path), dump_records)
        core = httpx.AsyncClient(
            transport=httpx.MockTransport(
                _routes(settings, core_handler, source_handler, external_handler)
            )
        )
        runner = CollectRunner(
            settings,
            core,
            DictsService(core, settings.core_api_url),
            dedup or RedisDedup(redis or FakeRedis()),
            publisher,
            MockAdapter(settings.mock_dump_path, rng=random.Random(rng_seed)),
            rng=random.Random(rng_seed + 1),
        )
        return runner, core

    return factory


async def wait_run_done(runner: CollectRunner, run_id: str, timeout: float = 3.0):
    """Ждёт завершения фонового цикла, чтобы тест не висел вечно."""
    deadline = time.monotonic() + timeout
    run = runner.run_info(run_id)
    while run.status == "running" and time.monotonic() < deadline:
        await asyncio.sleep(0.01)
    return run


def load_fixture(name: str):
    """Фикстура ответа источника (JSON) — без сетевого доступа."""
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def make_raw(external_id: str = "seed-000001", **overrides) -> dict:
    """Корректная запись RawListing для дампов и тестов."""
    record = {
        "source": "mock",
        "external_id": external_id,
        "deal_type": "rent",
        "country": "BY",
        "city": "Minsk",
        "rooms": 2,
        "area_m2": 45.5,
        "price": 450,
        "currency": "USD",
        "url": f"http://mock.example/listing/{external_id}",
        "title": "2-к квартира, 45.5 м²",
        "address": "ул. Притыцкого, 10",
        "published_at": "2026-11-20T10:00:00+03:00",
    }
    record.update(overrides)
    return record


def write_dump(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")


def _created_handler(request: httpx.Request) -> httpx.Response:
    return httpx.Response(201, json={"id": 1, "created": True})
