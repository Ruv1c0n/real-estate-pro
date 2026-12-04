from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

# Курсы валют соответствуют seed-миграции 0001_core_schema.py (ТЗ 3.2).
CURRENCY_RATES: dict[str, Decimal] = {
    "USD": Decimal(1),
    "BYN": Decimal("0.31"),
    "RUB": Decimal("0.011"),
    "PLN": Decimal("0.25"),
    "EUR": Decimal("1.10"),
    "KZT": Decimal("0.0021"),
    "GEL": Decimal("0.37"),
}

COUNTRIES: dict[str, str] = {
    "BY": "Belarus",
    "RU": "Russia",
    "PL": "Poland",
    "KZ": "Kazakhstan",
    "GE": "Georgia",
}


@dataclass(frozen=True)
class CitySpec:
    country: str
    name: str
    currency: str
    streets: tuple[str, ...]
    aliases: tuple[str, ...]
    rent_base_usd: int
    sale_base_usd: int


# 5 стран и 10 городов из 0001_core_schema.py + алиасы (ТЗ 3.4, 3.7).
CITY_SPECS: tuple[CitySpec, ...] = (
    CitySpec(
        country="BY",
        name="Minsk",
        currency="BYN",
        streets=(
            "пр. Независимости",
            "ул. Ленина",
            "ул. Притыцкого",
            "ул. Сурганова",
            "ул. Кирова",
        ),
        aliases=("минск", "мінск", "minsk"),
        rent_base_usd=420,
        sale_base_usd=78000,
    ),
    CitySpec(
        country="BY",
        name="Brest",
        currency="BYN",
        streets=(
            "ул. Советская",
            "ул. Гоголя",
            "пр. Машерова",
            "ул. Пушкинская",
        ),
        aliases=("брест", "брэст", "brest"),
        rent_base_usd=290,
        sale_base_usd=54000,
    ),
    CitySpec(
        country="RU",
        name="Moscow",
        currency="RUB",
        streets=(
            "ул. Тверская",
            "Ленинский проспект",
            "ул. Покровка",
            "Кутузовский проспект",
            "ул. Профсоюзная",
        ),
        aliases=("москва", "мск", "moscow"),
        rent_base_usd=950,
        sale_base_usd=185000,
    ),
    CitySpec(
        country="RU",
        name="Saint Petersburg",
        currency="RUB",
        streets=(
            "Невский проспект",
            "Московский проспект",
            "ул. Рубинштейна",
            "Петроградская набережная",
        ),
        aliases=(
            "санкт-петербург",
            "спб",
            "питер",
            "st petersburg",
            "saint petersburg",
        ),
        rent_base_usd=680,
        sale_base_usd=132000,
    ),
    CitySpec(
        country="PL",
        name="Warsaw",
        currency="PLN",
        streets=(
            "ul. Marszałkowska",
            "ul. Mokotowska",
            "al. Jana Pawła II",
            "ul. Puławska",
        ),
        aliases=("варшава", "warszawa", "warsaw"),
        rent_base_usd=920,
        sale_base_usd=195000,
    ),
    CitySpec(
        country="PL",
        name="Krakow",
        currency="PLN",
        streets=(
            "ul. Karmelicka",
            "ul. Grzegórzecka",
            "ul. Starowiślna",
            "ul. Kalwaryjska",
        ),
        aliases=("краков", "kraków", "krakow"),
        rent_base_usd=740,
        sale_base_usd=154000,
    ),
    CitySpec(
        country="KZ",
        name="Astana",
        currency="KZT",
        streets=(
            "пр. Кабанбай батыра",
            "пр. Туран",
            "ул. Достык",
            "пр. Мангилик Ел",
        ),
        aliases=("астана", "нур-султан", "astana"),
        rent_base_usd=510,
        sale_base_usd=89000,
    ),
    CitySpec(
        country="KZ",
        name="Almaty",
        currency="KZT",
        streets=(
            "пр. Абая",
            "пр. Аль-Фараби",
            "ул. Сатпаева",
            "ул. Жандосова",
        ),
        aliases=("алматы", "алма-ата", "almaty"),
        rent_base_usd=580,
        sale_base_usd=105000,
    ),
    CitySpec(
        country="GE",
        name="Tbilisi",
        currency="GEL",
        streets=(
            "пр. Руставели",
            "пр. Чавчавадзе",
            "ул. Пекина",
            "ул. Костава",
        ),
        aliases=("тбилиси", "tbilisi"),
        rent_base_usd=640,
        sale_base_usd=112000,
    ),
    CitySpec(
        country="GE",
        name="Batumi",
        currency="GEL",
        streets=(
            "ул. Руставели",
            "ул. Химшиашвили",
            "ул. Горгиладзе",
            "ул. Чавчавадзе",
        ),
        aliases=("батуми", "batumi"),
        rent_base_usd=490,
        sale_base_usd=84000,
    ),
)

_HIGHLIGHTS: tuple[str, ...] = (
    "Светлая квартира после свежего ремонта, панорамные окна, тихий двор.",
    "Удобная планировка, встроенная кухня, бытовая техника, рядом метро.",
    "Кирпичный дом, высокий потолок, лоджия, развитая инфраструктура.",
    "Современный жилой комплекс, закрытая территория, подземный паркинг.",
    "Окна во двор, качественная звукоизоляция, готово к заселению.",
)


def compute_price_usd(price: Decimal, currency: str) -> int:
    """Пересчёт цены в USD по курсу из справочника (ТЗ 3.2: Decimal, ROUND_HALF_UP)."""
    rate = CURRENCY_RATES[currency]
    usd = (price * rate).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return max(int(usd), 1)


def generate_mock_listings(count: int = 550, seed: int = 42) -> list[dict[str, Any]]:
    """Генерирует синтетический дамп (≥500 объектов, 5 стран, 10 городов)."""
    if count < 500:
        raise ValueError("Синтетический дамп по ТЗ 3.4 должен содержать ≥500 объектов")

    # Псевдослучайность здесь — требование ТЗ 3.4: фиксированный seed=42 даёт
    # детерминированный воспроизводимый дамп (S311 про криптографию не применим;
    # исключение зафиксировано в pyproject.toml per-file-ignores).
    rng = random.Random(seed)
    base_time = datetime(2026, 11, 20, 12, 0, 0, tzinfo=UTC)
    items: list[dict[str, Any]] = []

    for idx in range(1, count + 1):
        spec = CITY_SPECS[(idx - 1) % len(CITY_SPECS)]
        deal_type = "rent" if idx % 2 == 1 else "sale"
        rooms = rng.choice([0, 1, 1, 2, 2, 3, 4])

        base_area = 24.0 if rooms == 0 else 34.0 + rooms * 18.5
        area_val = Decimal(str(round(base_area + rng.uniform(-3.5, 11.5), 2))).quantize(
            Decimal("0.01")
        )
        floor = rng.randint(1, 18)

        # Часть цен — в локальной валюте, часть — в USD/EUR (проверка ТЗ 3.2).
        currency_choices = (spec.currency, spec.currency, "USD", "EUR")
        currency = rng.choice(currency_choices)

        base_usd = spec.rent_base_usd if deal_type == "rent" else spec.sale_base_usd
        room_factor = (
            Decimal("0.78")
            if rooms == 0
            else Decimal("0.85") + Decimal(rooms) * Decimal("0.28")
        )
        jitter = Decimal(str(round(rng.uniform(0.85, 1.35), 2)))
        target_usd = Decimal(base_usd) * room_factor * jitter

        rate = CURRENCY_RATES[currency]
        local_price = (target_usd / rate).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        local_price = max(local_price, Decimal("10.00")).quantize(Decimal("0.01"))
        price_usd = compute_price_usd(local_price, currency)

        street = rng.choice(spec.streets)
        house_num = rng.randint(1, 145)
        address = f"{street}, {house_num}"

        rooms_label = "Студия" if rooms == 0 else f"{rooms}-комн. квартира"
        deal_label = "Аренда" if deal_type == "rent" else "Продажа"
        title = f"{deal_label}: {rooms_label}, {area_val} м², {spec.name}"
        highlight = rng.choice(_HIGHLIGHTS)
        description = (
            f"{rooms_label} по адресу {address} ({spec.name}, {spec.country}). "
            f"Этаж {floor}, общая площадь {area_val} м². {highlight}"
        )

        published_dt = base_time - timedelta(minutes=idx * 17)
        published_at = published_dt.isoformat().replace("+00:00", "Z")
        external_id = f"seed-{idx:06d}"

        items.append(
            {
                "source": "mock",
                "external_id": external_id,
                "url": f"https://mock.real-estate-pro.local/item/{external_id}",
                "deal_type": deal_type,
                "country": spec.country,
                "city": spec.name,
                "price": local_price,
                "currency": currency,
                "price_usd": price_usd,
                "rooms": rooms,
                "title": title,
                "address": address,
                "description": description,
                "area_m2": area_val,
                "floor": floor,
                "photos": [],
                "published_at": published_at,
            }
        )

    return items
