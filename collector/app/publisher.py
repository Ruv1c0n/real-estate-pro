"""Доставка объявлений в Core API (ФТ-1.6, contracts.md §1).

Начальная попытка и до N повторов при сетевой ошибке, 429 и 5xx —
экспоненциальная задержка 1–30 с с учётом Retry-After (число секунд или
HTTP-дата, app.retry). Пауза дольше 30 с не сокращается: попытка
завершается исходной ошибкой, а её Retry-After возвращается вызывающему —
повторный вызов до истечения этой паузы стал бы отправкой, которую Core
API просил не делать. Остальные 4xx не повторяются (ошибка полей
не исправится повтором). После исчерпания попыток запись остаётся
непомеченной в дедупе — повторный запуск сбора обработает её снова;
внешний ID при повторе не меняется.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from enum import Enum

import httpx

from app.errors import error_text
from app.retry import parse_retry_after

logger = logging.getLogger(__name__)

_RETRY_CAP_SECONDS = 30.0


class DeliveryResult(Enum):
    CREATED = "created"  # 201 — сохранено, outbox-задание создано
    DUPLICATE = "duplicate"  # 200 — дубль по (source, external_id)
    VALIDATION_ERROR = "validation_error"  # прочий 4xx — не повторяется
    EXHAUSTED = "exhausted"  # попытки кончились; доступна для повторного запуска


class CoreApiPublisher:
    def __init__(
        self,
        client: httpx.AsyncClient,
        base_url: str,
        max_retries: int = 5,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._max_retries = max_retries
        self._sleep = sleep

    async def send(
        self, payload: dict
    ) -> tuple[DeliveryResult, str | None, float | None]:
        """Отправляет объявление; возвращает (результат, причина, Retry-After).

        Retry-After — пауза в секундах из последнего ответа 429/5xx; None,
        если её не было. В исчерпанных попытках она задаёт, когда вызывающему
        можно снова обращаться к Core API.
        """
        for attempt in range(self._max_retries + 1):
            try:
                response = await self._client.post(
                    f"{self._base_url}/api/v1/listings", json=payload
                )
            except httpx.RequestError as exc:
                if attempt == self._max_retries:
                    return DeliveryResult.EXHAUSTED, f"сеть: {error_text(exc)}", None
                await self._sleep(self._backoff(attempt))
                continue

            if response.status_code in (200, 201):
                result = (
                    DeliveryResult.CREATED
                    if response.status_code == 201
                    else DeliveryResult.DUPLICATE
                )
                return result, None, None

            if response.status_code == 429 or response.status_code >= 500:
                retry_after = parse_retry_after(response.headers.get("Retry-After"))
                if attempt == self._max_retries:
                    attempts = self._max_retries + 1
                    return (
                        DeliveryResult.EXHAUSTED,
                        f"HTTP {response.status_code} после {attempts} попыток",
                        retry_after,
                    )
                if retry_after is not None and retry_after > _RETRY_CAP_SECONDS:
                    # Ждать дольше потолка повтор не может (ФТ-1.6), а сократить
                    # паузу — пойти против Core API.
                    reason = (
                        f"HTTP {response.status_code}: Retry-After {retry_after:g} с "
                        f"превышает потолок ожидания {_RETRY_CAP_SECONDS:g} с"
                    )
                    return DeliveryResult.EXHAUSTED, reason, retry_after
                await self._sleep(self._delay_for(attempt, retry_after))
                continue

            # Прочие 4xx: повтор бессмыслен, хэш не помечается.
            return DeliveryResult.VALIDATION_ERROR, _error_message(response), None
        return DeliveryResult.EXHAUSTED, "попытки исчерпаны", None  # недостижимо

    def _backoff(self, attempt: int) -> float:
        """1, 2, 4, 8… с с потолком 30 с (ФТ-1.6: задержки 1–30 с)."""
        return min(_RETRY_CAP_SECONDS, 2.0**attempt)

    def _delay_for(self, attempt: int, retry_after: float | None) -> float:
        """Экспоненциальная задержка или Retry-After, если он дольше."""
        delay = self._backoff(attempt)
        return delay if retry_after is None else max(delay, retry_after)


def _error_message(response: httpx.Response) -> str:
    """HTTP-статус и поля ошибки из тела, если тело — объект contracts.md §1
    ({error, message}); для любого другого тела — один статус."""
    try:
        body = response.json()
    except ValueError:
        return f"HTTP {response.status_code}"
    if not isinstance(body, dict):
        return f"HTTP {response.status_code}"
    details = [
        str(body.get(field)) for field in ("error", "message") if body.get(field)
    ]
    return ": ".join([f"HTTP {response.status_code}", *details])
