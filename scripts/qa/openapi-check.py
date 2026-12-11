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
    "/health": {"get"},
    "/health/live": {"get"},
    "/health/ready": {"get"},
    "/api/v1/listings": {"get", "post"},
    "/api/v1/listings/{listing_id}": {"get"},
    "/api/v1/countries": {"get"},
    "/api/v1/cities": {"get"},
    "/api/v1/sources": {"get"},
    "/api/v1/currencies": {"get"},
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
    paths = data.get("paths", {})
    missing = []
    for path, methods in REQUIRED.items():
        actual = paths.get(path)
        if not isinstance(actual, dict):
            missing.extend(f"{m.upper()} {path}" for m in sorted(methods))
            continue
        for method in sorted(methods - set(actual)):
            missing.append(f"{method.upper()} {path}")
    if missing:
        print("FAIL: из OpenAPI исчезли обязательные операции:", ", ".join(missing))
        return 1
    print(f"OK: обязательные операции на месте ({len(paths)} путей в схеме)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
