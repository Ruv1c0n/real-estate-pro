"""Retry-After (RFC 9110 §10.2.3): разбор заголовка — общий для клиента
Core API (app.core_client) и доставки объявлений (app.publisher).

Заголовок приходит в одном из двух видов: число секунд («120») или
HTTP-дата («Wed, 21 Oct 2015 07:28:00 GMT»). Дата в прошлом паузы не
задаёт (0). Потолок ожидания — задача вызывающего.
"""

from datetime import UTC, datetime
from email.utils import parsedate_to_datetime


def parse_retry_after(raw: str | None, now: datetime | None = None) -> float | None:
    """Пауза в секундах; None — заголовка нет или он не разобран."""
    if raw is None:
        return None
    text = raw.strip()
    if not text:
        return None
    if text.isdecimal():  # delay-seconds — неотрицательное целое
        return float(text)
    try:
        moment = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    now = now or datetime.now(UTC)
    return max(0.0, (moment - now).total_seconds())
