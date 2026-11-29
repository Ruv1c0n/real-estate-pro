from __future__ import annotations

from math import ceil
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlparse

from fastapi import APIRouter, HTTPException, Query, Request, Response, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.core_client import CoreApiClient, CoreApiError
from app.security import get_settings

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
# Принудительный autoescape защищает от XSS; шаблон не использует |safe (Issue #102).
templates.env.autoescape = True

router = APIRouter()

DEAL_LABELS: dict[str, str] = {
    "rent": "Аренда",
    "sale": "Продажа",
}

SORT_LABELS: dict[str, str] = {
    "date_desc": "Сначала новые",
    "date_asc": "Сначала старые",
    "price_asc": "Сначала дешевле",
    "price_desc": "Сначала дороже",
}


def safe_external_url(raw_url: str | None) -> str | None:
    """Разрешает только http/https-ссылки на источник объявления (XSS-гигиена)."""
    if not raw_url:
        return None
    parsed = urlparse(raw_url.strip())
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return raw_url.strip()
    return None


def safe_photo_urls(photos: list[str] | None) -> list[str]:
    if not photos:
        return []
    result: list[str] = []
    for raw in photos:
        checked = safe_external_url(raw)
        if checked:
            result.append(checked)
    return result


def format_price(value: Any, currency: str | None = None) -> str:
    try:
        num = float(value)
        raw = f"{num:,.0f}" if num.is_integer() else f"{num:,.2f}"
        formatted = raw.replace(",", " ")
    except (TypeError, ValueError):
        formatted = str(value)
    return f"{formatted} {currency}" if currency else formatted


def format_rooms(rooms: int | None) -> str:
    if rooms is None:
        return "—"
    if rooms == 0:
        return "Студия"
    return f"{rooms} комн."


templates.env.filters["fmt_price"] = format_price
templates.env.filters["fmt_rooms"] = format_rooms
templates.env.globals["deal_labels"] = DEAL_LABELS
templates.env.globals["sort_labels"] = SORT_LABELS
templates.env.globals["safe_external_url"] = safe_external_url
templates.env.globals["safe_photo_urls"] = safe_photo_urls


def get_core_client(request: Request) -> CoreApiClient:
    return request.app.state.core_client


def _clean_filter_params(
    *,
    deal_type: str | None = None,
    country: str | None = None,
    city: str | None = None,
    price_min: str | None = None,
    price_max: str | None = None,
    rooms: str | None = None,
    area_min: str | None = None,
    area_max: str | None = None,
    source: str | None = None,
    sort: str = "date_desc",
    page: int = 1,
    size: int = 20,
) -> dict[str, Any]:
    return {
        "deal_type": deal_type or None,
        "country": country or None,
        "city": city or None,
        "price_min": price_min or None,
        "price_max": price_max or None,
        "rooms": rooms if rooms not in (None, "") else None,
        "area_min": area_min or None,
        "area_max": area_max or None,
        "source": source or None,
        "sort": sort if sort in SORT_LABELS else "date_desc",
        "page": max(page, 1),
        "size": min(max(size, 1), 100),
    }


def _page_url(filters: dict[str, Any], target_page: int) -> str:
    query = {k: v for k, v in filters.items() if v is not None and v != ""}
    query["page"] = target_page
    return "/?" + urlencode(query)


@router.get("/health")
@router.get("/health/live")
async def health_live(request: Request) -> dict[str, Any]:
    cfg = get_settings(request)
    return {
        "status": "ok",
        "service": "collector",
        "mock_mode": cfg.mock_mode,
        "mock_publish_mode": cfg.mock_publish_mode,
        "collect_interval_sec": cfg.collect_interval_sec,
        "rate_limit_rps": cfg.rate_limit_rps,
        "admin_enabled": cfg.admin_enabled,
    }


@router.get("/health/ready")
async def health_ready(request: Request, response: Response) -> dict[str, Any]:
    client = get_core_client(request)
    core_ok = await client.check_health()
    if not core_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {
            "status": "degraded",
            "service": "collector",
            "core_api": False,
        }
    return {
        "status": "ready",
        "service": "collector",
        "core_api": True,
    }


@router.get("/ui/cities", response_class=HTMLResponse)
async def city_options(
    request: Request,
    country: str | None = Query(default=None),
    city: str | None = Query(default=None),
) -> HTMLResponse:
    client = get_core_client(request)
    cities: list[dict[str, Any]] = []
    if country:
        try:
            cities = await client.list_cities(country=country)
        except CoreApiError:
            cities = []
    return templates.TemplateResponse(
        request,
        "_city_options.html",
        {
            "cities": cities,
            "selected_country": country or "",
            "selected_city": city or "",
        },
    )


@router.get("/", response_class=HTMLResponse)
async def listings_page(
    request: Request,
    deal_type: str | None = Query(default=None),
    country: str | None = Query(default=None),
    city: str | None = Query(default=None),
    price_min: str | None = Query(default=None),
    price_max: str | None = Query(default=None),
    rooms: str | None = Query(default=None),
    area_min: str | None = Query(default=None),
    area_max: str | None = Query(default=None),
    source: str | None = Query(default=None),
    sort: str = Query(default="date_desc"),
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
) -> HTMLResponse:
    client = get_core_client(request)
    filters = _clean_filter_params(
        deal_type=deal_type,
        country=country,
        city=city,
        price_min=price_min,
        price_max=price_max,
        rooms=rooms,
        area_min=area_min,
        area_max=area_max,
        source=source,
        sort=sort,
        page=page,
        size=size,
    )

    api_error: str | None = None
    items: list[dict[str, Any]] = []
    total = 0

    try:
        payload = await client.list_listings(filters)
        items = list(payload.get("items") or [])
        total = int(payload.get("total") or 0)
    except CoreApiError as exc:
        api_error = exc.message

    countries: list[dict[str, Any]] = []
    cities: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []

    is_htmx = request.headers.get("HX-Request") == "true"
    if not is_htmx:
        try:
            countries = await client.list_countries()
            sources = await client.list_sources()
            if filters["country"]:
                cities = await client.list_cities(country=filters["country"])
        except CoreApiError:
            # Справочники могут временно не загрузиться — форма всё равно рендерится.
            pass

    total_pages = max(ceil(total / filters["size"]), 1) if total > 0 else 1
    clean_filters = {k: v for k, v in filters.items() if v is not None and v != ""}
    query_str = urlencode(clean_filters)

    context = {
        "filters": filters,
        "items": items,
        "total": total,
        "total_pages": total_pages,
        "api_error": api_error,
        "countries": countries,
        "cities": cities,
        "sources": sources,
        "mock_mode": get_settings(request).mock_mode,
        "current_query": query_str,
        "page_url": _page_url,
    }

    template_name = "_listings_results.html" if is_htmx else "listings.html"
    return templates.TemplateResponse(request, template_name, context)


@router.get("/item/{listing_id}", response_class=HTMLResponse)
@router.get("/listings/{listing_id}", response_class=HTMLResponse)
async def listing_detail_page(
    request: Request,
    listing_id: int,
    back: str | None = Query(default=None),
) -> HTMLResponse:
    if listing_id < 1:
        raise HTTPException(status_code=404, detail="Объявление не найдено")

    client = get_core_client(request)
    listing: dict[str, Any] | None = None
    api_error: str | None = None
    not_found = False
    http_status = status.HTTP_200_OK

    try:
        listing = await client.get_listing(listing_id)
    except CoreApiError as exc:
        if exc.status_code == status.HTTP_404_NOT_FOUND:
            not_found = True
            http_status = status.HTTP_404_NOT_FOUND
        else:
            api_error = exc.message
            http_status = status.HTTP_502_BAD_GATEWAY

    # Возврат к списку допускается только по относительному пути с ?...
    back_url = "/"
    if back and back.startswith("/") and not back.startswith("//"):
        back_url = back

    return templates.TemplateResponse(
        request,
        "listing_detail.html",
        {
            "listing": listing,
            "not_found": not_found,
            "api_error": api_error,
            "back_url": back_url,
            "mock_mode": get_settings(request).mock_mode,
        },
        status_code=http_status,
    )
