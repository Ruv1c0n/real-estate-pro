"""Справочники Core API (ФТ-2.4): страны, города с алиасами, валюты, источники.

Форматы — contracts.md §3:
    GET /api/v1/countries         → [{code, name}]
    GET /api/v1/cities?country=BY → [{country, name, aliases}]
    GET /api/v1/sources           → [{code, name}]
    GET /api/v1/currencies        → [{code, rate_to_usd}]

Снимок обновляется не чаще раза в REFRESH_TTL_SECONDS. Ответ проверяется
целиком до замены снимка: запись не по формату (null в списке, курс не
положительным числом) — снимок не заменяется. Если Core API не отвечает или
ответ некорректен, refresh() возвращает последний удачный снимок, а пока
его нет — None: нормализация деградирует до записей в USD (см.
app/normalize.py) и восстанавливается сама, без перезапуска.
"""

import logging
import time
from decimal import Decimal

import httpx

from app.errors import error_text

logger = logging.getLogger(__name__)

REFRESH_TTL_SECONDS = 300.0


def _key(name: str) -> str:
    """Ключ поиска написания города: без регистра и лишних пробелов (ТЗ 3.7)."""
    return " ".join(str(name).split()).casefold()


def _entry(item: object, where: str) -> dict:
    """Элемент списка справочника — объект; иначе ответ не принимается."""
    if not isinstance(item, dict):
        raise TypeError(f"{where}: ожидался объект, а {type(item).__name__}")
    return item


def _text(entry: dict, field: str, where: str) -> str:
    """Обязательное строковое поле элемента — непустая строка."""
    value = entry.get(field)
    if not isinstance(value, str) or not value.strip():
        raise TypeError(f"{where}: поле {field} — не непустая строка ({value!r})")
    return value


def _rate(entry: dict, where: str) -> Decimal:
    """Курс к USD — положительное число (core.currencies: CHECK rate_to_usd > 0)."""
    value = entry.get("rate_to_usd")
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise TypeError(f"{where}: поле rate_to_usd — не число ({value!r})")
    rate = Decimal(str(value))
    if not rate.is_finite() or rate <= 0:
        raise ValueError(f"{where}: курс не положителен ({value!r})")
    return rate


def _is_str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(alias, str) for alias in value)


class DictsSnapshot:
    """Неизменяемый снимок справочников."""

    def __init__(
        self,
        countries: list[str],
        cities: list[dict],
        currencies: dict[str, Decimal],
        sources: list[str],
    ) -> None:
        self.countries = frozenset(countries)
        self.sources = frozenset(sources)
        self.currencies = dict(currencies)
        # country → {написание в нижнем регистре → каноническое имя}
        self._cities: dict[str, dict[str, str]] = {}
        for entry in cities:
            country = str(entry.get("country", "")).upper()
            name = str(entry.get("name", ""))
            index = self._cities.setdefault(country, {})
            if name:
                index[_key(name)] = name
            for alias in entry.get("aliases") or []:
                if alias:
                    index[_key(alias)] = name

    def canonical_city(self, country: str, raw_city: str) -> str | None:
        """Каноническое латинское имя города внутри страны или None."""
        return self._cities.get(country, {}).get(_key(raw_city))

    @property
    def available(self) -> bool:
        return bool(self.countries and self.currencies and self.sources)


class DictsService:
    """Загружает и кэширует справочники; недоступность не фатальна."""

    def __init__(self, client: httpx.AsyncClient, base_url: str) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._snapshot: DictsSnapshot | None = None
        self._fetched_at = 0.0

    @property
    def snapshot(self) -> DictsSnapshot | None:
        return self._snapshot

    async def refresh(self, force: bool = False) -> DictsSnapshot | None:
        """Свежий снимок или последний удачный; None — справочников нет."""
        if (
            not force
            and self._snapshot is not None
            and time.monotonic() - self._fetched_at < REFRESH_TTL_SECONDS
        ):
            return self._snapshot
        snapshot = await self._fetch()
        if snapshot is not None:
            self._snapshot = snapshot
            self._fetched_at = time.monotonic()
        return self._snapshot

    async def _fetch(self) -> DictsSnapshot | None:
        try:
            countries = await self._fetch_codes("/api/v1/countries")
            sources = await self._fetch_codes("/api/v1/sources")
            currencies = await self._fetch_currencies()
            cities = await self._fetch_cities(countries)
        except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
            logger.warning("Справочники Core API недоступны: %s", error_text(exc))
            return None
        return DictsSnapshot(countries, cities, currencies, sources)

    async def _get_list(
        self, path: str, params: dict | None = None, where: str | None = None
    ) -> list:
        """Ответ справочника — массив; иначе ответ не принимается."""
        response = await self._client.get(f"{self._base_url}{path}", params=params)
        response.raise_for_status()
        items = response.json()
        if not isinstance(items, list):
            raise TypeError(f"{where or path}: ожидался массив")
        return items

    async def _fetch_codes(self, path: str) -> list[str]:
        items = await self._get_list(path)
        return [_text(_entry(item, path), "code", path) for item in items]

    async def _fetch_currencies(self) -> dict[str, Decimal]:
        path = "/api/v1/currencies"
        rates: dict[str, Decimal] = {}
        for item in await self._get_list(path):
            entry = _entry(item, path)
            rates[_text(entry, "code", path)] = _rate(entry, path)
        return rates

    async def _fetch_cities(self, countries: list[str]) -> list[dict]:
        cities: list[dict] = []
        for country in countries:
            where = f"/api/v1/cities?country={country}"
            items = await self._get_list("/api/v1/cities", {"country": country}, where)
            for item in items:
                entry = _entry(item, where)
                _text(entry, "country", where)
                _text(entry, "name", where)
                aliases = entry.get("aliases")  # могут отсутствовать
                if aliases is not None and not _is_str_list(aliases):
                    raise TypeError(f"{where}: поле aliases — не массив строк")
                cities.append(entry)
        return cities
