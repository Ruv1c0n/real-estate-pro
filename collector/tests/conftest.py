"""Общие фикстуры и fake-объекты для тестов collector'а (без сети и БД).

Расширяется по мере поезда шагов: #99 — дампы/записи, #100 — Redis-стаб,
#101 — сборка приложения и runner'а.
"""

import json
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


class FakeRedis:
    """Мини-стаб redis.asyncio.Redis: достаточно exists/set/ping."""

    def __init__(self, fail: bool = False) -> None:
        self.storage: dict[str, str] = {}
        self.fail = fail

    async def exists(self, key: str) -> int:
        if self.fail:
            raise ConnectionError("redis down")
        return 1 if key in self.storage else 0

    async def set(self, key: str, value: str) -> None:
        if self.fail:
            raise ConnectionError("redis down")
        self.storage[key] = value

    async def ping(self) -> bool:
        if self.fail:
            raise ConnectionError("redis down")
        return True


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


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
