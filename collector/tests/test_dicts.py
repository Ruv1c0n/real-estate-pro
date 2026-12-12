"""Справочники Core API (ФТ-2.4): снимок с алиасами городов и деградация."""

import logging

import httpx
import pytest
from app.dicts import DictsService

CORE_API = "http://core-api.test"


def dictionaries(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/api/v1/countries":
        return httpx.Response(200, json=[{"code": "BY"}])
    if path == "/api/v1/sources":
        return httpx.Response(200, json=[{"code": "mock"}])
    if path == "/api/v1/currencies":
        return httpx.Response(200, json=[{"code": "USD", "rate_to_usd": 1}])
    assert path == "/api/v1/cities" and request.url.params["country"] == "BY"
    return httpx.Response(
        200,
        json=[{"country": "BY", "name": "Minsk", "aliases": ["Минск"]}],
    )


def not_a_list(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={})


def items_without_code(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=[1, 2])


def unavailable(request: httpx.Request) -> httpx.Response:
    return httpx.Response(503, json={"error": "unavailable"})


def no_connection(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectTimeout("")  # текст пуст — как при отказе соединения


@pytest.mark.anyio
async def test_snapshot_builds_city_index():
    client = httpx.AsyncClient(transport=httpx.MockTransport(dictionaries))
    snapshot = await DictsService(client, f"{CORE_API}/").refresh()  # слэш не мешает
    await client.aclose()

    assert snapshot.available
    assert snapshot.countries == {"BY"} and snapshot.sources == {"mock"}
    assert snapshot.canonical_city("BY", "  минск ") == "Minsk"  # алиас, без регистра
    assert snapshot.canonical_city("BY", "MINSK") == "Minsk"
    assert snapshot.canonical_city("BY", "Unknown") is None
    assert snapshot.canonical_city("RU", "Minsk") is None  # город вне страны


@pytest.mark.anyio
@pytest.mark.parametrize(
    "broken", [not_a_list, items_without_code, unavailable, no_connection]
)
async def test_unusable_dictionaries_degrade_to_none(broken, caplog):
    caplog.set_level(logging.WARNING, logger="app.dicts")
    client = httpx.AsyncClient(transport=httpx.MockTransport(broken))
    service = DictsService(client, CORE_API)

    assert await service.refresh() is None  # деградация, а не падение цикла
    assert service.snapshot is None
    await client.aclose()

    assert len(caplog.messages) == 1 and "недоступны" in caplog.messages[0]
    if broken is no_connection:
        assert "ConnectTimeout" in caplog.messages[0]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "path, body, reason",
    [
        pytest.param(
            "/api/v1/currencies",
            [{"code": "EUR", "rate_to_usd": "unavailable"}],
            "не число",
            id="rate-text",
        ),
        pytest.param(
            "/api/v1/currencies",
            [{"code": "EUR", "rate_to_usd": None}],
            "не число",
            id="rate-null",
        ),
        pytest.param(
            "/api/v1/currencies",
            [{"code": "EUR", "rate_to_usd": 0}],
            "не положителен",
            id="rate-zero",
        ),
        pytest.param("/api/v1/cities", [None], "ожидался объект", id="city-null"),
        pytest.param(
            "/api/v1/cities",
            [{"country": "BY", "name": "Minsk", "aliases": "Минск"}],
            "aliases",
            id="city-aliases-text",
        ),
    ],
)
async def test_malformed_entries_reject_whole_response(path, body, reason, caplog):
    caplog.set_level(logging.WARNING, logger="app.dicts")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == path:
            return httpx.Response(200, json=body)
        return dictionaries(request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    service = DictsService(client, CORE_API)

    assert await service.refresh() is None  # деградация, а не падение цикла
    assert service.snapshot is None
    await client.aclose()

    assert len(caplog.messages) == 1
    assert "недоступны" in caplog.messages[0]
    assert path in caplog.messages[0] and reason in caplog.messages[0]


@pytest.mark.anyio
async def test_malformed_response_keeps_last_valid_snapshot():
    rate = 1  # ответ /currencies меняется между вызовами

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/currencies":
            return httpx.Response(200, json=[{"code": "USD", "rate_to_usd": rate}])
        return dictionaries(request)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    service = DictsService(client, CORE_API)
    valid = await service.refresh()
    assert valid is not None and valid.available

    rate = "unavailable"
    assert await service.refresh(force=True) is valid  # последний валидный снимок
    assert service.snapshot is valid
    await client.aclose()
