# collector

Python/FastAPI/Jinja2/HTMX-сервис: веб-интерфейс каталога объявлений (ФТ-1.7, НФТ-15) и генератор синтетического mock-набора данных (ТЗ 3.4). Порт **8001**.

Зона ответственности — Дима Будаев (HTML/CSS/шаблоны, mock-данные, ручные проверки, документация) совместно с Тимуром (адаптеры, нормализация, доставка в Core API).

## Реализованные маршруты (UI и health)

| Маршрут | Назначение |
|---|---|
| `GET /` | Список объявлений с фильтрами ФТ-2.2 (`deal_type`, `country`, `city`, `price_min/max`, `rooms`, `area_min/max`, `source`, `sort`, `page`, `size`). При заголовке `HX-Request: true` отдаёт фрагмент `_listings_results.html`. |
| `GET /item/{id}`, `GET /listings/{id}` | Карточка объявления со всеми полями, явной пометкой `source=mock` и безопасной внешней ссылкой (`rel="noopener noreferrer"`). |
| `GET /ui/cities?country=XX` | HTMX-фрагмент зависимого списка городов для выбранной страны. |
| `GET /health`, `GET /health/live` | Liveness-проба сервиса (`200 OK`). |
| `GET /health/ready` | Readiness-проба: проверяет доступность `CORE_API_URL/health/ready` (`200` / `503`). |

## Конфигурация и лимиты (ТЗ 3.6, НФТ-9, Issue #98)

Все параметры настраиваются через переменные окружения (при невалидном или неположительном значении сервис завершается на старте — fail-fast):

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `CORE_API_URL` | `http://core-api:8000` | Базовый URL Core API (`http`/`https`) |
| `MOCK_SOURCE_URL` | `http://mock-avito:8002` | Базовый URL источника `mock-avito` |
| `MOCK_MODE` | `true` | Флаг демонстрационного режима |
| `MOCK_PUBLISH_MODE` | `batch` | Режим публикации источника (`batch` / `stream`) |
| `MOCK_SEED` | `42` | Seed синтетического генератора |
| `MOCK_STREAM_MIN_SEC` / `MOCK_STREAM_MAX_SEC` | `5` / `30` | Интервал публикаций в `stream`-режиме |
| `COLLECTOR_INTERVAL_SEC` | `900` | Интервал планового сбора в секундах (15 мин по ТЗ) |
| `COLLECTOR_HTTP_TIMEOUT_SEC` | `5.0` | Общий таймаут вызова к Core API (`asyncio.timeout`: ожидание токена, HTTP-попытки и паузы ретраев) |
| `COLLECTOR_CONNECT_TIMEOUT_SEC` | `3.0` | Таймаут TCP-подключения на одну HTTP-попытку (`<= COLLECTOR_HTTP_TIMEOUT_SEC`) |
| `COLLECTOR_HEALTH_TIMEOUT_SEC` | `2.0` | Отдельный короткий таймаут readiness-пробы `/health/ready` |
| `COLLECTOR_RATE_LIMIT_RPS` | `10.0` | Ограничение исходящих запросов к данным в секунду (`AsyncTokenBucketRateLimiter`) |
| `COLLECTOR_RATE_LIMIT_BURST` | `10` | Допустимый всплеск (ёмкость token bucket) |
| `COLLECTOR_HTTP_MAX_RETRIES` | `2` | Число повторов для `429`/`502`/`503`/`504` и сетевых сбоев (с учётом `Retry-After`) |
| `COLLECTOR_RETRY_BACKOFF_SEC` | `0.25` | Базовая пауза экспоненциального backoff при повторах |
| `COLLECTOR_ADMIN_KEY` / `ADMIN_KEY` | пусто (выкл) | Ключ заголовка `X-Admin-Key` (без ключа служебные маршруты возвращают `404`) |
| `COLLECTOR_LOG_LEVEL` | `INFO` | Уровень логирования |

## Принципы безопасности и надёжности (НФТ-9, НФТ-15, Issue #102)

- **Только Core API**: прямой доступ к PostgreSQL в `collector` отсутствует — все данные запрашиваются по HTTP через `CoreApiClient` с общим таймаутом вызова `COLLECTOR_HTTP_TIMEOUT_SEC`, rate limiter (`app/rate_limit.py`) и ретраями с учётом `Retry-After`. Проба `/health/ready` использует отдельный короткий таймаут `COLLECTOR_HEALTH_TIMEOUT_SEC` (2 с) и выполняется вне лимита пользовательских запросов.
- **Защита секретов и `X-Admin-Key` (НФТ-1)**: зависимость `require_admin_key` (`app/security.py`) использует `hmac.compare_digest` и работает по принципу fail-closed (`404` при пустом ключе, `403` при неверном ключе); `ADMIN_KEY` и `REDIS_URL` скрыты из `repr(settings)` и логов.
- **XSS-гигиена**: принудительно включён `autoescape=True` в Jinja2, фильтр `|safe` не используется, внешние ссылки проверяются на схему `http`/`https`.
- **Понятные ошибки и пустые состояния**: ошибки валидации Core API (`422 {error, message}`), 404 и сетевая недоступность отображаются читаемым баннером без `Traceback` и сырого JSON.

## Синтетический mock-дамп (`app/mock_data.py`, ТЗ 3.4)

Детерминированный генератор `generate_mock_listings(count=550, seed=42)` формирует:

- **550 объявлений** (`seed-000001` … `seed-000550`, `source="mock"`);
- **5 стран** (`BY`, `RU`, `PL`, `KZ`, `GE`) и **10 городов** (`Minsk`, `Brest`, `Moscow`, `Saint Petersburg`, `Warsaw`, `Krakow`, `Astana`, `Almaty`, `Tbilisi`, `Batumi`), согласованных с миграцией `core-api/alembic/versions/0001_core_schema.py`;
- **7 валют** (`USD`, `BYN`, `RUB`, `PLN`, `EUR`, `KZT`, `GEL`) с точным пересчётом `price_usd` через `Decimal` и `ROUND_HALF_UP` (ТЗ 3.2).

## Локальный запуск и тесты

```bash
cd collector
pip install -r requirements-dev.txt
CORE_API_URL=http://localhost:8000 uvicorn app.main:app --port 8001
```

Проверка тестов и линта:

```bash
cd collector && pytest -v
ruff check collector && ruff format --check collector
bash scripts/qa/ui-headless.sh http://localhost:8001/ http://localhost:8001/item/1 "http://localhost:8001/?country=BY&city=UnknownCity"
```

См. также [чек-лист ручной проверки UI](../docs/qa/ui-manual-checklist.md).
