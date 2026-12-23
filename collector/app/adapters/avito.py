"""AvitoApiAdapter (ФТ-1.1): HTTP-источник объявлений → RawListing.

Схема ответа источника — contracts.md §4 (Avito-подобный JSON). Её же
поддерживает mock-avito (профиль `mock`), поэтому для него меняется только
базовый адрес; реальный метод API Авито приводится к ней после фиксации
(ТЗ 1.4, 4.6):

    GET {base_url}/search/listings?page=N&size=K
    Authorization: Bearer <token>   (только реальный источник)
    → 200 {"items": [...], "total": int, "page": int, "size": int}

    item: {
      "id": str, "deal_type": "rent"|"sale", "title": str,
      "price": int|float, "currency": str, "country": str,
      "city": str, "address": str|null, "rooms": int,
      "area": float, "floor": int, "description": str,
      "images": [str], "published_at": str, "url": str,
      "seller": {...}   # поле источника, в RawListing не входит
    }

Пагинация скрыта: fetch() обходит страницы сам. Записи без id или с
недопустимыми полями пропускаются с причиной в логе (ФТ-1.3). Отказ API,
таймаут и блокировка — AdapterError: раннер применяет fallback (ФТ-1.2).
"""

import logging
from datetime import UTC, datetime
from typing import Literal

import httpx
from pydantic import ValidationError

from app.adapters.base import AdapterError, ListingAdapter, SourceConfigError
from app.errors import error_text
from app.rate_limit import AsyncTokenBucketRateLimiter
from app.schemas import RawListing

logger = logging.getLogger(__name__)

SourceCode = Literal["avito", "mock"]
_MAX_PAGE_SIZE = 100  # лимит источника (contracts.md §4: size 1–100)


def published_moment(raw: str | None) -> datetime | None:
    """Момент публикации записи источника в UTC или None."""
    if raw is None or not raw.strip():
        return None
    try:
        moment = datetime.fromisoformat(raw.strip())
    except ValueError:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC)


def _reason(exc: Exception) -> str:
    """Причина пропуска одной строкой: ошибки полей — «поле: сообщение»."""
    if isinstance(exc, ValidationError):
        return "; ".join(
            f"{'.'.join(map(str, error['loc']))}: {error['msg']}"
            for error in exc.errors()
        )
    return str(exc)


class AvitoApiAdapter(ListingAdapter):
    def __init__(
        self,
        base_url: str,
        token: str | None,
        client: httpx.AsyncClient,
        page_size: int = 50,
        max_pages: int = 20,
        *,
        source: SourceCode = "avito",
        rate_limiter: AsyncTokenBucketRateLimiter | None = None,
    ) -> None:
        if not base_url:
            raise SourceConfigError("не задан адрес источника")
        if source == "avito" and not token:
            # Реальному API нужны реквизиты (ФТ-1.2): без них — переход на mock.
            raise SourceConfigError("SOURCE_API_URL/SOURCE_API_TOKEN не заданы")
        if not 1 <= page_size <= _MAX_PAGE_SIZE:
            raise ValueError(f"page_size должен быть в диапазоне 1..{_MAX_PAGE_SIZE}")
        self.code = source
        self._base_url = base_url.rstrip("/")
        self._token = token if source == "avito" else None
        self._client = client
        self._page_size = page_size
        self._max_pages = max_pages
        self._limiter = rate_limiter
        # Отметка stream-режима: самое свежее, что уже видели на источнике.
        self._watermark: datetime | None = None
        self._at_watermark: set[str] = set()

    async def fetch(self) -> list[RawListing]:
        """Все доступные записи источника; пагинация скрыта (ФТ-1.1)."""
        result: list[RawListing] = []
        for page in range(1, self._max_pages + 1):
            items, total = await self._get_page(page)
            result.extend(raw for _moment, raw in self._stamp(items, page))
            if len(items) < self._page_size or (
                total is not None and page * self._page_size >= total
            ):
                return result
        logger.warning(
            "Источник %s отдаёт больше %d страниц — остаток не прочитан",
            self.code,
            self._max_pages,
        )
        return result

    async def fetch_new(self) -> list[RawListing]:
        """Записи, опубликованные источником с прошлого вызова, старые вперёд.

        Stream-режим (ФТ-1.8) для источника, который публикует новое сам:
        свежие записи он отдаёт первыми, поэтому «новое» — опубликованное
        позже отметки прошлого вызова. Первый вызов только ставит отметку:
        накопленный набор загружается batch-циклом, а не потоком.

        Граница обхода — отметка (при первом вызове — самое свежее первой
        страницы). Следующая страница запрашивается, пока страница не
        окажется целиком старше границы: записи, опубликованные в один
        момент с границей, могут продолжаться на следующей странице, поэтому
        равенство обход не останавливает. Так отметка знает все записи
        своего момента, а новая запись с тем же временем не теряется.

        Состояние адаптера меняется только после успешного обхода: найденные
        записи копятся во временных наборах, поэтому отказ очередной страницы
        не помечает их обработанными — повторный вызов найдёт их снова.
        """
        fresh: list[tuple[datetime, RawListing]] = []
        top: datetime | None = None
        at_top: set[str] = set()
        new_at_watermark: set[str] = set()
        boundary = self._watermark
        for page in range(1, self._max_pages + 1):
            items, _total = await self._get_page(page)
            stamped = self._stamp(items, page)
            for moment, raw in stamped:
                if moment is None:
                    continue  # без времени публикации запись не упорядочить
                if top is None or moment > top:
                    top, at_top = moment, {raw.external_id}
                elif moment == top:
                    at_top.add(raw.external_id)
                if self._watermark is None:
                    continue
                if moment > self._watermark:
                    fresh.append((moment, raw))
                elif (
                    moment == self._watermark
                    and raw.external_id not in self._at_watermark
                    and raw.external_id not in new_at_watermark
                ):
                    # Опубликовано в ту же секунду, что и отметка, но позже неё.
                    fresh.append((moment, raw))
                    new_at_watermark.add(raw.external_id)
            if len(items) < self._page_size:
                break  # последняя страница источника
            if boundary is None:
                boundary = top  # первый вызов — только ставим отметку
            oldest = stamped[-1][0] if stamped else None
            if boundary is None or (oldest is not None and oldest < boundary):
                break
        if top is not None and (self._watermark is None or top > self._watermark):
            # Отметка идёт только вперёд: после сброса источника его «старый»
            # набор не считается новым. Найденные записи прежнего момента
            # не переносятся — теперь они строго старше отметки и в будущие
            # обходы не попадут.
            self._watermark, self._at_watermark = top, at_top
        elif top == self._watermark:
            # at_top покрывает весь момент отметки, включая записи из
            # new_at_watermark, — отдельного слияния не нужно.
            self._at_watermark |= at_top
        fresh.reverse()  # источник отдаёт свежие первыми — старые вперёд
        return [raw for _moment, raw in fresh]

    async def _get_page(self, page: int) -> tuple[list, int | None]:
        """Страница ответа источника: элементы items и заявленный total."""
        if self._limiter is not None:
            await self._limiter.acquire()  # ограничение частоты (ТЗ 1.4)
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else None
        try:
            response = await self._client.get(
                f"{self._base_url}/search/listings",
                params={"page": page, "size": self._page_size},
                headers=headers,
            )
            response.raise_for_status()
            body = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise AdapterError(f"источник недоступен: {error_text(exc)}") from exc
        items = body.get("items") if isinstance(body, dict) else None
        if not isinstance(items, list):
            raise AdapterError("неожиданный формат ответа: нет массива items")
        total = body.get("total")
        return items, total if isinstance(total, int) and total >= 0 else None

    def _stamp(
        self, items: list, page: int
    ) -> list[tuple[datetime | None, RawListing]]:
        """Элементы страницы → (момент публикации, RawListing); некорректные
        записи пропускаются с причиной в логе (ФТ-1.3)."""
        stamped: list[tuple[datetime | None, RawListing]] = []
        for position, item in enumerate(items, start=1):
            try:
                raw = self._to_raw(item)
            except (KeyError, TypeError, ValidationError) as exc:
                logger.warning(
                    "Запись источника %s пропущена (страница %d, позиция %d): %s",
                    self.code,
                    page,
                    position,
                    _reason(exc),
                )
                continue
            stamped.append((published_moment(raw.published_at), raw))
        return stamped

    def _to_raw(self, item: object) -> RawListing:
        if not isinstance(item, dict):
            raise TypeError(f"запись — не объект, а {type(item).__name__}")
        external_id = item.get("id")
        if external_id is None or isinstance(external_id, dict | list):
            raise KeyError("id")
        return RawListing(
            source=self.code,
            external_id=str(external_id),
            deal_type=item.get("deal_type"),
            country=item.get("country"),
            city=item.get("city"),
            rooms=item.get("rooms"),
            area_m2=item.get("area"),
            price=item.get("price"),
            currency=item.get("currency"),
            url=item.get("url"),
            title=item.get("title"),
            address=item.get("address"),
            description=item.get("description"),
            floor=item.get("floor"),
            photos=item.get("images"),
            published_at=item.get("published_at"),
        )
