"""POST /collect/run и статусы: 202/409/403/404, X-Admin-Key fail-closed
(ФТ-1.4, НФТ-3, НФТ-1) и сквозной прогон конвейера через приложение."""

import asyncio
import time
from pathlib import Path

import httpx
import pytest
from app.main import app as collector_app
from conftest import (
    DUMP_PATH,
    FakeCoreApi,
    FakeRedis,
    make_raw,
    wait_run_done,
    write_dump,
)


@pytest.mark.anyio
async def test_collect_run_requires_admin_key(wired_app, make_settings, fake_redis):
    settings = make_settings(ADMIN_KEY="secret")
    write_dump(Path(settings.mock_dump_path), [make_raw("seed-1")])
    gate = asyncio.Event()

    async def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path == "/api/v1/listings":
            await gate.wait()  # держим цикл активным для проверки 409
            return httpx.Response(201, json={"id": 1, "created": True})
        return httpx.Response(404, json={"error": "not_found", "message": "нет"})

    client = wired_app(settings, handler, fake_redis)

    # ключ задан, заголовка нет — доступ запрещён (fail-closed, НФТ-1)
    response = await client.post("/collect/run")
    assert response.status_code == 403
    body = response.json()
    assert body["error"] == "forbidden"
    assert "X-Admin-Key" in body["message"]

    response = await client.post("/collect/run", headers={"X-Admin-Key": "wrong"})
    assert response.status_code == 403

    response = await client.post("/collect/run", headers={"X-Admin-Key": "secret"})
    assert response.status_code == 202
    run_id = response.json()["run_id"]

    # активный запуск — 409 (ФТ-1.4)
    response = await client.post("/collect/run", headers={"X-Admin-Key": "secret"})
    assert response.status_code == 409
    assert response.json()["error"] == "run_in_progress"

    # статус читается с тем же ключом (НФТ-3)
    response = await client.get(
        f"/collect/runs/{run_id}", headers={"X-Admin-Key": "secret"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "running"

    gate.set()
    runner = collector_app.state.runner
    deadline = time.monotonic() + 3
    while runner.run_info(run_id).status == "running" and time.monotonic() < deadline:
        await asyncio.sleep(0.01)

    response = await client.get(
        f"/collect/runs/{run_id}", headers={"X-Admin-Key": "secret"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["created"] == 1

    response = await client.get(
        "/collect/runs/unknown", headers={"X-Admin-Key": "secret"}
    )
    assert response.status_code == 404


@pytest.mark.anyio
async def test_collect_run_fail_closed_without_key(wired_app, make_settings):
    settings = make_settings(ADMIN_KEY="")  # пустой ключ — маршруты закрыты (404)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(201, json={"id": 1, "created": True})

    client = wired_app(settings, handler)
    response = await client.post("/collect/run")
    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "not_found"
    assert "disabled" in body["message"]


@pytest.mark.anyio
async def test_run_status_requires_admin_key(wired_app, make_settings):
    settings = make_settings(ADMIN_KEY="secret")
    write_dump(Path(settings.mock_dump_path), [make_raw("seed-1")])
    client = wired_app(
        settings, lambda _request: httpx.Response(201, json={"id": 1, "created": True})
    )
    headers = {"X-Admin-Key": "secret"}

    run_id = (await client.post("/collect/run", headers=headers)).json()["run_id"]

    # Статус читается с тем же ключом (НФТ-3): без ключа и с чужим — отказ.
    assert (await client.get(f"/collect/runs/{run_id}")).status_code == 403
    wrong = {"X-Admin-Key": "nope"}
    assert (
        await client.get(f"/collect/runs/{run_id}", headers=wrong)
    ).status_code == 403

    response = await client.get(f"/collect/runs/{run_id}", headers=headers)
    assert response.status_code == 200
    await wait_run_done(collector_app.state.runner, run_id)


@pytest.mark.anyio
@pytest.mark.parametrize("publish_mode", ["batch", "stream"])
async def test_collect_run_delivers_builtin_dump_end_to_end(
    wired_app, make_settings, publish_mode
):
    # Сквозной прогон через приложение: настоящий конвейер (runner, нормализация,
    # дедуп, доставка) и встроенный дамп — против мини-Core API. Ручная загрузка
    # набора доступна в обоих режимах (ФТ-1.8).
    core = FakeCoreApi()
    settings = make_settings(
        ADMIN_KEY="secret",
        MOCK_DUMP_PATH=str(DUMP_PATH),
        MOCK_PUBLISH_MODE=publish_mode,
    )
    client = wired_app(settings, core.handler, FakeRedis())
    headers = {"X-Admin-Key": "secret"}

    response = await client.post("/collect/run", headers=headers)
    assert response.status_code == 202
    run_id = response.json()["run_id"]

    run = await wait_run_done(collector_app.state.runner, run_id, timeout=10.0)
    response = await client.get(f"/collect/runs/{run_id}", headers=headers)

    assert response.status_code == 200
    assert response.json()["status"] == "completed"  # 202 → run_id → completed
    assert (run.fetched, run.created, run.failed_delivery) == (550, 550, 0)
    assert run.fallback_used is False
    assert len(core.listings) == 550
    assert {body["source"] for body in core.posts} == {"mock"}

    # Повторный запуск без дублей: всё отсечено дедупом, до Core API ничего не дошло.
    run_id = (await client.post("/collect/run", headers=headers)).json()["run_id"]
    second = await wait_run_done(collector_app.state.runner, run_id, timeout=10.0)

    assert (second.created, second.skipped_dedup, second.duplicates) == (0, 550, 0)
    assert len(core.posts) == 550
