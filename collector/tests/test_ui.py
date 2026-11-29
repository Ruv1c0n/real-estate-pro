from __future__ import annotations

from typing import Any

import httpx
from fastapi.testclient import TestClient

from app.core_client import CoreApiClient
from app.main import app


def _make_client(handler) -> TestClient:
    transport = httpx.MockTransport(handler)
    app.state.core_client = CoreApiClient(
        base_url="http://core-api.test",
        timeout_sec=2.0,
        transport=transport,
    )
    return TestClient(app, raise_server_exceptions=False)


def _sample_listing(listing_id: int = 1, **overrides: Any) -> dict[str, Any]:
    base = {
        "id": listing_id,
        "source": "mock",
        "external_id": f"seed-{listing_id:06d}",
        "url": "https://example.com/listing/1",
        "deal_type": "rent",
        "country": "BY",
        "city": "Minsk",
        "price": 1350,
        "currency": "BYN",
        "price_usd": 419,
        "rooms": 2,
        "title": "Аренда: 2-комн. квартира, 54.00 м², Minsk",
        "address": "пр. Независимости, 44",
        "description": "Светлая квартира рядом с метро.",
        "area_m2": 54.0,
        "floor": 6,
        "photos": [],
        "published_at": "2026-11-20T11:43:00Z",
        "created_at": "2026-11-20T12:00:00Z",
    }
    base.update(overrides)
    return base


def test_listings_page_renders_items_and_mock_badge() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/listings":
            return httpx.Response(
                200,
                json={"items": [_sample_listing(1)], "total": 1, "page": 1, "size": 20},
            )
        if request.url.path == "/api/v1/countries":
            return httpx.Response(200, json=[{"code": "BY", "name": "Belarus"}])
        if request.url.path == "/api/v1/sources":
            return httpx.Response(200, json=[{"code": "mock", "name": "Mock-данные"}])
        return httpx.Response(200, json=[])

    client = _make_client(handler)
    resp = client.get("/")
    assert resp.status_code == 200
    assert "Каталог объявлений" in resp.text
    assert "Синтетика · mock" in resp.text
    assert "{{" not in resp.text
    assert "Traceback" not in resp.text
    assert "{error" not in resp.text


def test_listings_htmx_partial_returns_fragment_without_layout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/listings":
            return httpx.Response(
                200,
                json={"items": [], "total": 0, "page": 1, "size": 20},
            )
        return httpx.Response(200, json=[])

    client = _make_client(handler)
    resp = client.get("/?city=UnknownCity&country=BY", headers={"HX-Request": "true"})
    assert resp.status_code == 200
    assert "<!doctype html>" not in resp.text.lower()
    assert "По заданным фильтрам объявления не найдены" in resp.text


def test_listings_shows_friendly_error_on_422_and_network_failure() -> None:
    def handler_422(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/listings":
            return httpx.Response(
                422,
                json={
                    "error": "validation_error",
                    "message": "При указании города необходимо указать страну",
                },
            )
        return httpx.Response(200, json=[])

    client = _make_client(handler_422)
    resp = client.get("/?city=Minsk")
    assert resp.status_code == 200
    assert "При указании города необходимо указать страну" in resp.text
    assert '{"error"' not in resp.text

    def handler_down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client_down = _make_client(handler_down)
    resp_down = client_down.get("/")
    assert resp_down.status_code == 200
    assert "Сервис объявлений временно недоступен" in resp_down.text


def test_detail_page_escapes_xss_and_blocks_unsafe_url() -> None:
    xss_item = _sample_listing(
        7,
        title="<script>alert(1)</script>Квартира",
        description="<img src=x onerror=alert(2)>Описание",
        url="javascript:alert(3)",
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/listings/7":
            return httpx.Response(200, json=xss_item)
        return httpx.Response(404, json={"error": "not_found", "message": "Не найдено"})

    client = _make_client(handler)
    resp = client.get("/item/7")
    assert resp.status_code == 200
    assert "<script>alert(1)</script>" not in resp.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in resp.text
    assert "javascript:alert(3)" not in resp.text
    assert "Синтетическое объявление (source=mock)" in resp.text

    missing = client.get("/item/999999")
    assert missing.status_code == 404
    assert "Объявление не найдено" in missing.text


def test_detail_page_external_link_has_noopener_noreferrer() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_sample_listing(5))

    client = _make_client(handler)
    resp = client.get("/item/5")
    assert resp.status_code == 200
    assert 'rel="noopener noreferrer"' in resp.text
    assert 'href="https://example.com/listing/1"' in resp.text
