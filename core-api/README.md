# core-api

Python/FastAPI-сервис: объявления, поиск, справочники, кэш, transactional outbox, публикация событий в Redis Streams. Порт **8000**. Зона ответственности — Тимур.

Реализует ФТ-2.1–2.7 и НФТ-6/12. Контракты — [docs/contracts.md](../docs/contracts.md).

## Что есть сейчас

| Компонент (`app/`) | Статус |
|---|---|
| `main.py` | FastAPI-приложение: lifespan (движок БД + Redis), логирование, `/` |
| `health.py`, `health_models.py` | `GET /health` (200 ready / 200 degraded / 503), `/health/live`, `/health/ready` — семантика ФТ-2.7 |
| `config.py` | `DATABASE_URL` (приоритет) или `POSTGRES_*` части с %-экранированием (quote); `REDIS_URL`; `CORE_API_LOG_LEVEL` |
| `error_handlers.py` | Ошибки API в формате `{error, message}`, включая 422 (НФТ-12) |
| `listing_filters.py` | Валидация фильтров `GET /api/v1/listings` (deal_type, страна/город, цена, комнаты, площадь, source, sort, page/size); подключён к GET (PR #90) |
| `listings.py`, `postgres_listing_store.py`, `listing_store.py` | `POST /api/v1/listings` — 201 `{id, created:true}` / 200 `{id, created:false}`, дедуп по `(source, external_id)` (ФТ-2.1, PR #89); `GET /api/v1/listings` + `GET /api/v1/listings/{id}` — поиск/сортировка/пагинация (ФТ-2.2/2.3, PR #90); штатный запуск — только pg-стор схемы `core` (PR #95), in-memory стор — только для тестов |
| `listing_cache.py` | Redis-кэш выдачи `GET /api/v1/listings`: TTL 600 с (`CORE_API_CACHE_TTL_SECONDS`), ключ с учётом параметров и `cache:version`, инвалидация через outbox (PR #138; доработки — PR #174, issue #142) |
| `reference_data.py` | Справочники `GET /api/v1/countries`, `/cities`, `/sources`, `/currencies` (ФТ-2.4, PR #129) — notifier ждёт их через readiness |
| `outbox.py`, `listing_events.py` | Transactional outbox: объявление + задание одной транзакцией, фоновая публикация `XADD listings.new` (ФТ-2.5, PR #95; контракт — contracts.md §2) |
| `listing_body_limit.py` | Лимит размера тела POST (128 КБ), отказ в формате `{error, message}` |
| `redis_client.py`, `database.py`, `logging_setup.py` | Клиенты Redis/SQLAlchemy, настройка логов |
| `alembic/` | Миграции схемы `core`: `0001` схема (PR #81), `0002` роли per-service (PR #82), `0003` индексы/проверки (PR #132); дизайн в [docs/core-schema-draft.md](../docs/core-schema-draft.md) |

OpenAPI автоматически: `http://localhost:8000/docs`.

## Планируется

- Кэш списков: горячий путь, лимиты ключей, контракт `cache_invalidate` (issue #143).
- Надёжность pg-стора: CAST к типам колонок, ретраи 40001/40P01, upsert mode/event_id (issue #106).
- Интеграционный тест справочниковой валидации на реальном сторе (issue #108).

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `DATABASE_URL` | DSN целиком (`postgresql+asyncpg://...`); имеет приоритет над `POSTGRES_*` |
| `POSTGRES_HOST/PORT/USER/PASSWORD/DB` | Адрес по частям; значения %-экранируются |
| `REDIS_URL` | Адрес Redis (дефолт `redis://localhost:6379/0`) |
| `CORE_API_LOG_LEVEL` | Уровень логирования от `DEBUG` до `CRITICAL`. По умолчанию `INFO`. |
| `CORE_API_CACHE_TTL_SECONDS` | Срок хранения страницы выдачи `GET /api/v1/listings` в Redis, в секундах. По умолчанию `600`. |

## Запуск

```bash
# в составе стенда (из корня репо)
docker compose up --build

# локально
cd core-api
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

## Тесты

```bash
cd core-api && pytest
```

CI: `python-ci` (ruff + pytest), Alembic-джоба в workflow `migrations` (накат схемы на чистую базу).
