from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.listing_filters import ListingFilters
from app.listing_models import ListingCreate, ListingFields


class StoredListing(ListingFields):
    """Сохранённое объявление с полями, назначенными Core API."""

    id: int
    created_at: datetime


@dataclass(frozen=True)
class CreateListingResult:
    listing: StoredListing
    created: bool


@dataclass(frozen=True)
class ListingSearchResult:
    items: list[StoredListing]
    total: int


class UnknownListingReferenceError(ValueError):
    """Значение из объявления отсутствует в справочниках Core API."""


class ListingPriceMismatchError(ValueError):
    """Цена в USD расходится с курсом из справочника."""


class ListingStore(Protocol):
    async def create_or_get(
        self,
        listing: ListingCreate,
    ) -> CreateListingResult:
        """Создать объявление или вернуть существующее.

        Уникальность определяется парой (source, external_id).

        Для нового объявления price_usd проверяется по курсу из
        core.currencies. Цена умножается на rate_to_usd и округляется
        до целого USD по правилу ROUND_HALF_UP. При расхождении
        возбуждается ListingPriceMismatchError.

        Объявление, фотографии и событие listing_new в outbox
        сохраняются атомарно.

        Для дубля возвращается исходная запись с created=False
        без повторной проверки цены и без создания события.

        Одновременные вызовы с одинаковым ключом должны создавать
        только одно объявление и одно событие listing_new.
        """
        ...

    async def get(self, listing_id: int) -> StoredListing | None:
        """Вернуть объявление по ID или None, если оно отсутствует."""
        ...

    async def search(self, filters: ListingFilters) -> ListingSearchResult:
        """Отфильтровать объявления и вернуть запрошенную страницу.

        total считается после фильтрации, до пагинации.
        При равных значениях поля сортировки порядок определяется
        по id в том же направлении.
        """
        ...

    async def has_pending_cache_invalidation(self) -> bool: ...
