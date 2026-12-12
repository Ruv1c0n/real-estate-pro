"""MockAdapter (ФТ-1.1/1.2/1.8): встроенные синтетические данные вместо API.

batch — чтение дампа RawListing из файла (MOCK_DUMP_PATH); external_id
берутся из дампа и стабильны между импортами (ФТ-1.8).
stream — fetch_stream_one() возвращает одну новую запись по образцу из
дампа: уникальный external_id с префиксом gen- не пересекается с ID дампа.
Интервалы 5–30 с задаёт планировщик (app.runner), не адаптер.

Дамп обязателен (ТЗ 3.4: ≥500 объектов, ≥5 стран, ≥10 городов) и работает
без внешних зависимостей — это встроенные моки, доступные и без профиля
`mock` (ТЗ 4.6). Страна, город и валюта записей — из справочника Core API:
нормализация сверяет их, а пересчёт цены делает по курсу (ФТ-1.3).
"""

import json
import random
import uuid
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from app.adapters.base import AdapterError, ListingAdapter
from app.schemas import RawListing

_CENT = Decimal("0.01")
_FALLBACK_URL = "http://mock.example/listing"


def _decimal(raw: object) -> Decimal | None:
    if raw is None or str(raw).strip() == "":
        return None
    return Decimal(str(raw))


def _vary(template: RawListing, external_id: str, rng: random.Random) -> RawListing:
    """Новая запись по образцу: место и тип сделки те же, цена и площадь
    отличаются на величину в пределах ±20 %."""
    price = _decimal(template.price)
    if price is not None:
        price = (price * Decimal(str(round(rng.uniform(0.85, 1.2), 2)))).quantize(
            _CENT, rounding=ROUND_HALF_UP
        )
    area = _decimal(template.area_m2)
    if area is not None:
        area = (area * Decimal(str(round(rng.uniform(0.9, 1.1), 2)))).quantize(
            _CENT, rounding=ROUND_HALF_UP
        )
    base, _, _old_id = (template.url or "").rpartition("/")
    return template.model_copy(
        update={
            "source": "mock",
            "external_id": external_id,
            "url": f"{base or _FALLBACK_URL}/{external_id}",
            "price": price if price is not None and price > 0 else template.price,
            "area_m2": area if area is not None and area > 0 else template.area_m2,
            "published_at": datetime.now(UTC).isoformat(timespec="seconds"),
        }
    )


class MockAdapter(ListingAdapter):
    code = "mock"

    def __init__(
        self,
        dump_path: str | Path,
        rng: random.Random | None = None,
    ) -> None:
        self._dump_path = Path(dump_path)
        self._rng = rng or random.Random()

    async def fetch(self) -> list[RawListing]:
        """Весь дамп (batch); ID стабильны, записи — RawListing."""
        return await self._read_dump()

    async def fetch_stream_one(self) -> RawListing:
        """Одна новая запись (ФТ-1.8) по образцу из дампа: external_id с
        префиксом gen- уникален и не пересекается с ID дампа (seed-)."""
        templates = await self._read_dump()
        known = {raw.external_id for raw in templates}
        external_id = f"gen-{uuid.uuid4().hex[:12]}"
        while external_id in known:
            external_id = f"gen-{uuid.uuid4().hex[:12]}"
        return _vary(self._rng.choice(templates), external_id, self._rng)

    async def _read_dump(self) -> list[RawListing]:
        try:
            text = self._dump_path.read_text(encoding="utf-8")
        except OSError as exc:
            raise AdapterError(f"дамп недоступен ({self._dump_path}): {exc}") from exc
        try:
            data = json.loads(text)
        except ValueError as exc:
            raise AdapterError(f"дамп повреждён: {exc}") from exc
        if not isinstance(data, list):
            raise AdapterError("дамп должен быть JSON-массивом")
        try:
            return [RawListing.model_validate(item) for item in data]
        except ValueError as exc:  # ValidationError наследует ValueError
            raise AdapterError(
                f"запись дампа не соответствует RawListing: {exc}"
            ) from exc
