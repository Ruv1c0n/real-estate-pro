"""Сквозной тест конвейера (issue #100): mock-дамп → нормализация →
Redis-дедуп → POST /api/v1/listings. Core API — мини-двойник с правилами
настоящего: дубль по (source, external_id) и проверка price_usd по курсу.
Компоненты конвейера настоящие; сетевого доступа нет."""

import json
from collections import Counter

import httpx
import pytest
from app.adapters.mock import MockAdapter
from app.dedup import DEDUP_SET_KEY, RedisDedup, url_hash
from app.dicts import DictsService
from app.normalize import NormalizeError, normalize
from app.publisher import CoreApiPublisher, DeliveryResult
from app.schemas import RawListing
from conftest import CORE_API, DUMP_PATH, FakeCoreApi, FakeRedis, make_raw


async def _no_sleep(_delay: float) -> None:
    return None


def make_publisher(core: FakeCoreApi) -> tuple[CoreApiPublisher, httpx.AsyncClient]:
    client = httpx.AsyncClient(transport=httpx.MockTransport(core.handler))
    return CoreApiPublisher(client, CORE_API, max_retries=0, sleep=_no_sleep), client


async def run_pipeline(records, redis: FakeRedis, core: FakeCoreApi) -> Counter:
    """Прогоняет записи через настоящие normalize/dedup/publisher."""
    counts: Counter = Counter()
    publisher, client = make_publisher(core)
    async with client:
        dicts = DictsService(client, CORE_API)
        dedup = RedisDedup(redis)
        snapshot = await dicts.refresh()
        for raw in records:
            try:
                payload = normalize(raw, snapshot)
            except NormalizeError:
                counts["skipped"] += 1
                continue
            if await dedup.processed(payload.source, payload.external_id):
                counts["dedup"] += 1
                continue
            result, _reason, _ = await publisher.send(payload.to_dict())
            if result in (DeliveryResult.CREATED, DeliveryResult.DUPLICATE):
                # Хэш помечается только после успешного ответа (ФТ-1.5).
                await dedup.mark_processed(payload.source, payload.external_id)
            counts[result.value] += 1
    return counts


@pytest.mark.anyio
async def test_real_dump_is_delivered_once():
    records = await MockAdapter(DUMP_PATH).fetch()  # встроенный дамп, 550 записей
    core, redis = FakeCoreApi(), FakeRedis()

    first = await run_pipeline(records, redis, core)

    assert first == Counter({"created": 550})
    assert len(core.listings) == 550
    assert {body["source"] for body in core.posts} == {"mock"}
    assert all(isinstance(body["price_usd"], int) for body in core.posts)
    # В dedup:urls — хэши ровно тех пар, что приняли (ТЗ 3.3).
    assert redis.sets == {
        DEDUP_SET_KEY: {url_hash("mock", r.external_id) for r in records}
    }

    # Повторный прогон без дублей: Redis отсекает всё, до Core API ничего не доходит.
    second = await run_pipeline(records, redis, core)

    assert second == Counter({"dedup": 550})
    assert len(core.listings) == 550
    assert len(core.posts) == 550


@pytest.mark.anyio
async def test_redis_outage_does_not_break_delivery():
    records = await MockAdapter(DUMP_PATH).fetch()

    # Redis недоступен с самого начала: записи всё равно доставляются (НФТ-7).
    core = FakeCoreApi()
    assert await run_pipeline(records, FakeRedis(fail=True), core) == Counter(
        {"created": 550}
    )

    # Redis лёг после первого прогона: дедуп пропускается, повторный прогон
    # уходит в идемпотентный API и получает дубли (200) — без новых записей.
    core, redis = FakeCoreApi(), FakeRedis()
    await run_pipeline(records, redis, core)
    redis.fail = True

    assert await run_pipeline(records, redis, core) == Counter({"duplicate": 550})
    assert len(core.listings) == 550
    assert len(core.posts) == 1100


@pytest.mark.anyio
async def test_incomplete_records_skipped_with_reason(tmp_path):
    dump = tmp_path / "dump.json"
    dump.write_text(
        json.dumps(
            [
                make_raw("seed-1"),
                make_raw("no-price", price=None),  # обязательного поля нет
                make_raw("zero-price", price=0),
                make_raw("bad-deal", deal_type="exchange"),
                make_raw("studio", rooms="студия"),
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    records = await MockAdapter(dump).fetch()
    core, redis = FakeCoreApi(), FakeRedis()

    # Причины пропусков проверяют тесты normalize (ФТ-1.3); здесь важно,
    # что битые записи не доходят до Core API, а целые — доходят.
    assert await run_pipeline(records, redis, core) == Counter(
        {"skipped": 3, "created": 2}
    )
    assert [body["external_id"] for body in core.posts] == ["seed-1", "studio"]
    assert core.posts[1]["rooms"] == 0  # «студия» = 0


@pytest.mark.anyio
async def test_core_422_is_not_retried_and_not_marked():
    # Справочники Core API недоступны: нормализация пропускает город «по формату»,
    # а сам Core API знает справочник и отвечает 422 (ТЗ 3.7).
    core, redis = FakeCoreApi(dictionaries=False), FakeRedis()
    records = [
        RawListing.model_validate(make_raw("known", city="Minsk")),
        RawListing.model_validate(make_raw("unknown", city="Gomel")),
    ]

    assert await run_pipeline(records, redis, core) == Counter(
        {"created": 1, "validation_error": 1}
    )
    # Прочие 4xx не повторяются: по одному запросу на запись.
    assert [body["external_id"] for body in core.posts] == ["known", "unknown"]
    assert list(core.listings) == [("mock", "known")]
    # Отклонённая запись не помечена — повторный запуск обработает её снова.
    assert redis.sets == {DEDUP_SET_KEY: {url_hash("mock", "known")}}


@pytest.mark.anyio
async def test_price_usd_mismatch_is_rejected_by_core():
    core = FakeCoreApi()
    publisher, client = make_publisher(core)
    async with client:
        snapshot = await DictsService(client, CORE_API).refresh()
        payload = normalize(
            RawListing.model_validate(make_raw("seed-9", price="1000", currency="BYN")),
            snapshot,
        )
        assert payload.price_usd == 310  # 1000 × 0.31, ROUND_HALF_UP (ТЗ 3.2)

        # В тело попала чужая price_usd: Core API сверяет её по своему курсу — 422.
        tampered = payload.to_dict()
        tampered["price_usd"] += 1
        result, reason, _ = await publisher.send(tampered)

    assert result is DeliveryResult.VALIDATION_ERROR
    assert "price_usd" in reason and "310" in reason
    assert core.posts == [tampered]  # один запрос: 4xx не повторяется (ФТ-1.6)
    assert core.listings == {}


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("price", "currency", "expected"),
    [
        ("2500", "RUB", 28),  # 2500 × 0.011 = 27.5 → 28
        ("999", "KZT", 2),  # 999 × 0.0021 = 2.0979 → 2
        ("450", "EUR", 495),  # 450 × 1.10
        ("1", "USD", 1),
    ],
)
async def test_collector_and_core_agree_on_price_usd(price, currency, expected):
    core = FakeCoreApi()
    publisher, client = make_publisher(core)
    async with client:
        snapshot = await DictsService(client, CORE_API).refresh()
        payload = normalize(
            RawListing.model_validate(
                make_raw(f"seed-{currency}", price=price, currency=currency)
            ),
            snapshot,
        )
        result, _reason, _ = await publisher.send(payload.to_dict())

    assert payload.price_usd == expected
    assert result is DeliveryResult.CREATED  # пересчёт Core API совпал
