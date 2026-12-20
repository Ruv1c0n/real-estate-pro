"""Runner (ФТ-1.2/1.4/1.5/1.6/1.8): источник и подмена, счётчики цикла,
дедуп, отказ Core API, 409 и stream-режим."""

import asyncio
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest
from app.core_client import CoreApiClient
from app.dedup import DEDUP_SET_KEY, url_hash
from app.main import _start_background, run_app
from app.main import app as collector_app
from app.publisher import DeliveryResult
from app.runner import RunInProgressError
from conftest import (
    MOCK_SOURCE,
    NOW,
    FakeCoreApi,
    FakeRedis,
    FakeSource,
    make_raw,
    routed,
    source_item,
    source_items,
    wait_run_done,
    write_dump,
)

CREATED = (DeliveryResult.CREATED, None, None)


class StubPublisher:
    """Publisher-стаб: заготовленные результаты по очереди; записи с
    external_id из rejected получают 422 от Core API."""

    def __init__(
        self, *results: tuple[DeliveryResult, str | None, float | None]
    ) -> None:
        self.queue = list(results)
        self.sent: list[dict] = []
        self.rejected: set[str] = set()

    async def send(self, payload: dict):
        self.sent.append(payload)
        if payload["external_id"] in self.rejected:
            return (
                DeliveryResult.VALIDATION_ERROR,
                "HTTP 422: validation_error: bad",
                None,
            )
        if len(self.queue) > 1:
            return self.queue.pop(0)
        return self.queue[0]


def dedup_hashes(*pairs: tuple[str, str]) -> dict[str, set[str]]:
    return {
        DEDUP_SET_KEY: {url_hash(source, external_id) for source, external_id in pairs}
    }


# --- Пакетный цикл: счётчики и дедуп ---------------------------------------


@pytest.mark.anyio
async def test_cycle_counts_and_marks_dedup(make_settings, make_runner):
    publisher = StubPublisher(CREATED)
    redis = FakeRedis()
    runner, core = make_runner(
        make_settings(),
        publisher,
        redis=redis,
        dump_records=[make_raw("seed-1"), make_raw("seed-2"), make_raw("bad", price=0)],
    )

    run = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert run.status == "completed"
    assert run.source_used == "mock" and run.fallback_used is False
    assert run.created == 2
    assert run.skipped_invalid == 1
    assert run.reasons and "price" in run.reasons[0]
    # В dedup:urls помечены только доставленные записи (ФТ-1.5).
    assert redis.sets == dedup_hashes(("mock", "seed-1"), ("mock", "seed-2"))


@pytest.mark.anyio
async def test_second_cycle_skips_dedup(make_settings, make_runner):
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(), publisher, dump_records=[make_raw("seed-1")]
    )

    first = await wait_run_done(runner, await runner.start_cycle())
    second = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert first.created == 1
    assert second.created == 0
    assert second.skipped_dedup == 1
    assert len(publisher.sent) == 1  # дубль повторно не отправлялся


# --- Источник: mock-сервер, встроенный дамп, внешний API (ФТ-1.2) -----------


@pytest.mark.anyio
async def test_mock_server_is_the_source_in_mock_mode(make_settings, make_runner):
    server = FakeSource(source_items(3))
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(MOCK_SOURCE_URL=MOCK_SOURCE),
        publisher,
        source_handler=server.handler,
    )

    run = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert run.status == "completed"
    assert run.source_used == "mock" and run.fallback_used is False
    assert run.fetched == 3 and run.created == 3
    # Записи mock-сервера — синтетика: source=mock и без чужих реквизитов.
    assert {payload["source"] for payload in publisher.sent} == {"mock"}
    assert [payload["external_id"] for payload in publisher.sent] == ["1", "2", "3"]
    assert server.authorization == [None]


@pytest.mark.anyio
async def test_mock_server_down_falls_back_to_builtin_dump(
    make_settings, make_runner, caplog
):
    caplog.set_level("INFO", logger="app.runner")
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(MOCK_SOURCE_URL=MOCK_SOURCE),  # сервер не отвечает
        publisher,
        dump_records=[make_raw("seed-1")],
    )

    first = await wait_run_done(runner, await runner.start_cycle())
    second = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert first.status == "completed" and first.fallback_used is True
    assert first.created == 1 and second.created == 0  # повтор — дедуп
    assert {payload["external_id"] for payload in publisher.sent} == {"seed-1"}
    # Подмена отражается в логах — по одному сообщению, без повтора на цикл.
    warnings = [m for m in caplog.messages if "подмена на mock" in m]
    assert len(warnings) == 1 and "«mock»" in warnings[0]


@pytest.mark.anyio
async def test_source_recovery_is_logged(make_settings, make_runner, caplog):
    caplog.set_level("INFO", logger="app.runner")
    server = FakeSource(source_items(1), status=500)
    publisher = StubPublisher(CREATED)
    settings = make_settings(MOCK_SOURCE_URL=MOCK_SOURCE)
    runner, core = make_runner(
        settings,
        publisher,
        source_handler=server.handler,
        dump_records=[make_raw("seed-1")],
    )

    down = await wait_run_done(runner, await runner.start_cycle())
    server.status = 200
    up = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert down.fallback_used is True and up.fallback_used is False
    assert up.created == 1  # запись сервера (id «1») — новая для Core API
    assert sum("снова доступен" in m for m in caplog.messages) == 1


@pytest.mark.anyio
async def test_all_sources_down_fails_the_run(make_settings, make_runner):
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(make_settings(MOCK_SOURCE_URL=MOCK_SOURCE), publisher)

    run = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert run.status == "failed"
    assert "все источники недоступны" in run.error
    assert run.created == 0 and publisher.sent == []


@pytest.mark.anyio
async def test_external_api_is_used_when_mock_mode_off(make_settings, make_runner):
    external = FakeSource(source_items(2))
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(
            MOCK_MODE="false",
            SOURCE_API_URL="http://avito.test",
            SOURCE_API_TOKEN="secret-token",
        ),
        publisher,
        external_handler=external.handler,
    )

    run = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert run.source_used == "avito" and run.fallback_used is False
    assert run.created == 2
    assert {payload["source"] for payload in publisher.sent} == {"avito"}
    assert external.authorization == ["Bearer secret-token"]


@pytest.mark.anyio
async def test_external_api_without_credentials_reports_and_uses_mock(
    make_settings, make_runner, caplog
):
    caplog.set_level("ERROR", logger="app.runner")
    server = FakeSource(source_items(1))
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(MOCK_MODE="false", MOCK_SOURCE_URL=MOCK_SOURCE),
        publisher,
        source_handler=server.handler,
    )

    run = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    # ФТ-1.2: об ошибке сказано явно, сбор ушёл в mock с source=mock.
    assert any("не настроен" in m for m in caplog.messages)
    assert run.source_used == "mock" and run.status == "completed"
    # Ожидаемый внешний API заменён mock-ом, пусть тот и первый в цепочке.
    assert run.fallback_used is True
    assert {payload["source"] for payload in publisher.sent} == {"mock"}
    assert server.authorization == [
        None
    ]  # реквизиты реального API не уходят mock-серверу


@pytest.mark.anyio
async def test_external_api_failure_falls_back_to_mock_server(
    make_settings, make_runner
):
    external = FakeSource(status=500)
    server = FakeSource(source_items(1))
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(
            MOCK_MODE="false",
            SOURCE_API_URL="http://avito.test",
            SOURCE_API_TOKEN="secret-token",
            MOCK_SOURCE_URL=MOCK_SOURCE,
        ),
        publisher,
        source_handler=server.handler,
        external_handler=external.handler,
    )

    run = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert run.status == "completed" and run.fallback_used is True
    assert run.source_used == "mock" and run.created == 1
    assert {payload["source"] for payload in publisher.sent} == {"mock"}


@pytest.mark.anyio
async def test_fallback_chain_reaches_builtin_dump(make_settings, make_runner):
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(
            MOCK_MODE="false",
            SOURCE_API_URL="http://avito.test",
            SOURCE_API_TOKEN="secret-token",
            MOCK_SOURCE_URL=MOCK_SOURCE,  # и mock-сервер не отвечает
        ),
        publisher,
        external_handler=FakeSource(status=429).handler,  # блокировка API
        dump_records=[make_raw("seed-1")],
    )

    run = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert run.status == "completed" and run.fallback_used is True
    assert [payload["external_id"] for payload in publisher.sent] == ["seed-1"]


# --- Доставка: отказ Core API и 4xx ----------------------------------------


@pytest.mark.anyio
async def test_exhausted_delivery_not_marked(make_settings, make_runner):
    publisher = StubPublisher(
        (DeliveryResult.EXHAUSTED, "HTTP 500 после 6 попыток", None)
    )
    redis = FakeRedis()
    runner, core = make_runner(
        make_settings(), publisher, redis=redis, dump_records=[make_raw("seed-1")]
    )

    run = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert run.status == "failed" and run.failed_delivery == 1
    assert redis.sets == {}  # непомечена — повторный запуск обработает снова


@pytest.mark.anyio
async def test_cycle_stops_when_core_api_stays_down(make_settings, make_runner):
    publisher = StubPublisher(
        (DeliveryResult.EXHAUSTED, "сеть: connection refused", None)
    )
    runner, core = make_runner(
        make_settings(),
        publisher,
        dump_records=[make_raw("seed-1"), make_raw("seed-2"), make_raw("seed-3")],
    )

    run = await wait_run_done(runner, await runner.start_cycle())

    # Остаток в недоступный API не шлётся: записи ждут повторного запуска (ФТ-1.6).
    assert run.status == "failed"
    assert "Core API недоступен" in run.error
    assert run.failed_delivery == 1 and run.not_processed == 2
    assert len(publisher.sent) == 1

    # Активный запуск не завис: повторный запуск сразу доступен.
    retry = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert retry.status == "failed" and len(publisher.sent) == 2


@pytest.mark.anyio
async def test_rejected_record_does_not_stop_cycle(make_settings, make_runner, caplog):
    caplog.set_level("INFO", logger="app.runner")
    publisher = StubPublisher(CREATED)
    publisher.rejected = {"seed-2"}
    runner, core = make_runner(
        make_settings(),
        publisher,
        dump_records=[make_raw("seed-1"), make_raw("seed-2"), make_raw("seed-3")],
    )

    run = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert run.status == "completed"
    assert run.created == 2 and run.rejected == 1 and run.not_processed == 0
    assert run.reasons == ["seed-2: HTTP 422: validation_error: bad"]
    assert sum("Отклонено Core API mock/seed-2" in m for m in caplog.messages) == 1


# --- Параллельные циклы не допускаются (ФТ-1.4) ----------------------------


@pytest.mark.anyio
async def test_second_start_while_active_conflicts(make_settings, make_runner):
    release = asyncio.Event()

    class SlowPublisher:
        async def send(self, payload: dict):
            await release.wait()
            return CREATED

    runner, core = make_runner(
        make_settings(),
        SlowPublisher(),
        dump_records=[make_raw("seed-1"), make_raw("seed-2")],
    )

    run_id = await runner.start_cycle()
    with pytest.raises(RunInProgressError):
        await runner.start_cycle()  # активный запуск — 409 у API (ФТ-1.4)
    await asyncio.sleep(0)  # цикл взял блокировку и ушёл в первый POST
    assert await runner.stream_tick() == []  # поток не идёт параллельно циклу

    release.set()
    run = await wait_run_done(runner, run_id)

    assert run.created == 2
    # Цикл завершён — следующий запуск снова доступен.
    again = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert again.status == "completed"


@pytest.mark.anyio
async def test_shutdown_cancels_stuck_cycle_and_reports_it(make_settings, make_runner):
    release = asyncio.Event()

    class SlowPublisher:
        async def send(self, payload: dict):
            await release.wait()  # Core API не отвечает
            return CREATED

    runner, core = make_runner(
        make_settings(), SlowPublisher(), dump_records=[make_raw("seed-1")]
    )
    run_id = await runner.start_cycle()
    await asyncio.sleep(0)
    started = time.monotonic()

    await runner.shutdown(grace=0.05)
    await core.aclose()

    assert time.monotonic() - started < 2  # завершение не зависает (НФТ-9)
    run = runner.run_info(run_id)
    assert run.status == "failed" and "остановлен" in run.error
    assert run.finished_at  # цикл зафиксирован, а не брошен «running»
    release.set()


@pytest.mark.anyio
@pytest.mark.parametrize("mode", ["batch", "stream"])
async def test_app_stops_while_core_api_does_not_respond(
    make_settings, monkeypatch, caplog, mode
):
    """Остановка приложения при зависшей доставке (Core API не отвечает):
    фоновая задача и активный цикл — под общим лимитом, затем отмена."""
    monkeypatch.setattr("app.runner._SHUTDOWN_GRACE_SEC", 0.05)
    caplog.set_level("WARNING", logger="app.runner")
    settings = make_settings(MOCK_PUBLISH_MODE=mode)
    write_dump(Path(settings.mock_dump_path), [make_raw("seed-1")])
    core_api = FakeCoreApi()
    hung, release = asyncio.Event(), asyncio.Event()

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            hung.set()
            await release.wait()  # Core API не отвечает — доставка висит
        return core_api.handler(request)

    routes = routed(**{"core-api.test": handler})
    core_client = CoreApiClient(
        base_url=settings.core_api_url, transport=httpx.MockTransport(routes)
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(routes)) as http:
        async with run_app(collector_app, settings, http, FakeRedis(), core_client):
            await asyncio.wait_for(hung.wait(), timeout=3)  # доставка зависла
            started = time.monotonic()
        stopped_after = time.monotonic() - started
    release.set()
    await core_client.aclose()

    assert stopped_after < 2  # лимит истёк — задачи отменены, сервис остановлен
    stopped = "остановлен" if mode == "batch" else "остановлена"  # цикл / итерация
    assert any(f"{stopped} при завершении сервиса" in m for m in caplog.messages)
    background = ("schedule_loop", "stream_loop", "_run_cycle")
    assert not [
        task
        for task in asyncio.all_tasks()
        if task.get_coro().__name__ in background and not task.done()
    ]


# --- Stream-режим (ФТ-1.8) --------------------------------------------------


@pytest.mark.anyio
async def test_stream_tick_generates_record_from_dump(make_settings, make_runner):
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(), publisher, dump_records=[make_raw("seed-1")]
    )

    raws = await runner.stream_tick()
    await core.aclose()

    assert len(raws) == 1
    record = raws[0]
    assert record.external_id.startswith("gen-")  # не пересекается с ID дампа (seed-)
    assert publisher.sent[0]["external_id"] == record.external_id
    assert publisher.sent[0]["source"] == "mock"
    assert runner.stream_stats.sent == 1


@pytest.mark.anyio
async def test_stream_tick_polls_mock_server_for_new_records(
    make_settings, make_runner
):
    server = FakeSource()
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(MOCK_SOURCE_URL=MOCK_SOURCE),
        publisher,
        source_handler=server.handler,
    )

    assert await runner.stream_tick() == []  # накопленный набор — не поток
    server.publish(source_item("gen-000001", NOW + timedelta(minutes=1)))

    raws = await runner.stream_tick()
    assert [raw.external_id for raw in raws] == ["gen-000001"]
    assert publisher.sent[0]["source"] == "mock"
    assert await runner.stream_tick() == []  # повторно запись не отдаётся
    await core.aclose()

    assert len(publisher.sent) == 1
    assert runner.stream_stats.sent == 1 and runner.stream_stats.last_source == "mock"


@pytest.mark.anyio
async def test_stream_undelivered_record_is_retried_next_tick(
    make_settings, make_runner
):
    # Core API отказал в одной итерации и восстановился к следующей. Отметка
    # чтения источника уже сдвинута — повторно он эту запись не отдаст.
    publisher = StubPublisher(
        (DeliveryResult.EXHAUSTED, "HTTP 500 после 6 попыток", None), CREATED
    )
    server = FakeSource()
    runner, core = make_runner(
        make_settings(MOCK_SOURCE_URL=MOCK_SOURCE),
        publisher,
        source_handler=server.handler,
    )
    await runner.stream_tick()  # первый вызов — только отметка чтения
    server.publish(source_item("gen-000001", NOW + timedelta(minutes=1)))

    first = await runner.stream_tick()  # повторы исчерпаны
    second = await runner.stream_tick()  # Core API восстановился
    await core.aclose()

    assert [raw.external_id for raw in first] == ["gen-000001"]
    assert second == []  # источник повторно запись не отдаёт
    sent = [payload["external_id"] for payload in publisher.sent]
    assert sent == ["gen-000001", "gen-000001"]  # та же запись доставлена позже
    assert runner.stream_stats.sent == 1 and runner.stream_stats.failed == 1


@pytest.mark.anyio
async def test_stream_tick_waits_retry_after_before_retrying(
    make_settings, make_runner
):
    # Core API отказал с Retry-After: 120 — окно длиннее интервала тиков, и
    # повтор на следующем тике был бы отправкой, которую Core API просил
    # не делать. Доставка очереди ждёт истечения окна.
    publisher = StubPublisher(
        (
            DeliveryResult.EXHAUSTED,
            "HTTP 503: Retry-After 120 с превышает потолок ожидания 30 с",
            120.0,
        ),
        CREATED,
    )
    server = FakeSource()
    runner, core = make_runner(
        make_settings(MOCK_SOURCE_URL=MOCK_SOURCE),
        publisher,
        source_handler=server.handler,
    )
    await runner.stream_tick()  # первый вызов — только отметка чтения
    server.publish(source_item("gen-000001", NOW + timedelta(minutes=1)))

    await runner.stream_tick()  # повторы исчерпаны, Core API просил ждать
    window = runner._retry_after_at
    assert window is not None
    assert (window - datetime.now(UTC)).total_seconds() > 100  # окно ~120 с

    assert await runner.stream_tick() == []  # окно не истекло — доставки нет
    assert len(publisher.sent) == 1  # раньше разрешения Core API запись не шлётся

    runner._retry_after_at = datetime.now(UTC) - timedelta(seconds=1)  # окно истекло
    assert await runner.stream_tick() == []  # источник повторно запись не отдаёт
    await core.aclose()

    sent = [payload["external_id"] for payload in publisher.sent]
    assert sent == ["gen-000001", "gen-000001"]  # та же запись доставлена позже
    assert runner.stream_stats.sent == 1 and runner.stream_stats.failed == 1


@pytest.mark.anyio
async def test_stream_tick_in_retry_after_window_queues_new_records(
    make_settings, make_runner
):
    # Пока окно Retry-After не истекло, новое у источника тоже ждёт в
    # очереди: доставки не было ни разу, после окна — старые вперёд.
    publisher = StubPublisher(
        (DeliveryResult.EXHAUSTED, "HTTP 429 после 6 попыток", 60.0),
        CREATED,
    )
    server = FakeSource()
    runner, core = make_runner(
        make_settings(MOCK_SOURCE_URL=MOCK_SOURCE),
        publisher,
        source_handler=server.handler,
    )
    await runner.stream_tick()
    server.publish(source_item("gen-000001", NOW + timedelta(minutes=1)))
    await runner.stream_tick()  # отказ с Retry-After: 60
    server.publish(source_item("gen-000002", NOW + timedelta(minutes=2)))

    await runner.stream_tick()  # окно ещё открыто — только пополнение очереди
    assert [raw.external_id for raw in runner._pending] == [
        "gen-000001",
        "gen-000002",
    ]
    assert len(publisher.sent) == 1

    runner._retry_after_at = datetime.now(UTC) - timedelta(seconds=1)
    await runner.stream_tick()  # окно истекло — очередь целиком
    await core.aclose()

    sent = [payload["external_id"] for payload in publisher.sent]
    assert sent == ["gen-000001", "gen-000001", "gen-000002"]  # старые вперёд
    assert runner.stream_stats.sent == 2 and runner.stream_stats.failed == 1


@pytest.mark.anyio
async def test_stream_tick_keeps_rest_pending_until_core_api_recovers(
    make_settings, make_runner
):
    publisher = StubPublisher(
        (DeliveryResult.EXHAUSTED, "сеть: connection refused", None), CREATED
    )
    server = FakeSource()
    runner, core = make_runner(
        make_settings(MOCK_SOURCE_URL=MOCK_SOURCE),
        publisher,
        source_handler=server.handler,
    )
    await runner.stream_tick()
    for number in (1, 2, 3):
        server.publish(
            source_item(f"gen-00000{number}", NOW + timedelta(minutes=number))
        )

    raws = await runner.stream_tick()
    assert [raw.external_id for raw in raws] == [
        "gen-000001",
        "gen-000002",
        "gen-000003",
    ]
    assert len(publisher.sent) == 1  # остаток не шлётся в недоступный Core API

    assert await runner.stream_tick() == []
    await core.aclose()

    sent = [payload["external_id"] for payload in publisher.sent]
    assert sent == [
        "gen-000001",
        "gen-000001",
        "gen-000002",
        "gen-000003",
    ]  # старые вперёд
    assert runner.stream_stats.sent == 3


@pytest.mark.anyio
async def test_stream_record_rejected_by_core_api_is_not_retried(
    make_settings, make_runner
):
    publisher = StubPublisher(CREATED)
    publisher.rejected = {"gen-000001"}
    server = FakeSource()
    runner, core = make_runner(
        make_settings(MOCK_SOURCE_URL=MOCK_SOURCE),
        publisher,
        source_handler=server.handler,
    )
    await runner.stream_tick()
    server.publish(source_item("gen-000001", NOW + timedelta(minutes=1)))

    await runner.stream_tick()
    assert await runner.stream_tick() == []
    await core.aclose()

    sent = [payload["external_id"] for payload in publisher.sent]
    assert sent == ["gen-000001"]  # 4xx повтором не исправится — в очередь не входит


@pytest.mark.anyio
async def test_stream_record_survives_unexpected_error_in_tick(
    make_settings, make_runner
):
    class CrashingPublisher:
        """Первую отправку роняет неожиданной ошибкой — не результатом доставки."""

        def __init__(self) -> None:
            self.sent: list[dict] = []
            self.broken = True

        async def send(self, payload: dict):
            if self.broken:
                self.broken = False
                raise RuntimeError("внутренняя ошибка")
            self.sent.append(payload)
            return CREATED

    server = FakeSource()
    publisher = CrashingPublisher()
    runner, core = make_runner(
        make_settings(MOCK_SOURCE_URL=MOCK_SOURCE),
        publisher,
        source_handler=server.handler,
    )
    await runner.stream_tick()
    server.publish(source_item("gen-000001", NOW + timedelta(minutes=1)))

    with pytest.raises(RuntimeError):
        await runner.stream_tick()  # ошибка посреди итерации

    assert await runner.stream_tick() == []
    await core.aclose()

    sent = [payload["external_id"] for payload in publisher.sent]
    assert sent == ["gen-000001"]  # ошибка внутри итерации запись не теряет


@pytest.mark.anyio
async def test_stream_tick_falls_back_to_generator_when_server_down(
    make_settings, make_runner, caplog
):
    caplog.set_level("INFO", logger="app.runner")
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(MOCK_SOURCE_URL=MOCK_SOURCE),
        publisher,
        dump_records=[make_raw("seed-1")],
    )

    raws = await runner.stream_tick()
    await core.aclose()

    assert len(raws) == 1 and raws[0].external_id.startswith("gen-")
    assert publisher.sent[0]["external_id"] == raws[0].external_id
    assert any("подмена на mock" in m for m in caplog.messages)


@pytest.mark.anyio
async def test_stream_without_dump_logs_and_continues(
    make_settings, make_runner, caplog
):
    caplog.set_level("INFO", logger="app.runner")
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(make_settings(), publisher)  # дампа нет

    assert await runner.stream_tick() == []
    await core.aclose()

    assert publisher.sent == []
    assert any("Stream-генератор недоступен" in m for m in caplog.messages)


@pytest.mark.anyio
async def test_manual_dump_load_stays_available_in_stream_mode(
    make_settings, make_runner
):
    # ФТ-1.8: в stream планировщик отключён, ручная загрузка дампа остаётся.
    publisher = StubPublisher(CREATED)
    runner, core = make_runner(
        make_settings(MOCK_PUBLISH_MODE="stream"),
        publisher,
        dump_records=[make_raw("seed-1")],
    )

    run = await wait_run_done(runner, await runner.start_cycle())
    await core.aclose()

    assert run.status == "completed" and run.created == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("mode", "loop_name"), [("batch", "schedule_loop"), ("stream", "stream_loop")]
)
async def test_background_loop_follows_publish_mode(
    make_settings, make_runner, mode, loop_name
):
    settings = make_settings(MOCK_PUBLISH_MODE=mode)
    runner, core = make_runner(settings, StubPublisher(CREATED))

    task = _start_background(runner, settings, asyncio.Event())
    assert task.get_coro().__name__ == loop_name  # в stream планировщик не стартует
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await core.aclose()
