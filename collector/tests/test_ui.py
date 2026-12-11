from __future__ import annotations

from typing import Any

import httpx
from app.config import Settings
from app.core_client import CoreApiClient
from app.main import app
from app.security import require_admin_key
from fastapi import Depends
from fastapi.testclient import TestClient


def _make_client(
    handler,
    cfg: Settings | None = None,
) -> TestClient:
    transport = httpx.MockTransport(handler)
    app.state.settings = cfg or Settings(_env_file=None)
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
    assert 'hx-target="#city-field"' in resp.text
    assert 'hx-push-url="false"' in resp.text
    assert "{{" not in resp.text
    assert "Traceback" not in resp.text
    assert "{error" not in resp.text


def test_city_options_htmx_fragment() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/cities":
            return httpx.Response(
                200,
                json=[{"country": "BY", "name": "Minsk", "aliases": ["минск"]}],
            )
        return httpx.Response(200, json=[])

    client = _make_client(handler)
    resp = client.get("/ui/cities?country=BY")
    assert resp.status_code == 200
    assert 'id="city-field"' in resp.text
    assert "Minsk" in resp.text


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


def test_health_live_exposes_only_non_secret_config(monkeypatch) -> None:
    secret = "collector-top-secret-key"
    monkeypatch.setenv("ADMIN_KEY", secret)
    monkeypatch.setenv("MOCK_PUBLISH_MODE", "stream")
    cfg = Settings(_env_file=None)

    client = _make_client(lambda _req: httpx.Response(200, json={}), cfg=cfg)
    resp = client.get("/health/live")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["mock_publish_mode"] == "stream"
    assert body["admin_enabled"] is True
    assert secret not in resp.text


def test_require_admin_key_fail_closed(monkeypatch) -> None:
    route_path = "/_test_admin_probe"
    if not any(getattr(r, "path", None) == route_path for r in app.routes):

        @app.get(route_path, dependencies=[Depends(require_admin_key)])
        def _probe() -> dict[str, bool]:
            return {"ok": True}

    monkeypatch.delenv("ADMIN_KEY", raising=False)
    monkeypatch.delenv("COLLECTOR_ADMIN_KEY", raising=False)
    client_disabled = _make_client(
        lambda _req: httpx.Response(200, json={}),
        cfg=Settings(_env_file=None),
    )
    assert client_disabled.get(route_path).status_code == 404

    monkeypatch.setenv("ADMIN_KEY", "k-secret")
    client_enabled = _make_client(
        lambda _req: httpx.Response(200, json={}),
        cfg=Settings(_env_file=None),
    )
    assert client_enabled.get(route_path).status_code == 403
    assert (
        client_enabled.get(route_path, headers={"X-Admin-Key": "wrong"}).status_code
        == 403
    )
    assert (
        client_enabled.get(route_path, headers={"X-Admin-Key": "k-secret"}).status_code
        == 200
    )
