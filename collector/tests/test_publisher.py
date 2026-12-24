"""Доставка (ФТ-1.6): повторы на 5xx/429/сети, Retry-After, 4xx без повтора."""

from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest
from app.publisher import CoreApiPublisher, DeliveryResult


def http_date(delay: timedelta) -> str:
    """Retry-After HTTP-датой: «сейчас» + delay (IMF-fixdate, без локали)."""
    return format_datetime(datetime.now(UTC) + delay, usegmt=True)


def make_publisher(handler, delays: list[float] | None = None, max_retries: int = 5):
    async def instant_sleep(delay: float) -> None:
        if delays is not None:
            delays.append(delay)

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    publisher = CoreApiPublisher(
        client, "http://core-api.test", max_retries=max_retries, sleep=instant_sleep
    )
    return publisher, client


@pytest.mark.anyio
async def test_retries_on_500_then_created():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) < 3:
            return httpx.Response(
                500, json={"error": "internal_error", "message": "boom"}
            )
        return httpx.Response(201, json={"id": 1, "created": True})

    delays: list[float] = []
    publisher, client = make_publisher(handler, delays)
    result, message, retry_after = await publisher.send({"external_id": "x"})
    await client.aclose()

    assert result is DeliveryResult.CREATED
    assert message is None and retry_after is None
    assert len(calls) == 3
    assert delays == [1.0, 2.0]  # экспоненциальная задержка 1–30 с


@pytest.mark.anyio
async def test_422_not_retried():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            422,
            json={"error": "validation_error", "message": "rooms должен быть целым"},
        )

    publisher, client = make_publisher(handler)
    result, message, _ = await publisher.send({})
    await client.aclose()

    assert result is DeliveryResult.VALIDATION_ERROR
    assert "validation_error" in message


@pytest.mark.anyio
@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(422, json=[]),
        httpx.Response(422, json=None),
        httpx.Response(422, json="error"),
        httpx.Response(422, text="not json"),
        httpx.Response(422, json={"detail": "нет полей ошибки"}),
    ],
    ids=["array", "null", "string", "not-json", "object-without-fields"],
)
async def test_4xx_body_other_than_object_gives_status_only(response):
    def handler(_request: httpx.Request) -> httpx.Response:
        return response

    publisher, client = make_publisher(handler)
    result, message, _ = await publisher.send({})
    await client.aclose()

    assert (result, message) == (DeliveryResult.VALIDATION_ERROR, "HTTP 422")


@pytest.mark.anyio
async def test_error_message_takes_only_present_fields():
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(400, json={"error": "bad_request"})
        return httpx.Response(400, json={"message": "некорректный запрос"})

    publisher, client = make_publisher(handler)
    _result, only_error, _ = await publisher.send({})
    _result, only_message, _ = await publisher.send({})
    await client.aclose()

    assert only_error == "HTTP 400: bad_request"
    assert only_message == "HTTP 400: некорректный запрос"


@pytest.mark.anyio
async def test_rejected_record_does_not_stop_import():
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(422, json=[])
        return httpx.Response(201, json={"id": 1, "created": True})

    publisher, client = make_publisher(handler)
    first, reason, _ = await publisher.send({"external_id": "bad"})
    second, _, _ = await publisher.send({"external_id": "good"})
    await client.aclose()

    assert (first, reason) == (DeliveryResult.VALIDATION_ERROR, "HTTP 422")
    assert second is DeliveryResult.CREATED  # отклонённая запись пропущена, импорт идёт


@pytest.mark.anyio
async def test_duplicate_200():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"id": 5, "created": False})

    publisher, client = make_publisher(handler)
    result, _, _ = await publisher.send({})
    await client.aclose()

    assert result is DeliveryResult.DUPLICATE


@pytest.mark.anyio
async def test_retry_after_honored():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429, headers={"Retry-After": "7"}, json={"error": "too_many_requests"}
        )

    delays: list[float] = []
    publisher, client = make_publisher(handler, delays, max_retries=1)
    result, _, retry_after = await publisher.send({})
    await client.aclose()

    assert result is DeliveryResult.EXHAUSTED
    assert delays == [7.0]  # Retry-After учтён вместо базовой задержки 1 с
    assert retry_after == 7.0  # последний Retry-After отдан вызывающему


@pytest.mark.anyio
async def test_retry_after_http_date_honored():
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            headers={"Retry-After": http_date(timedelta(seconds=20))},
            json={"error": "too_many_requests"},
        )

    delays: list[float] = []
    publisher, client = make_publisher(handler, delays, max_retries=1)
    result, _, retry_after = await publisher.send({})
    await client.aclose()

    assert result is DeliveryResult.EXHAUSTED
    assert len(delays) == 1 and 19 < delays[0] <= 20  # пауза — до указанной даты
    assert 19 < retry_after <= 20  # та же пауза — и вызывающему


@pytest.mark.anyio
@pytest.mark.parametrize(
    "retry_after",
    ["120", http_date(timedelta(minutes=2))],
    ids=["seconds", "http-date"],
)
async def test_retry_after_over_cap_finishes_with_original_error(retry_after):
    calls = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(
            429,
            headers={"Retry-After": retry_after},
            json={"error": "too_many_requests"},
        )

    delays: list[float] = []
    publisher, client = make_publisher(handler, delays)
    result, message, retry_after = await publisher.send({})
    await client.aclose()

    assert result is DeliveryResult.EXHAUSTED
    assert calls == 1 and delays == []  # пауза не сокращена до потолка и не выдержана
    assert message.startswith("HTTP 429: Retry-After 1")
    assert message.endswith("с превышает потолок ожидания 30 с")
    # Пауза не потеряна: вызывающий ждёт её сам (Retry-After 2 минут).
    # HTTP-дата построена в parametrize, до запроса уходит пара секунд —
    # допуск широкий.
    assert retry_after == pytest.approx(120.0, abs=10.0)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "retry_after, expected",
    [("30", 30.0), ("soon", 1.0), (http_date(timedelta(seconds=-5)), 1.0)],
    ids=["at-cap", "unparseable", "date-in-past"],
)
async def test_retry_after_edge_values(retry_after, expected):
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": retry_after})

    delays: list[float] = []
    publisher, client = make_publisher(handler, delays, max_retries=1)
    await publisher.send({})
    await client.aclose()

    assert delays == [expected]  # на потолке — ждём; иначе базовая задержка 1 с


@pytest.mark.anyio
async def test_exhausted_after_all_attempts():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500, json={"error": "internal_error"})

    delays: list[float] = []
    publisher, client = make_publisher(handler, delays, max_retries=5)
    result, message, retry_after = await publisher.send({})
    await client.aclose()

    assert result is DeliveryResult.EXHAUSTED
    assert len(calls) == 6  # начальная + 5 повторов (ФТ-1.6)
    assert delays == [1.0, 2.0, 4.0, 8.0, 16.0]
    assert "500" in message
    assert retry_after is None  # в ответах 500 Retry-After не было


@pytest.mark.anyio
async def test_network_error_retried():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            raise httpx.ConnectError("connection refused")
        return httpx.Response(201, json={"id": 1, "created": True})

    delays: list[float] = []
    publisher, client = make_publisher(handler, delays)
    result, _, _ = await publisher.send({})
    await client.aclose()

    assert result is DeliveryResult.CREATED
    assert len(calls) == 2
    assert delays == [1.0]


@pytest.mark.anyio
async def test_network_exhaustion_names_error_without_text():
    # ConnectTimeout при отказе соединения приходит с пустой строкой —
    # причина в реестре запусков не должна оказаться пустой.
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("")

    publisher, client = make_publisher(handler, max_retries=0)
    result, message, _ = await publisher.send({})
    await client.aclose()

    assert result is DeliveryResult.EXHAUSTED
    assert message == "сеть: ConnectTimeout"
