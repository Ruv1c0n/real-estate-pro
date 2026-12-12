"""Retry-After (RFC 9110 §10.2.3): общий разбор заголовка (app.retry)."""

from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import pytest
from app.retry import parse_retry_after

NOW = datetime(2026, 12, 12, 12, 0, 0, tzinfo=UTC)


@pytest.mark.parametrize("raw", [None, "", "   "])
def test_absent_header_is_no_pause(raw):
    assert parse_retry_after(raw, NOW) is None


@pytest.mark.parametrize("raw, seconds", [("120", 120.0), ("0", 0.0), (" 7 ", 7.0)])
def test_delay_seconds(raw, seconds):
    assert parse_retry_after(raw, NOW) == seconds


@pytest.mark.parametrize("raw", ["-5", "1.5", "nan", "soon", "5, 10"])
def test_unparseable_header_is_no_pause(raw):
    assert parse_retry_after(raw, NOW) is None


def test_http_date_is_measured_from_now():
    assert parse_retry_after("Sat, 12 Dec 2026 12:00:20 GMT", NOW) == 20.0
    assert parse_retry_after("Sat, 12 Dec 2026 12:01:00 GMT", NOW) == 60.0
    # Дата в прошлом паузы не задаёт.
    assert parse_retry_after("Sat, 12 Dec 2026 11:00:00 GMT", NOW) == 0.0


def test_http_date_without_clock_uses_now():
    raw = format_datetime(datetime.now(UTC) + timedelta(seconds=20), usegmt=True)
    assert 19 < parse_retry_after(raw) <= 20
