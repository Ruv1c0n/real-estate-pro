from __future__ import annotations

from fastapi import HTTPException, Request, status

from app.config import Settings
from app.config import settings as default_settings


def get_settings(request: Request) -> Settings:
    configured = getattr(request.app.state, "settings", None)
    return configured if isinstance(configured, Settings) else default_settings


def require_admin_key(request: Request) -> None:
    """Fail-closed проверка X-Admin-Key для служебных маршрутов collector.

    Если ADMIN_KEY пустой — управление отключено (404).
    Если ключ не совпадает — доступ запрещён (403).
    """
    cfg = get_settings(request)
    if not cfg.admin_enabled:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="admin endpoints are disabled",
        )
    supplied = request.headers.get("x-admin-key")
    if not cfg.verify_admin_key(supplied):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="invalid X-Admin-Key",
        )
