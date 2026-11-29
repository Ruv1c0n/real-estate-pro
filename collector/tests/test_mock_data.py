from decimal import Decimal

from app.mock_data import (
    CITY_SPECS,
    COUNTRIES,
    CURRENCY_RATES,
    compute_price_usd,
    generate_mock_listings,
)


def test_mock_dump_meets_tz_3_4_thresholds() -> None:
    items = generate_mock_listings(count=550, seed=42)
    assert len(items) == 550

    countries = {item["country"] for item in items}
    cities = {(item["country"], item["city"]) for item in items}
    external_ids = {item["external_id"] for item in items}

    assert len(countries) >= 5
    assert countries == set(COUNTRIES.keys())
    assert len(cities) >= 10
    assert len(cities) == len(CITY_SPECS)
    assert len(external_ids) == 550


def test_mock_dump_is_deterministic_and_prices_match_round_half_up() -> None:
    first = generate_mock_listings(count=550, seed=42)
    second = generate_mock_listings(count=550, seed=42)
    assert first == second

    for item in first:
        assert item["source"] == "mock"
        assert item["deal_type"] in {"rent", "sale"}
        assert item["rooms"] >= 0
        assert item["area_m2"] > Decimal("0")
        assert item["currency"] in CURRENCY_RATES
        expected_usd = compute_price_usd(item["price"], item["currency"])
        assert item["price_usd"] == expected_usd
        assert item["price_usd"] > 0
