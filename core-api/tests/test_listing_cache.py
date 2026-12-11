import pytest
from app.listing_cache import listing_cache_key
from app.listing_filters import ListingFilters


@pytest.mark.parametrize(("left", "right"), [("45.50", "45.5"), ("100", "1E+2")])
def test_listing_cache_key_normalizes_equivalent_decimals(left, right):
    first = ListingFilters.model_validate({"area_min": left})
    second = ListingFilters.model_validate({"area_min": right})

    assert listing_cache_key(first, 7) == listing_cache_key(second, 7)


def test_listing_cache_key_distinguishes_pages_and_filters():
    first = ListingFilters.model_validate({"page": 1, "area_min": "45.5"})
    next_page = ListingFilters.model_validate({"page": 2, "area_min": "45.5"})
    other_area = ListingFilters.model_validate({"page": 1, "area_min": "100"})

    assert listing_cache_key(first, 7) != listing_cache_key(next_page, 7)
    assert listing_cache_key(first, 7) != listing_cache_key(other_area, 7)
