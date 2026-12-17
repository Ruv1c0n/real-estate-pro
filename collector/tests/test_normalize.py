"""Нормализация (ФТ-1.3): цена/валюта, комнаты, площадь, HTML, справочники."""

from decimal import Decimal

import pytest
from app.dicts import DictsSnapshot
from app.normalize import NormalizeError, normalize, strip_html
from app.schemas import RawListing


def dicts_snapshot() -> DictsSnapshot:
    return DictsSnapshot(
        countries=["BY", "RU", "PL"],
        cities=[
            {"country": "BY", "name": "Minsk", "aliases": ["Минск"]},
            {"country": "RU", "name": "Moscow", "aliases": ["Москва"]},
            {
                "country": "RU",
                "name": "Saint Petersburg",
                "aliases": ["Санкт-Петербург", "st petersburg"],
            },
            {"country": "PL", "name": "Warsaw", "aliases": []},
        ],
        currencies={"USD": Decimal(1), "BYN": Decimal("0.3035")},
        sources=["mock", "avito"],
    )


def raw(**overrides) -> RawListing:
    base = {
        "source": "mock",
        "external_id": "seed-000001",
        "deal_type": "rent",
        "country": "BY",
        "city": "Minsk",
        "rooms": 2,
        "area_m2": 45.5,
        "price": 450,
        "currency": "USD",
        "url": "http://mock.example/listing/1",
    }
    base.update(overrides)
    return RawListing.model_validate(base)


def test_studio_rooms_to_zero():
    assert normalize(raw(rooms="студия"), None).rooms == 0
    assert normalize(raw(rooms="Studio"), None).rooms == 0


def test_rooms_must_be_non_negative_int():
    with pytest.raises(NormalizeError, match="не целое"):
        normalize(raw(rooms="две"), None)
    with pytest.raises(NormalizeError, match="отрицательное"):
        normalize(raw(rooms=-1), None)


def test_strip_html_cleans_title_and_description():
    payload = normalize(
        raw(
            title="<b>2-к квартира</b>, 45.5 м²",
            description="<i>Тихий район</i>, зелёный двор",
        ),
        None,
    )
    assert payload.title == "2-к квартира, 45.5 м²"
    assert payload.description == "Тихий район, зелёный двор"


def test_strip_html_broken_markup_falls_back():
    assert strip_html("Текст <b незакрытый хвост") is not None


def test_price_usd_round_half_up_with_rate():
    payload = normalize(raw(price=1000, currency="BYN"), dicts_snapshot())
    # 1000 × 0.3035 = 303.5 → ROUND_HALF_UP → 304 (ТЗ раздел 3)
    assert payload.price_usd == 304


def test_price_usd_without_dicts_usd_only():
    payload = normalize(raw(price=100.5), None)
    assert payload.price_usd == 101
    assert payload.currency == "USD"


def test_non_usd_without_dicts_is_skipped():
    with pytest.raises(NormalizeError, match="курсы недоступны"):
        normalize(raw(currency="BYN"), None)


def test_unknown_currency_with_dicts():
    with pytest.raises(NormalizeError, match="нет в справочнике"):
        normalize(raw(currency="XYZ"), dicts_snapshot())


def test_city_alias_canonicalized():
    assert normalize(raw(city="Минск"), dicts_snapshot()).city == "Minsk"


def test_unknown_city_rejected_with_dicts():
    with pytest.raises(NormalizeError, match="нет в справочнике"):
        normalize(raw(city="Atlantis"), dicts_snapshot())


def test_unknown_country_rejected_with_dicts():
    with pytest.raises(NormalizeError, match="нет в справочнике"):
        normalize(raw(country="ZZ"), dicts_snapshot())


def test_unknown_source_rejected_with_dicts():
    with pytest.raises(NormalizeError, match="source"):
        normalize(raw(source=" craigslist "), dicts_snapshot())


def test_without_dicts_codes_pass_by_format():
    # Справочники недоступны — режим деградации: коды только по формату,
    # окончательно их проверит Core API.
    payload = normalize(raw(country="by", city="Gomel"), None)
    assert payload.country == "BY"
    assert payload.city == "Gomel"


def test_bad_deal_type_rejected():
    with pytest.raises(NormalizeError, match="deal_type"):
        normalize(raw(deal_type="exchange"), None)


def test_bad_url_rejected():
    with pytest.raises(NormalizeError, match="url"):
        normalize(raw(url="javascript:alert(1)"), None)


def test_published_at_converted_to_utc():
    payload = normalize(raw(published_at="2026-11-20T10:00:00+03:00"), None)
    assert payload.published_at == "2026-11-20T07:00:00Z"


def test_naive_published_at_treated_as_utc():
    payload = normalize(raw(published_at="2026-11-20T10:00:00"), None)
    assert payload.published_at == "2026-11-20T10:00:00Z"


def test_invalid_published_at_rejected():
    with pytest.raises(NormalizeError, match="ISO 8601"):
        normalize(raw(published_at="вчера"), None)


def test_area_optional_and_quantized():
    assert normalize(raw(area_m2=None), None).area_m2 is None
    assert normalize(raw(area_m2="45.455"), None).area_m2 == Decimal("45.46")
    with pytest.raises(NormalizeError, match="area_m2"):
        normalize(raw(area_m2=0), None)


def test_area_rounded_to_zero_rejected():
    # 0.001 после округления становится 0.00 — Core API требует >0.
    with pytest.raises(NormalizeError, match="округление"):
        normalize(raw(area_m2="0.001"), None)


def test_price_rounded_to_zero_rejected():
    with pytest.raises(NormalizeError, match="округление"):
        normalize(raw(price="0.001"), None)


def test_oversized_area_and_price_rejected_before_rounding():
    # 1e40 раньше падал InvalidOperation на quantize (не NormalizeError)
    # и в связке с очередью доставки блокировал все последующие записи.
    with pytest.raises(NormalizeError, match="слишком большое"):
        normalize(raw(area_m2="1e40"), None)
    with pytest.raises(NormalizeError, match="слишком большое"):
        normalize(raw(price="1e40"), None)


def test_floor_as_string():
    assert normalize(raw(floor="7"), None).floor == 7
    with pytest.raises(NormalizeError, match="floor"):
        normalize(raw(floor="7-й"), None)


def test_photos_filtered_to_http():
    payload = normalize(
        raw(photos=["https://img.example/1.jpg", "javascript:alert(1)"]), None
    )
    assert payload.photos == ["https://img.example/1.jpg"]


def test_payload_to_dict_uses_numbers():
    data = normalize(raw(price=450, area_m2=45.5), None).to_dict()
    assert isinstance(data["price"], float)
    assert isinstance(data["area_m2"], float)


# --- Ограничения Core API (contracts.md §1): «Collector учитывает» ----------


@pytest.mark.parametrize(
    ("field", "limit"),
    [
        ("title", 256),
        ("address", 512),
        ("description", 10_000),
        ("external_id", 256),
    ],
)
def test_text_fields_over_core_api_limit_skipped(field, limit):
    # Запись на пределе проходит, на символ длиннее — пропускается с причиной.
    over = {field: "x" * (limit + 1)}
    assert getattr(normalize(raw(**{field: "x" * limit}), None), field) == "x" * limit
    with pytest.raises(NormalizeError, match=f"{field}: длиннее {limit}"):
        normalize(raw(**over), None)


def test_url_length_limit():
    base = "https://mock.example/listing/"
    ok = base + "a" * (2048 - len(base))
    assert normalize(raw(url=ok), None).url == ok
    with pytest.raises(NormalizeError, match="url: длиннее 2048"):
        normalize(raw(url=ok + "a"), None)


def test_source_and_city_length_limits():
    long_value = "x" * 129
    with pytest.raises(NormalizeError, match="city: длиннее 128"):
        normalize(raw(city=long_value), None)
    with pytest.raises(NormalizeError, match="source: длиннее 64"):
        normalize(raw(source="x" * 65), None)


def test_photos_capped_and_filtered_in_order():
    photos = [f"https://img.example/{number}.jpg" for number in range(12)]
    photos.insert(0, "javascript:alert(1)")
    photos.append("https://img.example/" + "a" * 2048)  # длиннее лимита ссылки

    payload = normalize(raw(photos=photos), None)

    # Не-HTTP(S) и слишком длинная отброшены, сверх десяти — обрезаны, порядок сохранён.
    assert payload.photos == [
        f"https://img.example/{number}.jpg" for number in range(10)
    ]


def test_html_is_stripped_before_length_check():
    # Считается очищенный текст: разметка не расходует лимит и не спасает от него.
    with_tags = "<b>" + "a" * 10_000 + "</b>"  # сырой текст длиннее лимита
    assert len(normalize(raw(description=with_tags), None).description) == 10_000
    with pytest.raises(NormalizeError, match="description: длиннее 10000"):
        normalize(raw(description="<b>" + "a" * 10_001 + "</b>"), None)


def test_price_must_survive_json_number_exactly():
    # Core API читает JSON-число как float: при потере точности его price_usd
    # разошёлся бы с нашим (ТЗ 3.2) — такая цена пропускается с причиной.
    normalize(raw(price="12345678901234.56"), None)  # реальный порядок цен — ок
    with pytest.raises(NormalizeError, match="точной передачи"):
        normalize(raw(price="999999999999999.99"), None)


def test_rooms_accepts_integral_numbers_only():
    assert normalize(raw(rooms="2.0"), None).rooms == 2
    assert normalize(raw(rooms=2.0), None).rooms == 2
    for bad in ("2.5", "NaN", "Infinity"):
        with pytest.raises(NormalizeError, match="rooms"):
            normalize(raw(rooms=bad), None)


def test_city_lookup_ignores_case_and_extra_spaces():
    # ТЗ 3.7: нормализуются пробелы и регистр при поиске альтернативы.
    payload = normalize(raw(country="RU", city="  моСКВА  "), dicts_snapshot())
    assert payload.city == "Moscow"
    payload = normalize(raw(country="RU", city=" ST   PETERSBURG "), dicts_snapshot())
    assert payload.city == "Saint Petersburg"
    payload = normalize(raw(country="RU", city="Санкт-Петербург"), dicts_snapshot())
    assert payload.city == "Saint Petersburg"
