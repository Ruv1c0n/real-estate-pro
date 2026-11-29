#!/usr/bin/env python3
"""OpenAPI-гейт (моя зона CI): OpenAPI-схема core-api не пустеет и не худеет
по мере мержей. Читает JSON со stdin, проверяет обязательный
набор путей. Незнакомые пути — ок (запрет только на исчезновение).

Обязательный сейчас: health (ФТ-2.7), POST/GET /api/v1/listings (ФТ-2.1–2.3),
справочники (ФТ-2.4, в main с PR #129). Новые /api/v1/* — добавлять в
REQUIRED при приёмке соответствующих PR.
"""
import json
import sys

# Windows-консоли часто не хватает UTF-8 (cp866) — выравниваем явно.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

REQUIRED = {
    "/health",
    "/health/live",
    "/health/ready",
    "/api/v1/listings",
    "/api/v1/listings/{listing_id}",
    "/api/v1/countries",
    "/api/v1/cities",
    "/api/v1/sources",
    "/api/v1/currencies",
}
# /openapi.json и /docs — документы схемы, в paths не перечислены.


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        print(f"FAIL: на вход пришёл не-JSON ({e})")
        return 1
    if not isinstance(data, dict):
        print("FAIL: на вход пришёл не-объект JSON (нужна OpenAPI-схема)")
        return 1
    paths = set(data.get("paths", {}))
    missing = REQUIRED - paths
    if missing:
        print("FAIL: из OpenAPI исчезли обязательные пути:", ", ".join(sorted(missing)))
        return 1
    print(f"OK: обязательные пути на месте ({len(paths)} путей в схеме)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
