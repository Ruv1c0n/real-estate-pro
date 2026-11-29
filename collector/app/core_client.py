from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class CoreApiError(Exception):
    """Ошибка обращения к Core API (сеть, таймаут или HTTP >= 400)."""

    status_code: int
    error_code: str
    message: str


class CoreApiClient:
    """HTTP-клиент к Core API. Прямого доступа к PostgreSQL у collector нет."""

    def __init__(
        self,
        base_url: str,
        timeout_sec: float = 5.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._client = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            timeout=httpx.Timeout(timeout_sec, connect=min(timeout_sec, 3.0)),
            transport=transport,
            headers={"Accept": "application/json"},
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _get_json(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> Any:
        try:
            response = await self._client.get(path, params=params)
        except httpx.TimeoutException as exc:
            raise CoreApiError(
                status_code=504,
                error_code="core_api_timeout",
                message="Core API не ответил вовремя. Повторите запрос чуть позже.",
            ) from exc
        except httpx.HTTPError as exc:
            raise CoreApiError(
                status_code=503,
                error_code="core_api_unavailable",
                message="Сервис объявлений временно недоступен.",
            ) from exc

        if response.status_code >= 400:
            error_code = f"http_{response.status_code}"
            message = "Не удалось получить данные от Core API."
            try:
                payload = response.json()
                if isinstance(payload, dict):
                    error_code = str(payload.get("error") or error_code)
                    message = str(
                        payload.get("message") or payload.get("detail") or message
                    )
            except ValueError:
                pass
            raise CoreApiError(
                status_code=response.status_code,
                error_code=error_code,
                message=message,
            )

        try:
            return response.json()
        except ValueError as exc:
            raise CoreApiError(
                status_code=502,
                error_code="invalid_json",
                message="Core API вернул некорректный ответ.",
            ) from exc

    async def check_health(self) -> bool:
        try:
            response = await self._client.get("/health/ready")
            return response.status_code == 200
        except httpx.HTTPError:
            return False

    async def list_listings(self, params: dict[str, Any]) -> dict[str, Any]:
        clean = {k: v for k, v in params.items() if v is not None and v != ""}
        data = await self._get_json("/api/v1/listings", params=clean)
        if not isinstance(data, dict):
            raise CoreApiError(
                502,
                "invalid_payload",
                "Неожиданный формат списка объявлений.",
            )
        return data

    async def get_listing(self, listing_id: int) -> dict[str, Any]:
        data = await self._get_json(f"/api/v1/listings/{listing_id}")
        if not isinstance(data, dict):
            raise CoreApiError(
                502,
                "invalid_payload",
                "Неожиданный формат карточки объявления.",
            )
        return data

    async def list_countries(self) -> list[dict[str, Any]]:
        data = await self._get_json("/api/v1/countries")
        return data if isinstance(data, list) else []

    async def list_cities(self, country: str | None = None) -> list[dict[str, Any]]:
        params = {"country": country} if country else None
        data = await self._get_json("/api/v1/cities", params=params)
        return data if isinstance(data, list) else []

    async def list_sources(self) -> list[dict[str, Any]]:
        data = await self._get_json("/api/v1/sources")
        return data if isinstance(data, list) else []
