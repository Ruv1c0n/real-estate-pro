"""Общий интерфейс адаптеров источников (ФТ-1.1): fetch() → list[RawListing].

Адаптер скрывает пагинацию источника и особенности его API; наружу —
только RawListing. Схема ответа внешнего API — contracts.md §4, состав
RawListing — §3.
"""

from abc import ABC, abstractmethod

from app.schemas import RawListing


class AdapterError(RuntimeError):
    """Источник недоступен или вернул неожиданные данные."""


class SourceConfigError(AdapterError):
    """Реквизиты источника не заданы (ФТ-1.2) — повод перейти на mock."""


class ListingAdapter(ABC):
    """Адаптер одного источника объявлений."""

    code: str  # код источника (справочник Core API; для mock — "mock")

    @abstractmethod
    async def fetch(self) -> list[RawListing]:
        """Пакет исходных записей; параллельные циклы не допускаются (ФТ-1.4)."""

    async def fetch_new(self) -> list[RawListing]:
        """Stream-режим (ФТ-1.8): записи, появившиеся на источнике с прошлого
        вызова. Необязателен — источник без потоковой выдачи его не реализует;
        вместо этого новые записи генерирует встроенный mock."""
        raise NotImplementedError
