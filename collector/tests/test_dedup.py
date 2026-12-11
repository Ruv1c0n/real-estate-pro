"""Redis-дедуп (ФТ-1.5, ТЗ 3.3, НФТ-7): SET dedup:urls, пометка после
доставки, деградация без Redis."""

import hashlib

import pytest
from app.dedup import DEDUP_SET_KEY, RedisDedup, url_hash
from conftest import FakeRedis

# contracts.md, «Дедупликация объявлений»: пример строки «avito|12345».
AVITO_12345_HASH = "1fbe48fc4a2d977e26360012fe6fa4b5a4c9adb76aabc04fcad268ba07f50f42"


def test_url_hash_follows_contract():
    assert url_hash("avito", "12345") == AVITO_12345_HASH
    # «|» внутри внешнего ID не экранируется: ID берётся целиком.
    assert url_hash("avito", "12|345") == hashlib.sha256(b"avito|12|345").hexdigest()
    assert url_hash("мок", "1") == hashlib.sha256("мок|1".encode()).hexdigest()


@pytest.mark.anyio
async def test_mark_and_processed_in_dedup_urls_set():
    redis = FakeRedis()
    dedup = RedisDedup(redis)

    assert await dedup.processed("avito", "12345") is False
    await dedup.mark_processed("avito", "12345")

    assert redis.sets == {DEDUP_SET_KEY: {AVITO_12345_HASH}}  # SET dedup:urls (ТЗ 3.3)
    assert await dedup.processed("avito", "12345") is True


@pytest.mark.anyio
async def test_redis_down_degrades_to_send():
    redis = FakeRedis(fail=True)
    dedup = RedisDedup(redis)
    # проверка отвечает «не видели» — отправка продолжается (НФТ-7)
    assert await dedup.processed("mock", "seed-1") is False
    # пометка молча пропускается, без падения
    await dedup.mark_processed("mock", "seed-1")

    assert redis.sets == {}  # ничего не запомнили: повторный запуск дошлёт снова


@pytest.mark.anyio
async def test_key_scoped_by_source():
    dedup = RedisDedup(FakeRedis())
    await dedup.mark_processed("mock", "seed-1")
    assert await dedup.processed("avito", "seed-1") is False


@pytest.mark.anyio
async def test_redis_recovery_is_logged_once(caplog):
    caplog.set_level("INFO", logger="app.dedup")
    redis = FakeRedis(fail=True)
    dedup = RedisDedup(redis)

    await dedup.processed("mock", "seed-1")
    await dedup.processed("mock", "seed-2")  # состояние не менялось — без спама

    redis.fail = False
    assert await dedup.processed("mock", "seed-1") is False

    messages = [record.getMessage() for record in caplog.records]
    assert sum("недоступен" in message for message in messages) == 1
    assert sum("снова доступен" in message for message in messages) == 1
