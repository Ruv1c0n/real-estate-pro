"""Stream-режим: новые объявления каждые 5–30 с с уникальными ID.

Порядок тестов важен: этот файл перезагружает app.main с
MOCK_PUBLISH_MODE=stream, поэтому идёт последним (после test_app и test_chaos).
"""

import importlib
import random
import time
from datetime import UTC, datetime, timedelta

import app.generator as generator_mod
import app.main as main_mod
import pytest
from app.state import state as st
from fastapi.testclient import TestClient

# Модульный TestClient здесь не нужен: fixture stream_app создаёт свой
# клиент на перезагруженном app (TestClient(reloaded.app)).


@pytest.fixture(scope="module", autouse=True)
def stream_app():
    # Перезагружаем модуль в stream-режиме с ускоренным интервалом публикации.
    import os

    from app.state import state as st

    os.environ["MOCK_PUBLISH_MODE"] = "stream"
    os.environ["MOCK_STREAM_MIN_SEC"] = "0.01"
    os.environ["MOCK_STREAM_MAX_SEC"] = "0.03"
    reloaded = importlib.reload(main_mod)
    st["mode"] = "stream"  # mode живёт в state-словаре, reload его не меняет
    with TestClient(reloaded.app) as c:  # контекст запускает фоновую публикацию
        yield c
    st["mode"] = "batch"
    os.environ["MOCK_PUBLISH_MODE"] = "batch"
    os.environ.pop("MOCK_STREAM_MIN_SEC", None)
    os.environ.pop("MOCK_STREAM_MAX_SEC", None)


def test_mode_is_stream(stream_app):
    body = stream_app.get("/health").json()
    assert body["mode"] == "stream"


def test_new_items_appear(stream_app):
    before = stream_app.get("/health").json()["total"]
    time.sleep(0.3)  # при интервале 0.01–0.03 с должно прийти ~10–30 новых
    after = stream_app.get("/health").json()["total"]
    assert after > before


def test_fresh_item_sorts_first(stream_app):
    # У gen-объявления published_at = момент публикации — оно самое свежее,
    # значит в сортировке published_at desc встаёт первым.
    stream_app.get("/search/listings", params={"size": 1})
    time.sleep(0.1)
    top = stream_app.get("/search/listings", params={"size": 1}).json()["items"][0]
    assert top["id"].startswith("gen-")


def test_stream_ids_unique_and_valid(stream_app):
    page = stream_app.get("/search/listings", params={"size": 100, "page": 1}).json()
    ids = [it["id"] for it in page["items"] if it["id"].startswith("gen-")]
    assert ids and len(ids) == len(set(ids))
    assert all(i["url"].endswith(i["id"]) for i in page["items"])


def test_stream_item_reusable_generator(stream_app):
    rng = __import__("random").Random(1)
    a = generator_mod.generate_stream_item(1, rng)
    b = generator_mod.generate_stream_item(2, rng)
    assert a["id"] == "gen-000001" and b["id"] == "gen-000002"
    assert a["id"] != b["id"]


def test_published_at_preserves_instant():
    # Ревью #62: приведение к местному времени не смещает момент публикации —
    # 12:00+00:00 для места +05:00 это 17:00+05:00, а не 12:00+05:00 (07:00 UTC).
    rng = random.Random(1)
    before = datetime.now(UTC)
    item = generator_mod.generate_stream_item(1, rng)
    after = datetime.now(UTC)
    dt = datetime.fromisoformat(item["published_at"])
    assert dt.utcoffset() is not None
    assert before - timedelta(seconds=1) <= dt <= after + timedelta(seconds=1)


def test_reset_preserves_stream_counter(stream_app):
    # Ревью #62: /admin/reset не сбрасывает счётчик gen-ID — после reset
    # новые объявления не переиспользуют external_id, ушедшие в core-api
    # (дедуп по паре (source, external_id) молча отбросил бы переиздание).
    st["mode"] = "batch"  # фоновый loop не публикует; локс исключает гонку
    try:
        with main_mod.items_lock:
            seq_before = main_mod.stream_seq
            assert seq_before > 0  # предыдущие тесты уже публиковали
            main_mod.reset_items(42)
            assert main_mod.stream_seq == seq_before
            item = main_mod._publish_one()
            assert int(item["id"].rsplit("-", 1)[1]) > seq_before
            assert main_mod.stream_seq == seq_before + 1
    finally:
        st["mode"] = "stream"


def test_stream_counter_persisted(tmp_path, monkeypatch):
    # Ревью #62: рестарт продолжает счётчик из файла состояния (volume /data).
    # Фоновая публикация пишет тот же файл — на Windows чтение в момент
    # записи даёт sharing violation, поэтому режим глушим в batch.
    st["mode"] = "batch"
    try:
        monkeypatch.setenv("MOCK_STATE_DIR", str(tmp_path))
        main_mod._save_stream_seq(12345)
        assert main_mod._load_stream_seq() == 12345
    finally:
        st["mode"] = "stream"


def test_stream_counter_missing_or_corrupt(tmp_path, monkeypatch):
    # Нет файла или мусор в нём — счётчик начинается с 0, без исключения.
    st["mode"] = "batch"
    try:
        monkeypatch.setenv("MOCK_STATE_DIR", str(tmp_path))
        assert main_mod._load_stream_seq() == 0
        (tmp_path / "stream_seq").write_text("garbage")
        assert main_mod._load_stream_seq() == 0
    finally:
        st["mode"] = "stream"


def test_stream_counter_save_best_effort(tmp_path, monkeypatch):
    # Локальный запуск без каталога состояния — персистентности нет,
    # ошибки записи молча пропускаются.
    st["mode"] = "batch"
    try:
        monkeypatch.setenv("MOCK_STATE_DIR", str(tmp_path / "absent"))
        main_mod._save_stream_seq(5)
        assert main_mod._load_stream_seq() == 0
    finally:
        st["mode"] = "stream"
