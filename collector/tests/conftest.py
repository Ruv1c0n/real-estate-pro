"""Общие фикстуры и fake-объекты для тестов collector'а (без сети и БД).

Расширяется по мере поезда шагов: #99 — дампы/записи, #100 — Redis-стаб и
мини-Core API, #101 — сборка приложения и runner'а.
"""

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import httpx
import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"
DUMP_PATH = Path(__file__).resolve().parents[1] / "data" / "mock_dump.json"
CORE_API = "http://core-api.test"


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
        if path == "/health":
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
                200, json=[{"code": c, "name": c} for c in DICT_COUNTRIES]
            )
        if path == "/api/v1/sources":
            return httpx.Response(
                200, json=[{"code": s, "name": s} for s in DICT_SOURCES]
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


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def fake_redis() -> FakeRedis:
    return FakeRedis()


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
