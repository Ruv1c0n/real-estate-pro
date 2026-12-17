"""Нормализация RawListing → ListingPayload (ФТ-1.3).

Правила (ТЗ раздел 3, contracts.md «Общие соглашения» и раздел 1):
- price_usd = price × rate_to_usd, Decimal, округление ROUND_HALF_UP
  до целого USD; курс — из справочника валют Core API (USD=1 задан
  контрактом и справочника не требует);
- комнаты — целое ≥0, «студия» = 0;
- площадь >0, ≤2 знаков после запятой;
- title/description очищаются от HTML;
- страна/город/валюта/источник — по справочникам Core API (ФТ-2.4); город
  ищется по каноническому имени и альтернативным написаниям без учёта
  регистра и пробелов (ТЗ 3.7);
- длины полей и число ссылок — в пределах ограничений Core API
  (contracts.md §1), иначе он ответит 422.

Неполные и некорректные записи пропускаются: сообщение NormalizeError —
причина для лога и реестра запусков.

Если справочники недоступны (Core API не отвечает), нормализация
деградирует, а не останавливается: коды проверяются по формату, проходят
только записи в USD; остальные пропускаются с причиной до восстановления.
"""

import logging
import re
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from html.parser import HTMLParser

from app.dicts import DictsSnapshot
from app.schemas import ListingPayload, RawListing

logger = logging.getLogger(__name__)

_COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
_STUDIO_WORDS = ("студия", "studio")
_CENT = Decimal("0.01")
_AREA_MAX = Decimal("999999.99")  # max_digits=8, decimal_places=2 в core-api
_PRICE_MAX = Decimal("999999999999999.99")  # max_digits=18, decimal_places=2
_INT32_MAX = 2147483647
_INT32_MIN = -2147483648
# Ограничения Core API (contracts.md §1): поле → максимум символов.
_TEXT_LIMITS = {
    "source": 64,
    "external_id": 256,
    "city": 128,
    "title": 256,
    "address": 512,
    "description": 10_000,
}
_URL_MAX = 2048
_PHOTOS_MAX = 10


class NormalizeError(ValueError):
    """Запись некорректна; сообщение — причина пропуска (ФТ-1.3)."""


class _TextExtractor(HTMLParser):
    """Собирает текст HTML-фрагмента, отбрасывая теги."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._chunks: list[str] = []

    def handle_data(self, data: str) -> None:
        self._chunks.append(data)

    def text(self) -> str:
        return " ".join("".join(self._chunks).split())


def strip_html(text: str | None) -> str | None:
    """Убирает HTML-разметку и сжимает пробелы; None или пусто → None."""
    if text is None:
        return None
    stripped = text.strip()
    if not stripped:
        return None
    if "<" in stripped or "&" in stripped:
        extractor = _TextExtractor()
        try:
            extractor.feed(stripped)
            cleaned = extractor.text()
        except Exception:  # битый HTML не повод терять запись
            logger.debug("HTML cleanup fallback used", exc_info=True)
            cleaned = " ".join(re.sub(r"<[^>]+>", " ", stripped).split())
    else:
        cleaned = " ".join(stripped.split())
    return cleaned or None


def _squash(raw: str | None) -> str:
    """Сжимает пробелы и обрезает края; None → пустая строка."""
    return " ".join(raw.split()) if raw else ""


def _limited(text: str, field: str) -> str:
    """Строка в пределах ограничения Core API или NormalizeError."""
    limit = _TEXT_LIMITS[field]
    if len(text) > limit:
        raise NormalizeError(f"{field}: длиннее {limit} символов ({len(text)})")
    return text


def _to_decimal(raw: object, field: str) -> Decimal:
    try:
        value = Decimal(str(raw))
    except (InvalidOperation, ValueError):
        raise NormalizeError(f"{field}: не число ({raw!r})") from None
    if not value.is_finite():
        raise NormalizeError(f"{field}: не конечное число")
    return value


def _to_int(raw: object, field: str) -> int:
    """Целое число: 2, «2», «2.0» — годятся; «две», 2.5, NaN — нет."""
    if raw is None or not str(raw).strip():
        raise NormalizeError(f"{field}: значение отсутствует")
    try:
        value = Decimal(str(raw).strip())
    except InvalidOperation:
        raise NormalizeError(f"{field}: не целое число ({raw!r})") from None
    if not value.is_finite() or value != value.to_integral_value():
        raise NormalizeError(f"{field}: не целое число ({raw!r})")
    return int(value)


def _parse_rooms(raw: object) -> int:
    if raw is None or not str(raw).strip():
        raise NormalizeError("rooms: значение отсутствует")
    if str(raw).strip().casefold() in _STUDIO_WORDS:
        return 0
    rooms = _to_int(raw, "rooms")
    if rooms < 0:
        raise NormalizeError(f"rooms: отрицательное значение ({rooms})")
    if rooms > _INT32_MAX:
        raise NormalizeError(f"rooms: слишком большое ({rooms})")
    return rooms


def _parse_area(raw: object) -> Decimal | None:
    if raw is None or str(raw).strip() == "":
        return None
    area = _to_decimal(raw, "area_m2")
    if area <= 0:
        raise NormalizeError(f"area_m2: должно быть >0 ({area})")
    if area > _AREA_MAX:
        raise NormalizeError(f"area_m2: слишком большое ({area})")
    try:
        area = area.quantize(_CENT, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise NormalizeError(f"area_m2: не удаётся округлить ({area})") from None
    if area <= 0:
        # 0.001 → 0.00: Core API отклонит неположительную площадь (ТЗ 3.1).
        raise NormalizeError(f"area_m2: округление дало {area}")
    return area


def _parse_published_at(raw: str | None) -> str | None:
    if raw is None or not raw.strip():
        return None
    try:
        moment = datetime.fromisoformat(raw.strip())
    except ValueError:
        raise NormalizeError(f"published_at: не ISO 8601 ({raw!r})") from None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _require_code(raw: str | None, field: str, pattern: re.Pattern[str]) -> str:
    if raw is None or not raw.strip():
        raise NormalizeError(f"{field}: значение отсутствует")
    value = raw.strip().upper()
    if not pattern.fullmatch(value):
        raise NormalizeError(f"{field}: неверный формат ({raw!r})")
    return value


def _parse_url(raw: str | None) -> str:
    if raw is None or not raw.strip():
        raise NormalizeError("url: значение отсутствует")
    url = raw.strip()
    if not url.lower().startswith(("http://", "https://")):
        raise NormalizeError(f"url: не абсолютная HTTP(S)-ссылка ({raw!r})")
    if len(url) > _URL_MAX:
        raise NormalizeError(f"url: длиннее {_URL_MAX} символов ({len(url)})")
    return url


def _currency_rate(currency: str, dicts: DictsSnapshot | None) -> Decimal:
    if currency == "USD":
        return Decimal(1)
    if dicts is None:
        raise NormalizeError(
            f"{currency}: курсы недоступны — справочники Core API недоступны"
        )
    rate = dicts.currencies.get(currency)
    if rate is None or rate <= 0:
        raise NormalizeError(f"currency: нет в справочнике ({currency})")
    return rate


def _parse_photos(raw_photos: list[str] | None) -> list[str] | None:
    """HTTP(S)-ссылки не длиннее лимита, не более _PHOTOS_MAX; порядок сохранён."""
    if not raw_photos:
        return None
    photos: list[str] = []
    for photo in raw_photos:
        cleaned = photo.strip()
        if not cleaned.lower().startswith(("http://", "https://")):
            logger.debug("Фото отброшено (не HTTP(S)-ссылка): %r", photo)
        elif len(cleaned) > _URL_MAX:
            logger.debug("Фото отброшено (длиннее %d символов)", _URL_MAX)
        else:
            photos.append(cleaned)
    if len(photos) > _PHOTOS_MAX:
        logger.debug(
            "Фото сверх лимита %d отброшены: %d", _PHOTOS_MAX, len(photos) - _PHOTOS_MAX
        )
        photos = photos[:_PHOTOS_MAX]
    return photos or None


def normalize(raw: RawListing, dicts: DictsSnapshot | None) -> ListingPayload:
    """Приводит RawListing к payload доставки или бросает NormalizeError."""
    source = _squash(raw.source).lower()
    if not source:
        raise NormalizeError("source: значение отсутствует")
    if dicts is not None and source not in dicts.sources:
        raise NormalizeError(f"source: нет в справочнике ({source})")

    external_id = (raw.external_id or "").strip()
    if not external_id:
        raise NormalizeError("external_id: значение отсутствует")

    deal_type = _squash(raw.deal_type).lower()
    if deal_type not in ("rent", "sale"):
        raise NormalizeError(f"deal_type: не rent/sale ({raw.deal_type!r})")

    url = _parse_url(raw.url)

    price = _to_decimal(raw.price, "price")
    if price <= 0:
        raise NormalizeError(f"price: должно быть >0 ({price})")
    if price > _PRICE_MAX:
        raise NormalizeError(f"price: слишком большое ({price})")
    try:
        price = price.quantize(_CENT, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise NormalizeError(f"price: не удаётся округлить ({price})") from None
    if price <= 0:
        # 0.001 → 0.00: Core API отклонит неположительную цену.
        raise NormalizeError(f"price: округление дало {price}")
    # Core API читает JSON-число как float: цена должна пережить это без
    # искажений, иначе его пересчёт price_usd разойдётся с нашим (ТЗ 3.2).
    if Decimal(repr(float(price))) != price:
        raise NormalizeError(f"price: слишком велика для точной передачи ({price})")

    currency = _require_code(raw.currency, "currency", _CURRENCY_RE)
    rate = _currency_rate(currency, dicts)
    price_usd = int((price * rate).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    if price_usd <= 0:
        raise NormalizeError(
            f"price_usd: расчёт дал неположительное значение ({price} {currency})"
        )

    country = _require_code(raw.country, "country", _COUNTRY_RE)
    city = _squash(raw.city)
    if not city:
        raise NormalizeError("city: значение отсутствует")
    if dicts is not None:
        if country not in dicts.countries:
            raise NormalizeError(f"country: нет в справочнике ({country})")
        canonical = dicts.canonical_city(country, city)
        if canonical is None:
            raise NormalizeError(f"city: нет в справочнике ({city!r} в {country})")
        city = canonical

    floor: int | None = None
    if raw.floor is not None and str(raw.floor).strip() != "":
        floor = _to_int(raw.floor, "floor")
        if not _INT32_MIN <= floor <= _INT32_MAX:
            raise NormalizeError(f"floor: вне допустимого диапазона ({floor})")

    return ListingPayload(
        source=_limited(source, "source"),
        external_id=_limited(external_id, "external_id"),
        deal_type=deal_type,
        country=country,
        city=_limited(city, "city"),
        rooms=_parse_rooms(raw.rooms),
        price=price,
        currency=currency,
        price_usd=price_usd,
        url=url,
        title=_limited_text(strip_html(raw.title), "title"),
        address=_limited_text(strip_html(raw.address), "address"),
        description=_limited_text(strip_html(raw.description), "description"),
        area_m2=_parse_area(raw.area_m2),
        floor=floor,
        photos=_parse_photos(raw.photos),
        published_at=_parse_published_at(raw.published_at),
    )


def _limited_text(text: str | None, field: str) -> str | None:
    return None if text is None else _limited(text, field)
