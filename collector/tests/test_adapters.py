"""Адаптеры (ФТ-1.1/1.2/1.3/1.8): AvitoApiAdapter на фикстурах ответа
источника (без сетевого доступа) и встроенный MockAdapter."""

import logging
import random
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import httpx
import pytest
from app.adapters.avito import AvitoApiAdapter, published_moment
from app.adapters.base import AdapterError, SourceConfigError
from app.adapters.mock import MockAdapter
from conftest import load_fixture, make_raw, write_dump

TOKEN = "source-token"
URL = "http://source.test"


def make_adapter(handler, **options) -> tuple[AvitoApiAdapter, httpx.AsyncClient]:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    adapter = AvitoApiAdapter(URL, options.pop("token", TOKEN), client, **options)
    return adapter, client


class FakeSource:
    """Источник с постраничной выдачей — свежие первыми (contracts.md §4)."""

    def __init__(self, items: list[dict], *, status: int = 200) -> None:
        self.items = items
        self.status = status
        self.pages: list[int] = []

    def publish(self, item: dict) -> None:
        self.items.insert(0, item)

    def handler(self, request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        size = int(request.url.params["size"])
        self.pages.append(page)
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
        "url": f"http://source.test/item/{item_id}",
    }
    item.update(overrides)
    return item


def source_items(count: int = 5) -> list[dict]:
    """count записей, от свежей к старой: NOW, NOW-1 ч, NOW-2 ч…"""
    return [
        source_item(str(number), NOW - timedelta(hours=number - 1))
        for number in range(1, count + 1)
    ]


# --- AvitoApiAdapter: реквизиты и преобразование фикстур -------------------


def test_real_source_requires_credentials():
    client = httpx.AsyncClient()
    with pytest.raises(SourceConfigError):
        AvitoApiAdapter("", TOKEN, client)
    with pytest.raises(SourceConfigError):
        AvitoApiAdapter(URL, None, client)
    with pytest.raises(SourceConfigError):
        AvitoApiAdapter(URL, "", client)


@pytest.mark.anyio
async def test_fixture_response_maps_to_raw_listing():
    pages = {
        1: load_fixture("avito_search_page1.json"),
        2: load_fixture("avito_search_page2.json"),
    }
    seen: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(int(request.url.params["page"]))
        assert request.headers["Authorization"] == f"Bearer {TOKEN}"
        return httpx.Response(200, json=pages[seen[-1]])

    adapter, client = make_adapter(handler, page_size=3)
    raws = await adapter.fetch()
    await client.aclose()

    assert seen == [1, 2]  # пагинация скрыта внутри fetch()
    assert [raw.external_id for raw in raws] == [
        "3456789012",
        "3456789011",
        "3456789010",
        "3456789009",
        "3456789008",
    ]
    assert {raw.source for raw in raws} == {"avito"}

    first = raws[0]
    assert first.deal_type == "sale"
    assert Decimal(str(first.area_m2)) == Decimal("70.5")  # area → area_m2
    assert first.photos == [  # images → photos, порядок сохранён
        "https://www.avito.ru/image/3456789012_1.jpg",
        "https://www.avito.ru/image/3456789012_2.jpg",
    ]
    assert first.description.startswith("<b>")  # очистка HTML — задача normalize
    assert first.published_at == "2026-11-18T12:00:00+03:00"  # как отдал источник
    assert "seller" not in first.model_dump()  # поле источника не входит в RawListing

    studio = raws[2]
    assert studio.rooms == 0
    assert studio.address is None and studio.floor is None


@pytest.mark.anyio
async def test_pagination_stops_by_total_on_full_page():
    source = FakeSource(source_items(6))
    adapter, client = make_adapter(source.handler, page_size=3)
    raws = await adapter.fetch()
    await client.aclose()

    assert source.pages == [1, 2]  # страница полная, но total достигнут
    assert len(raws) == 6


@pytest.mark.anyio
async def test_broken_items_skipped_with_reason(caplog):
    caplog.set_level(logging.WARNING, logger="app.adapters.avito")

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=load_fixture("avito_search_broken.json"))

    adapter, client = make_adapter(handler, page_size=4)
    raws = await adapter.fetch()
    await client.aclose()

    # Запись без id, с rooms-объектом и «не объект» пропущены, целая — дошла.
    assert [raw.external_id for raw in raws] == ["3456789012"]
    reasons = [record.getMessage() for record in caplog.records]
    assert len(reasons) == 3
    assert all("страница 1" in reason for reason in reasons)
    assert all("\n" not in reason for reason in reasons)  # причина — одной строкой
    assert "позиция 2" in reasons[0] and reasons[0].endswith("'id'")
    assert "позиция 3" in reasons[1] and "rooms" in reasons[1]
    assert "позиция 4" in reasons[2] and "не объект" in reasons[2]


@pytest.mark.anyio
@pytest.mark.parametrize("status", [429, 500, 404])
async def test_source_error_raises_adapter_error(status):
    source = FakeSource(source_items(3), status=status)
    adapter, client = make_adapter(source.handler)
    with pytest.raises(AdapterError):
        await adapter.fetch()
    await client.aclose()


@pytest.mark.anyio
@pytest.mark.parametrize(
    "failure, detail",
    [
        (httpx.ConnectError("connection refused"), "connection refused"),
        (httpx.ReadTimeout("timed out"), "timed out"),
        (httpx.ConnectTimeout(""), "ConnectTimeout"),  # пустой текст у httpx
    ],
)
async def test_network_failure_raises_adapter_error(failure, detail):
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise failure
        return httpx.Response(200, json={"results": []})

    adapter, client = make_adapter(handler)
    with pytest.raises(AdapterError, match=f"источник недоступен: {detail}"):
        await adapter.fetch()
    with pytest.raises(AdapterError, match="нет массива items"):
        await adapter.fetch()
    await client.aclose()


@pytest.mark.anyio
async def test_page_limit_leaves_rest_unread(caplog):
    caplog.set_level(logging.WARNING, logger="app.adapters.avito")
    source = FakeSource(source_items(5))
    adapter, client = make_adapter(source.handler, page_size=3, max_pages=1)
    raws = await adapter.fetch()
    await client.aclose()

    assert len(raws) == 3
    assert source.pages == [1]
    assert "остаток не прочитан" in caplog.text


@pytest.mark.anyio
async def test_rate_limiter_guards_each_page():
    class CountingLimiter:
        """Стаб ограничителя: считает выдачи токена."""

        def __init__(self) -> None:
            self.acquired = 0

        async def acquire(self) -> None:
            self.acquired += 1

    limiter = CountingLimiter()
    source = FakeSource(source_items(5))
    adapter, client = make_adapter(source.handler, page_size=3, rate_limiter=limiter)

    await adapter.fetch()
    await client.aclose()

    assert limiter.acquired == 2  # по токену на каждую страницу источника


# --- Источник mock-avito: тот же адаптер, другой адрес --------------------


@pytest.mark.anyio
@pytest.mark.parametrize("token", [None, "", "real-api-secret"])
async def test_mock_server_source_is_mock_and_gets_no_credentials(token):
    seen: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers.get("Authorization"))
        return httpx.Response(200, json=load_fixture("avito_search_page1.json"))

    adapter, client = make_adapter(handler, token=token, source="mock", page_size=50)
    raws = await adapter.fetch()
    await client.aclose()

    assert adapter.code == "mock"
    assert {raw.source for raw in raws} == {"mock"}  # синтетика не выдаётся за Авито
    assert seen == [None]  # реквизиты реального API mock-серверу не передаются


# --- Stream-режим: новые записи источника ---------------------------------


@pytest.mark.anyio
async def test_fetch_new_first_call_only_sets_watermark():
    source = FakeSource(source_items(5))
    adapter, client = make_adapter(source.handler, page_size=2)

    assert await adapter.fetch_new() == []  # накопленный набор — не поток

    source.publish(source_item("6", NOW + timedelta(minutes=1)))
    assert [raw.external_id for raw in await adapter.fetch_new()] == ["6"]
    assert await adapter.fetch_new() == []  # повторно та же запись не отдаётся
    await client.aclose()


@pytest.mark.anyio
async def test_fetch_new_reads_pages_until_watermark_oldest_first():
    source = FakeSource(source_items(5))
    adapter, client = make_adapter(source.handler, page_size=2)
    await adapter.fetch_new()

    source.publish(source_item("6", NOW + timedelta(minutes=1)))
    source.publish(source_item("7", NOW + timedelta(minutes=2)))
    source.publish(source_item("8", NOW + timedelta(minutes=3)))  # свежая первая
    source.pages.clear()

    raws = await adapter.fetch_new()
    await client.aclose()

    assert [raw.external_id for raw in raws] == ["6", "7", "8"]  # старые вперёд
    # Третья страница старше отметки — на ней обход остановился; вторая
    # закончилась на отметке, и по равенству читается дальше.
    assert source.pages == [1, 2, 3]


@pytest.mark.anyio
async def test_fetch_new_same_second_record_delivered_once():
    source = FakeSource(source_items(5))
    adapter, client = make_adapter(source.handler, page_size=2)
    await adapter.fetch_new()

    # Опубликовано в ту же секунду, что и отметка, — но позже по счёту.
    source.publish(source_item("6", NOW))
    assert [raw.external_id for raw in await adapter.fetch_new()] == ["6"]
    assert await adapter.fetch_new() == []
    await client.aclose()


@pytest.mark.anyio
async def test_fetch_new_same_moment_record_on_next_page_is_not_lost():
    source = FakeSource(
        [
            source_item("1", NOW),
            source_item("2", NOW),
            source_item("3", NOW - timedelta(hours=1)),
            source_item("4", NOW - timedelta(hours=2)),
        ]
    )
    adapter, client = make_adapter(source.handler, page_size=2)
    await adapter.fetch_new()  # отметка — NOW; записи её момента: «1» и «2»

    # Новая запись опубликована в тот же момент, что и отметка, и источник
    # ставит её после старых с тем же временем: она первая на второй странице.
    source.items.insert(2, source_item("9", NOW))
    source.pages.clear()

    assert [raw.external_id for raw in await adapter.fetch_new()] == ["9"]
    assert source.pages == [1, 2]
    assert await adapter.fetch_new() == []  # повторно та же запись не отдаётся
    await client.aclose()


@pytest.mark.anyio
async def test_fetch_new_failed_page_does_not_mark_record_processed():
    source = FakeSource(source_items(5))
    fail_page_2 = {"on": False}

    def handler(request: httpx.Request) -> httpx.Response:
        if fail_page_2["on"] and int(request.url.params["page"]) == 2:
            return httpx.Response(503, json={"error": "chaos", "message": "fail"})
        return source.handler(request)

    adapter, client = make_adapter(handler, page_size=2)
    await adapter.fetch_new()  # отметка — NOW; её момент у «1»

    # Новая запись момента отметки найдена на первой странице, но обход
    # падает на следующей: состояние адаптера не должно меняться, иначе
    # повторный вызов посчитает «9» обработанной и потеряет её.
    source.items.insert(1, source_item("9", NOW))
    fail_page_2["on"] = True
    with pytest.raises(AdapterError):
        await adapter.fetch_new()

    fail_page_2["on"] = False  # источник восстановился
    assert [raw.external_id for raw in await adapter.fetch_new()] == ["9"]
    assert await adapter.fetch_new() == []  # повторно та же запись не отдаётся
    await client.aclose()


@pytest.mark.anyio
async def test_fetch_new_first_call_reads_whole_watermark_moment():
    # Записи момента отметки уходят на вторую страницу.
    source = FakeSource(
        [
            source_item("1", NOW),
            source_item("2", NOW),
            source_item("3", NOW),
            source_item("4", NOW - timedelta(hours=1)),
            source_item("5", NOW - timedelta(hours=2)),
        ]
    )
    adapter, client = make_adapter(source.handler, page_size=2)

    assert await adapter.fetch_new() == []
    assert source.pages == [1, 2]  # первый вызов дошёл до конца момента отметки
    # Запись «3» накоплена к моменту отметки — поток её не повторяет.
    assert await adapter.fetch_new() == []

    # Новый момент отметки тянется на третью страницу — читается до конца.
    source.items.insert(3, source_item("9", NOW))
    source.pages.clear()
    assert [raw.external_id for raw in await adapter.fetch_new()] == ["9"]
    assert source.pages == [1, 2, 3]
    await client.aclose()


@pytest.mark.anyio
async def test_fetch_new_ignores_older_records_after_source_reset():
    source = FakeSource(source_items(5))
    adapter, client = make_adapter(source.handler, page_size=2)
    await adapter.fetch_new()

    # Сброс источника: набор пересоздан «в прошлом» — поток его не повторяет.
    source.items = [
        source_item(f"old-{number}", NOW - timedelta(days=number))
        for number in range(1, 4)
    ]
    assert await adapter.fetch_new() == []
    source.publish(source_item("late", NOW - timedelta(hours=5)))
    assert await adapter.fetch_new() == []  # отметка назад не сдвинулась
    await client.aclose()


def test_published_moment_normalizes_offsets():
    moment = published_moment("2026-11-18T12:00:00+03:00")
    assert moment == datetime(2026, 11, 18, 9, 0, tzinfo=UTC)
    # Без смещения время трактуется как UTC (ТЗ 3.2).
    assert published_moment("2026-11-18T12:00:00") == datetime(
        2026, 11, 18, 12, 0, tzinfo=UTC
    )
    assert published_moment("вчера") is None
    assert published_moment(None) is None
    assert published_moment("  ") is None


# --- MockAdapter: встроенный дамп -----------------------------------------


@pytest.mark.anyio
async def test_mock_batch_ids_stable(tmp_path):
    path = tmp_path / "dump.json"
    write_dump(path, [make_raw("seed-1"), make_raw("seed-2")])
    adapter = MockAdapter(path, rng=random.Random(1))

    first = await adapter.fetch()
    second = await adapter.fetch()

    assert [r.external_id for r in first] == ["seed-1", "seed-2"]
    assert [r.external_id for r in second] == ["seed-1", "seed-2"]  # стабильные ID


@pytest.mark.anyio
async def test_mock_dump_problems(tmp_path):
    with pytest.raises(AdapterError, match="недоступен"):
        await MockAdapter(tmp_path / "absent.json").fetch()
    (tmp_path / "broken.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(AdapterError, match="повреждён"):
        await MockAdapter(tmp_path / "broken.json").fetch()
    (tmp_path / "object.json").write_text("{}", encoding="utf-8")
    with pytest.raises(AdapterError, match="JSON-массивом"):
        await MockAdapter(tmp_path / "object.json").fetch()


@pytest.mark.anyio
async def test_stream_ids_unique_and_disjoint_from_dump(tmp_path):
    path = tmp_path / "dump.json"
    write_dump(path, [make_raw("seed-000001"), make_raw("seed-000002")])
    adapter = MockAdapter(path, rng=random.Random(2))

    records = [await adapter.fetch_stream_one() for _ in range(30)]
    ids = {record.external_id for record in records}

    assert len(ids) == 30  # уникальные
    assert all(value.startswith("gen-") for value in ids)  # не пересекаются с seed-


@pytest.mark.anyio
async def test_stream_record_derives_from_dump_template(tmp_path):
    templates = [
        make_raw("seed-1", country="PL", city="Warsaw", currency="PLN", price="2900"),
        make_raw("seed-2", country="GE", city="Tbilisi", currency="GEL", price="900"),
    ]
    dump_path = tmp_path / "dump.json"
    write_dump(dump_path, templates)
    adapter = MockAdapter(dump_path, rng=random.Random(3))
    before = datetime.now(UTC)

    record = await adapter.fetch_stream_one()

    assert record.source == "mock"
    assert record.external_id.startswith("gen-")
    assert record.url == f"http://mock.example/listing/{record.external_id}"
    template = next(item for item in templates if item["currency"] == record.currency)
    assert (record.country, record.city, record.deal_type) == (
        template["country"],
        template["city"],
        template["deal_type"],
    )
    # Цена и площадь отличаются от образца не более чем на 20 % / 10 %.
    price, base = Decimal(str(record.price)), Decimal(str(template["price"]))
    assert Decimal("0.85") * base <= price <= Decimal("1.2") * base
    area, base_area = Decimal(str(record.area_m2)), Decimal(str(template["area_m2"]))
    assert Decimal("0.9") * base_area <= area <= Decimal("1.1") * base_area
    assert datetime.fromisoformat(record.published_at) >= before.replace(microsecond=0)


@pytest.mark.anyio
async def test_stream_requires_dump(tmp_path):
    with pytest.raises(AdapterError):
        await MockAdapter(tmp_path / "absent.json").fetch_stream_one()
