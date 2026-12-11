# collector

Python/FastAPI/Jinja2/HTMX-сервис: конвейер сбора объявлений (адаптеры источника, нормализация, дедуп, доставка в Core API, планировщик и stream-режим — ФТ-1.1–1.8), веб-интерфейс каталога (ФТ-1.7, НФТ-15) и генератор синтетического mock-набора данных (ТЗ 3.4). Порт **8001**.

Зона ответственности — Дима Будаев (HTML/CSS/шаблоны, mock-данные, ручные проверки, документация) совместно с Тимуром (адаптеры, нормализация, доставка в Core API).

## Реализованные маршруты (UI, health и сбор)

| Маршрут | Назначение |
|---|---|
| `GET /` | Список объявлений с фильтрами ФТ-2.2 (`deal_type`, `country`, `city`, `price_min/max`, `rooms`, `area_min/max`, `source`, `sort`, `page`, `size`). При заголовке `HX-Request: true` отдаёт фрагмент `_listings_results.html`. |
| `GET /item/{id}`, `GET /listings/{id}` | Карточка объявления со всеми полями, явной пометкой `source=mock` и безопасной внешней ссылкой (`rel="noopener noreferrer"`). |
| `GET /ui/cities?country=XX` | HTMX-фрагмент зависимого списка городов для выбранной страны. |
| `GET /health`, `GET /health/live` | Liveness-проба сервиса (`200 OK`); `/health/live` дополнительно отражает несекретную конфигурацию (`mock_mode`, `mock_publish_mode`, `admin_enabled`). |
| `GET /health/ready` | Readiness-проба (НФТ-8): доступность Core API **и** Redis (`200` / `503`); справочники (`dicts`) отражаются в ответе, но готовность не валят — нормализация деградирует, а не останавливается. |
| `POST /collect/run` (ФТ-1.4, НФТ-3) | Ставит пакетный сбор в фон, возвращает `202 {run_id}`; активный запуск — `409`. Заголовок `X-Admin-Key` обязателен (fail-closed: пустой ключ — `404`, неверный — `403`). |
| `GET /collect/runs/{run_id}` (ФТ-1.4, НФТ-3) | Статус запуска: `running` / `completed` / `failed`, источник и признак подмены (`source_used`, `fallback_used`), счётчики (`fetched`, `created`, `duplicates`, `skipped_invalid`, `skipped_dedup`, `failed_delivery`, `rejected`, `not_processed`), причины пропусков (`reasons`), `error`. Хранятся последние 20 запусков. Тоже с `X-Admin-Key`. |

## Конфигурация и лимиты (ТЗ 3.6, НФТ-9, Issue #98)

Все параметры настраиваются через переменные окружения (при невалидном или неположительном значении сервис завершается на старте — fail-fast):

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `CORE_API_URL` | `http://core-api:8000` | Базовый URL Core API (`http`/`https`) |
| `MOCK_SOURCE_URL` | `http://mock-avito:8002` | Базовый URL mock-сервера `mock-avito` — источник при `MOCK_MODE=true`. Пустое значение — сервер не задан, источник только встроенный дамп |
| `MOCK_MODE` | `true` | Выбирает источник (ФТ-1.2): `true` — mock-сервер, без него встроенный дамп; `false` — внешний источник, без него mock. Флаг режима выводится в `/health` и баннере UI |
| `MOCK_PUBLISH_MODE` | `batch` | Режим публикации источника (`batch` / `stream`) и режим работы collector: `batch` — сбор по расписанию, `stream` — потоковый опрос, расписание отключено |
| `MOCK_SEED` | `42` | Seed синтетического генератора (общий с mock-avito) и встроенного stream-генератора |
| `MOCK_STREAM_MIN_SEC` / `MOCK_STREAM_MAX_SEC` | `5` / `30` | Интервал публикаций в `stream`-режиме (и пауза между stream-итерациями collector) |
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
| `MOCK_DUMP_PATH` | `data/mock_dump.json` | Дамп RawListing для `MockAdapter` (последний уровень цепочки источников) |
| `CORE_API_MAX_RETRIES` | `5` | Повторы доставки после начальной попытки (ФТ-1.6; экспонента 1–30 с, `Retry-After`) |
| `SOURCE_API_URL` / `SOURCE_API_TOKEN` | пусто (= не заданы) | Реквизиты внешнего источника при `MOCK_MODE=false` (НФТ-1); без них — запись об ошибке в логе и переход на mock (ФТ-1.2). Compose передаёт их пустыми строками — это допустимо |

## Принципы безопасности и надёжности (НФТ-9, НФТ-15, Issue #102)

- **Только Core API**: прямой доступ к PostgreSQL в `collector` отсутствует — все данные запрашиваются по HTTP через `CoreApiClient` с общим таймаутом вызова `COLLECTOR_HTTP_TIMEOUT_SEC`, rate limiter (`app/rate_limit.py`) и ретраями с учётом `Retry-After`. Проба `/health/ready` использует отдельный короткий таймаут `COLLECTOR_HEALTH_TIMEOUT_SEC` (2 с) и выполняется вне лимита пользовательских запросов.
- **Запросы к источнику**: конвейер сбора ходит в источник (`MOCK_SOURCE_URL` или `SOURCE_API_URL`) тем же таймаутом и отдельным token bucket с пределами `COLLECTOR_RATE_LIMIT_RPS`/`COLLECTOR_RATE_LIMIT_BURST` — по одному токену на страницу.
- **Токен внешнего источника**: `SOURCE_API_TOKEN` уходит только в `Authorization: Bearer` по адресу `SOURCE_API_URL`; mock-серверу заголовок не ставится, токен скрыт из `repr(settings)`.
- **Защита секретов и `X-Admin-Key` (НФТ-1)**: зависимость `require_admin_key` (`app/security.py`) использует `hmac.compare_digest` и работает по принципу fail-closed (`404` при пустом ключе, `403` при неверном ключе); `ADMIN_KEY`, `SOURCE_API_TOKEN` и `REDIS_URL` скрыты из `repr(settings)` и логов.
- **XSS-гигиена**: принудительно включён `autoescape=True` в Jinja2, фильтр `|safe` не используется, внешние ссылки проверяются на схему `http`/`https`.
- **Понятные ошибки и пустые состояния**: ошибки валидации Core API (`422 {error, message}`), 404 и сетевая недоступность отображаются читаемым баннером без `Traceback` и сырого JSON.

## Синтетический mock-дамп (`app/mock_data.py`, ТЗ 3.4)

Детерминированный генератор `generate_mock_listings(count=550, seed=42)` формирует:

- **550 объявлений** (`seed-000001` … `seed-000550`, `source="mock"`);
- **5 стран** (`BY`, `RU`, `PL`, `KZ`, `GE`) и **10 городов** (`Minsk`, `Brest`, `Moscow`, `Saint Petersburg`, `Warsaw`, `Krakow`, `Astana`, `Almaty`, `Tbilisi`, `Batumi`), согласованных с миграцией `core-api/alembic/versions/0001_core_schema.py`;
- **7 валют** (`USD`, `BYN`, `RUB`, `PLN`, `EUR`, `KZT`, `GEL`) с точным пересчётом `price_usd` через `Decimal` и `ROUND_HALF_UP` (ТЗ 3.2).

Тот же дамп лежит в `data/mock_dump.json` — его читает `MockAdapter`, последний уровень цепочки источников (см. ниже). ID дампа стабильны между импортами (ФТ-1.8); ID записей встроенного stream-генератора имеют префикс `gen-` и с дампом не пересекаются.

## Конвейер сбора (ФТ-1.1–1.8)

```
источник (внешний API → mock-сервер → встроенный дамп)
    → адаптер → RawListing → normalize → ListingPayload
    → Redis-дедуп (SET dedup:urls) → POST /api/v1/listings (retry ФТ-1.6)
    → 200/201 → дедуп помечен
```

- **Адаптеры** (`app/adapters/`): общий интерфейс — `fetch() → list[RawListing]` (полный набор, пагинация источника скрыта) и `fetch_new()` (записи новее предыдущей выборки, для потокового режима), ФТ-1.1. `AvitoApiAdapter` работает с поверхностью `GET /search/listings` (contracts.md, раздел 4): внешний API — с `Authorization: Bearer` и `source=avito`, mock-сервер — без токена и с `source=mock`. Записи без ID или с некорректными полями пропускаются с причиной в логе. `MockAdapter` читает встроенный дамп.
- **Цепочка источников** (ФТ-1.2): `MOCK_MODE=false` — внешний API, затем mock-сервер, затем встроенный дамп; `MOCK_MODE=true` — mock-сервер, затем встроенный дамп. Отказ источника (сетевая ошибка, таймаут, любой код отказа) — переход на следующий уровень с одной записью в логе на смену состояния и признаком `fallback_used` у запуска. Без реквизитов внешнего источника сервис пишет об ошибке и работает на mock. Записи встроенного дампа и mock-сервера имеют `source=mock` и пересекающиеся ID `seed-NNNNNN`: объявление, созданное от одного из них, вторым считается уже обработанным — поля существующей записи не обновляются.
- **Нормализация** (`app/normalize.py`, ФТ-1.3): цена в USD с сохранением исходных цены и валюты (ТЗ 3.2), комнаты/площадь/HTML, проверка по справочникам Core API (ФТ-2.4); неполные записи пропускаются с причиной в логе и реестре запусков. Без справочников проходят только записи в USD.
- **Дедуп** (`app/dedup.py`, ФТ-1.5): Redis `SET dedup:urls`, член множества — `url_hash` из contracts.md (ТЗ 3.3); хэш помечается только после `200/201`; отказ Redis не ломает отправку (НФТ-7) — дубликаты отсекает Core API.
- **Доставка** (`app/publisher.py`, ФТ-1.6): до 5 повторов при сети/429/5xx, экспонента 1–30 с с учётом `Retry-After`; прочие `4xx` не повторяются. После исчерпания повторов цикл останавливается со статусом `failed` (остаток — в `not_processed`): слать его в недоступный API нет смысла, недоставленное не помечается в дедупе и уйдёт повторным запуском.
- **Планировщик** (`app/runner.py`, ФТ-1.4/1.8): batch — цикл сразу после старта и далее каждые `COLLECTOR_INTERVAL_SEC` (15 мин по ТЗ); stream — одна итерация раз в 5–30 с, планировщик отключён, ручной импорт всего набора (`POST /collect/run`) остаётся доступным. Параллельные циклы не допускаются (`409`): тик расписания и stream-итерация пропускаются, пока идёт активный цикл.
- **Останов сервиса**: активный цикл получает 5 с на завершение, затем отменяется и фиксируется как `failed` («остановлен при завершении сервиса»); недоставленное обрабатывается повторным запуском.

## Локальный запуск и тесты

```bash
cd collector
pip install -r requirements-dev.txt
# Источник — встроенный дамп: MOCK_SOURCE_URL пуст, mock-сервер не нужен.
CORE_API_URL=http://localhost:8000 MOCK_SOURCE_URL= uvicorn app.main:app --port 8001
```

Проверка тестов и линта:

```bash
cd collector && pytest -v
ruff check collector && ruff format --check collector
bash scripts/qa/ui-headless.sh http://localhost:8001/ http://localhost:8001/item/1 "http://localhost:8001/?country=BY&city=UnknownCity"
```

См. также [чек-лист ручной проверки UI](../docs/qa/ui-manual-checklist.md).
