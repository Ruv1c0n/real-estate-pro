"""Детерминированный генератор синтетических объявлений для mock-avito.

Требования ТЗ 3.4: >=500 объектов, >=5 стран, >=10 городов.
Страны/города/валюты синхронизированы со справочником core-api
(0001_core_schema, ФТ-2.4 реализован): BY/RU/PL/KZ/GE, 10 городов,
валюты стран из core.currencies. Нарушение справочника = 422 на часть
набора при Collector → Core API (ТЗ 3.7); сетевая сверка — интеграционный
тест test_dicts_sync.py.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone

# Страна: (код ISO alpha-2, валюта, смещение UTC для published_at, города).
# Смещения — зимние; данные синтетические, точность таймзон не требуется.
# Состав справочника core-api (миграция 0001_core_schema, ФТ-2.4/3.7):
# страны BY/RU/PL/KZ/GE, канонические латинские города внутри страны.
COUNTRIES: list[dict] = [
    {
        "code": "BY",
        "currency": "BYN",
        "offset": "+03:00",
        "cities": ["Minsk", "Brest"],
    },
    {
        "code": "RU",
        "currency": "RUB",
        "offset": "+03:00",
        "cities": ["Moscow", "Saint Petersburg"],
    },
    {
        "code": "PL",
        "currency": "PLN",
        "offset": "+01:00",
        "cities": ["Warsaw", "Krakow"],
    },
    {
        "code": "GE",
        "currency": "GEL",
        "offset": "+04:00",
        "cities": ["Tbilisi", "Batumi"],
    },
    {
        "code": "KZ",
        "currency": "KZT",
        "offset": "+05:00",
        "cities": ["Almaty", "Astana"],
    },
]

# Диапазоны цен (rent, sale) в валюте страны и шаг округления.
# Валюты — из core.currencies (ТЗ 3.2); диапазоны синтетические,
# приближены к BYN/RUB/PLN/KZT по соотношению к USD.
PRICE_RANGES: dict[str, tuple[tuple[int, int], tuple[int, int], int]] = {
    "BYN": ((400, 1500), (45_000, 150_000), 10),
    "RUB": ((25_000, 120_000), (3_500_000, 25_000_000), 1000),
    "PLN": ((1800, 4500), (350_000, 900_000), 50),
    "GEL": ((900, 3000), (120_000, 450_000), 10),
    "KZT": ((150_000, 500_000), (15_000_000, 60_000_000), 50_000),
}

STREETS = [
    "Притыцкого",
    "Независимости",
    "Советская",
    "Пушкина",
    "Ленина",
    "Гагарина",
    "Космонавтов",
    "Мира",
    "Зелёная",
    "Садовая",
]

# Локальное написание города для address (city в данных — каноническое
# латинское; кириллица совпадает с алиасами справочника core-api).
CITY_LOCAL = {
    "Minsk": "Минск",
    "Brest": "Брест",
    "Moscow": "Москва",
    "Saint Petersburg": "Санкт-Петербург",
    "Warsaw": "Варшава",
    "Krakow": "Краков",
    "Tbilisi": "Тбилиси",
    "Batumi": "Батуми",
    "Almaty": "Алматы",
    "Astana": "Астана",
}

SELLERS = ["Иван", "Мария", "Алексей", "Ольга", "Дмитрий", "Анна", "Сергей", "Елена"]

DESCRIPTION_PARTS = [
    "Светлая квартира после ремонта",
    "Развитая инфраструктура рядом",
    "Тихий район, зелёный двор",
    "Удобная транспортная развязка",
    "Балкон с видом на парк",
    "Новая сантехника и мебель",
    "Рядом школа и детский сад",
    "Свободна сразу",
]

# Обёртки описания: иногда с HTML-фрагментами — для проверки очистки у адаптера.
HTML_WRAPS = ["<b>{}</b>", "<i>{}</i>", '<span style="color:red">{}</span>', "{}"]


@dataclass(frozen=True)
class Place:
    country: str
    city: str
    currency: str
    offset: str


# Кэш tzinfo по строке оффсета: строки оффсетов повторяются по странам.
_TZ_CACHE: dict[str, timezone] = {}


def _tz_from_offset(offset: str) -> timezone:
    """timezone из строкового оффсета («+05:00») — для приведения published_at
    к местному времени места без смещения самого момента публикации."""
    tz = _TZ_CACHE.get(offset)
    if tz is None:
        sign = -1 if offset.startswith("-") else 1
        hours, minutes = map(int, offset[1:].split(":"))
        tz = _TZ_CACHE[offset] = timezone(
            sign * timedelta(hours=hours, minutes=minutes)
        )
    return tz


def _place(rng: random.Random) -> Place:
    c = rng.choice(COUNTRIES)
    return Place(c["code"], rng.choice(c["cities"]), c["currency"], c["offset"])


def _make_item(
    rng: random.Random,
    seq: int,
    now: datetime,
    prefix: str = "seed",
    fresh: bool = False,
) -> dict:
    place = _place(rng)
    deal_type = rng.choice(["rent", "sale"])

    rooms = rng.choices([0, 1, 2, 3, 4], weights=[1, 3, 3, 2, 1])[0]
    area = round(rng.uniform(18, 120), 1)
    floor = rng.randint(1, 9)
    floors = rng.randint(floor, 12)

    rent, sale, step = PRICE_RANGES[place.currency]
    low, high = rent if deal_type == "rent" else sale
    price = rng.randrange(low, high, step)

    parts = rng.sample(DESCRIPTION_PARTS, rng.randint(2, 4))
    wrap = rng.choice(HTML_WRAPS)
    description = wrap.format(", ".join(parts))

    # fresh — «только что опубликовано» (stream-режим); иначе разброс за 90 дней.
    published = (
        now if fresh else now - timedelta(seconds=rng.uniform(0, 90 * 24 * 3600))
    )

    return {
        "id": f"{prefix}-{seq:06d}",
        "deal_type": deal_type,
        "title": (
            f"Студия, {area} м², {floor}/{floors} эт."
            if rooms == 0
            else f"{rooms}-к квартира, {area} м², {floor}/{floors} эт."
        ),
        "price": price,
        "currency": place.currency,
        "country": place.country,
        "city": place.city,
        "address": f"{CITY_LOCAL[place.city]}, ул. {rng.choice(STREETS)}, {rng.randint(1, 99)}",
        "rooms": rooms,
        "area": area,
        "floor": floor,
        "description": description,
        "images": [
            f"http://mock-avito:8002/img/{prefix}-{seq:06d}_{k}.jpg"
            for k in range(1, rng.randint(1, 3) + 1)
        ],
        # Момент публикации сохраняется: UTC-время приводится к местному
        # времени места (12:00+00:00 → 17:00+05:00), а не переименовывается.
        "published_at": published.astimezone(_tz_from_offset(place.offset)).isoformat(
            timespec="seconds"
        ),
        "url": f"http://mock-avito:8002/item/{prefix}-{seq:06d}",
        "seller": {
            "name": rng.choice(SELLERS),
            "rating": round(rng.uniform(3.5, 5.0), 1),
        },
    }


def generate_batch(count: int, seed: int) -> list[dict]:
    """Полный набор с постоянными ID (MOCK_PUBLISH_MODE=batch)."""
    rng = random.Random(seed)
    now = datetime.now(UTC)
    return [_make_item(rng, i, now) for i in range(1, count + 1)]


def generate_stream_item(seq: int, rng: random.Random) -> dict:
    """Новое объявление с уникальным ID (MOCK_PUBLISH_MODE=stream).

    published_at — текущий момент: объявление «только что опубликовано».
    """
    return _make_item(rng, seq, datetime.now(UTC), prefix="gen", fresh=True)


DEFECTS = {
    "price": lambda it: it.update({"price": 0}),  # цена >0 — 422
    "city": lambda it: it.update({"city": "Atlantis"}),  # неизвестный город
    "deal_type": lambda it: it.update({"deal_type": "exchange"}),  # вне rent/sale
    "rooms": lambda it: it.update({"rooms": -1}),  # комнаты <0
}


def make_broken(item: dict) -> dict:
    """Ломает одно поле объявления — для проверки 422-ветки (ТЗ 3.1)."""
    broken = dict(item)
    rng = random.Random(item["id"])
    rng.choice(list(DEFECTS.values()))(broken)
    return broken


def mix_broken(items: list[dict], rate: float, seed: int) -> list[dict]:
    """Подмешивает долю rate ломаных объявлений в набор — детерминированно по seed.

    Глобальный random не годится: обещание «рестарт пересоздаёт набор
    из фиксированного seed» должно выполняться и для bad-data.
    """
    if rate <= 0:
        return items
    rng = random.Random(f"mix-{seed}")
    return [make_broken(it) if rng.random() < rate else it for it in items]
