# Graph Report - real-estate-pro  (2026-11-29)

## Corpus Check
- 147 files · ~109,533 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 10, .example 1, .ini 1)

## Summary
- 2051 nodes · 5114 edges · 129 communities (102 shown, 27 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 734 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `534ea847`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.go
- ListingFilters
- testing.T
- asyncio
- core-api/app/main.py
- Notifier CI Workflow
- steps
- Bot
- Stream Consumer & Claim
- Telegram API Client
- Dependabot Config
- Compose Environment Vars
- Collector Requirements (TZ)
- Event Delivery & Notification Rules
- Team Process & Migrations
- Compose Logging
- Core API Listings (TZ)
- Client
- Compose Infrastructure
- Notifier Requirements (TZ)
- Team Ownership
- Core API Dependencies
- Compose Service Ordering
- Reference Data (TZ)
- Core API Concepts
- htmx.min.js
- Compose Healthchecks
- Collector Compose Service
- Deduplication Rules
- Notifier SQL Schema
- test_postgres_listing_store.py
- context.Context
- notifier
- Redis
- SECURITY.ru.md
- Russian Contributing Guide
- Contract Conventions
- Secrets via .env
- Compose Launch Requirement
- Git Process Requirement
- Browser Interface Requirement
- SQL Injection Protection
- Internal Network Isolation
- Healthcheck Orchestration
- External Call Timeouts
- Notifier Compose Service
- Russian README
- fakeRedis
- test_listing_store.py
- postgres
- ratelimit_test.go
- outbox.py
- main_test.go
- Event
- listings.py
- test_reference_data.py
- test_listings_http.py
- with
- CoreApiClient
- migrate.go
- ListingCreate
- parse_alter_table
- ui.py
- scripts/README.md
- main
- sync.Mutex
- DeferredJob
- Subscription
- test_ui.py
- dicts/client_test.go
- reference_data.py
- test_health.py
- json
- conftest.py
- 2. Сценарии
- docs-links.yml
- docs/README.md
- telegram/client.go
- Таблицы
- runConsumer
- test_config.py
- typing
- error_handlers.py
- db-backup
- environment
- sql-to-er.py
- test_lifespan.py
- listing_body_limit.py
- mock_data.py
- collector
- Runbook инцидентов — симптомы → диагноз → действия
- metrics.go
- parse_test.go
- Reaper
- test_listing_filters_http.py
- env
- pytest
- ParseEvent
- smoke-flow.sh
- Быстрый старт по схеме core — для разработчиков
- Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1)
- ci.yml
- pollOnce
- notifier-p95.sh — p95 доставки уведомлений (НФТ-11)
- test_error_handlers.py
- backup-loop.sh
- db-roles-setup
- CICD.md
- FormatEvent
- reaper_test.go
- core-api
- Резервное копирование и проверка восстановления
- Отчёт приёмочного замера НФТ-11 (p95 задержки доставки)
- on
- gen.py
- x-core-postgres
- Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой)
- .XRange
- db-roles-setup.sh
- Отчёт приёмочного замера НФТ-10 (p95 времени GET списка)
- python-ci.yml
- jobs
- strategy
- statusRecorder

## God Nodes (most connected - your core abstractions)
1. `ListingFilters` - 48 edges
2. `testEvent()` - 47 edges
3. `NewDispatcher()` - 37 edges
4. `NewMemory()` - 35 edges
5. `ListingCreate` - 34 edges
6. `re()` - 32 edges
7. `oe()` - 31 edges
8. `Event` - 30 edges
9. `PostgresListingStore` - 29 edges
10. `ae()` - 27 edges

## Surprising Connections (you probably didn't know these)
- `Дедупликация (ТЗ 3.3) — контракт для реализации` --references--> `content_hash()`  [INFERRED]
  docs/db-quickstart-for-devs.md → scripts/db/gen-analysis-data.py
- `S3. Полный поток (ТЗ 4.4)` --references--> `content_hash()`  [INFERRED]
  docs/qa/e2e-protocol.md → scripts/db/gen-analysis-data.py
- `Запросы (по contracts.md) и результаты` --references--> `content_hash()`  [INFERRED]
  docs/query-analysis.md → scripts/db/gen-analysis-data.py
- `Методика` --references--> `content_hash()`  [INFERRED]
  docs/query-analysis.md → scripts/db/gen-analysis-data.py
- `Наблюдение: диспетчер читает все подписки на каждое событие` --references--> `MatchAll()`  [INFERRED]
  docs/query-analysis.md → notifier/internal/model/subscription.go

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Поток данных листинга: Collector → Core API → outbox → Redis Stream → Notifier → Telegram** — docs_real_estate_pro_tz_collector, docs_contracts_post_api_v1_listings, docs_real_estate_pro_tz_transactional_outbox, docs_contracts_listings_new, docs_real_estate_pro_tz_notifier, docs_real_estate_pro_tz_telegram [EXTRACTED 1.00]
- **Listing delivery pipeline (collector -> core-api -> listings.new -> notifier -> Telegram)** — readme_collector, readme_core_api, readme_listings_new, readme_notifier, readme_telegram_bot_api [EXTRACTED 1.00]
- **Mock data ecosystem (adapters, modes, RawListing dump)** — readme_collector, readme_avito_api_adapter, readme_mock_adapter, readme_mock_modes, readme_rawlisting [EXTRACTED 1.00]
- **Надёжная доставка событий: outbox, pending/XAUTOCLAIM, DLQ, AOF, лимит уведомлений** — docs_real_estate_pro_tz_transactional_outbox, docs_real_estate_pro_tz_pending_ownership, docs_contracts_listings_dead, docs_real_estate_pro_tz_aof_durability, docs_contracts_notification_limit [EXTRACTED 1.00]
- **Required CI checks for merge (require-ci ruleset)** — contributing_ci_checks, contributing_require_ci, contributing_gitleaks, contributing_python_ci [EXTRACTED 1.00]
- **Многоуровневая дедупликация: Redis-хэш Collector → уникальность PostgreSQL → журнал уведомлений notifier** — docs_contracts_dedup_source_external_id, docs_real_estate_pro_tz_url_hash, docs_real_estate_pro_tz_dedup_urls, docs_real_estate_pro_tz_фт_3_5, docs_real_estate_pro_tz_exactly_once [INFERRED 0.85]

## Communities (129 total, 27 thin omitted)

### Community 0 - "main.go"
Cohesion: 0.20
Nodes (3): checkResult, DefaultCleanupInterval(), quarantineRow

### Community 1 - "ListingFilters"
Cohesion: 0.18
Nodes (18): ListingFilters, test_listing_filters_accept_nonempty_text(), test_listing_filters_accept_valid_bounds(), test_listing_filters_accept_valid_choices(), test_listing_filters_accept_valid_country(), test_listing_filters_accept_valid_location(), test_listing_filters_accept_valid_pagination(), test_listing_filters_accept_valid_ranges() (+10 more)

### Community 2 - "testing.T"
Cohesion: 0.06
Nodes (131): New(), newTestBot(), TestStartEnsuresUser(), TestStartSubscribeStopStartScenario(), TestStopDeletesUserAndReportsCount(), TestStopDropsDeferredJobs(), TestStopRemovesAllSubscriptions(), TestStopWithoutCleanerStillWorks() (+123 more)

### Community 3 - "asyncio"
Cohesion: 0.12
Nodes (17): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), check_dependencies(), check_postgres(), check_redis(), health_summary() (+9 more)

### Community 4 - "core-api/app/main.py"
Cohesion: 0.11
Nodes (9): create_db_engine(), _decimal_for_key(), listing_cache_key(), ListingPageCache, setup_logging(), lifespan(), root(), create_redis_client() (+1 more)

### Community 5 - "Notifier CI Workflow"
Cohesion: 0.06
Nodes (40): run, runs-on, steps, GITHUB_TOKEN, NOTIFIER_TEST_DSN, NOTIFIER_TEST_REDIS_ADDR, POSTGRES_DB, POSTGRES_PASSWORD (+32 more)

### Community 6 - "steps"
Cohesion: 0.46
Nodes (8): steps, steps, steps, name, run, uses, with, python-version

### Community 7 - "Bot"
Cohesion: 0.15
Nodes (6): Bot, ChatCleaner, stubValidator, Validator, Describe(), ChatCleaner

### Community 8 - "Stream Consumer & Claim"
Cohesion: 0.26
Nodes (4): isBusyGroup(), streamLenWarnState(), TestStreamLenWarnStateHysteresis(), Consumer

### Community 9 - "Telegram API Client"
Cohesion: 0.19
Nodes (6): API, fakeAPI, NewClient(), Client, Message, Update

### Community 10 - "Dependabot Config"
Cohesion: 0.12
Nodes (15): prefix, patterns, patterns, docker, github-actions, day, interval, updates (+7 more)

### Community 11 - "Compose Environment Vars"
Cohesion: 0.13
Nodes (24): environment, environment, environment, environment, ADMIN_KEY, CORE_API_CACHE_TTL_SECONDS, CORE_API_DB_PASSWORD, CORE_API_DB_USER (+16 more)

### Community 12 - "Collector Requirements (TZ)"
Cohesion: 0.15
Nodes (15): POST /collect/run (ручной импорт), MOCK_MODE и MOCK_PUBLISH_MODE (batch/stream), RawListing — общий внутренний формат Collector, 3.4 Mock и источники, 4.5 Устройство Collector (адаптеры, нормализатор, batch/stream), 4.6 Необязательный mock-сервер источника, collector (httpx, Jinja2, HTMX, порт 8001), Синтетический дамп RawListing (≥500 объектов, ≥5 стран, ≥10 городов) (+7 more)

### Community 13 - "Event Delivery & Notification Rules"
Cohesion: 0.18
Nodes (14): Consumer group notifier (XREADGROUP, XAUTOCLAIM, XACK), listings.dead — некорректный payload (DLQ), Событие listings.new (Core API → Redis Streams → Notifier), Лимит 30 уведомлений за скользящий час, POST /api/v1/listings (Collector → Core API), 3.6 Параметры (TTL, лимиты, интервалы, часовой пояс), 4.3 Redis Streams и outbox (публикация, чтение, подтверждение, Telegram, хранение), 4.4 Поток данных (Collector → core → XADD → notifier → Telegram) (+6 more)

### Community 14 - "Team Process & Migrations"
Cohesion: 0.22
Nodes (10): Alembic migrations (schema core), CI required checks (notifier lint/test, gitleaks, docker compose), Secrets via .env, gitleaks (secret leak detection), require-ci ruleset, SQL migrations (schema notifier), PR checklist (branch, contracts, migrations, schema isolation, secrets), Ilya Golubev (PostgreSQL schemas, migrations) (+2 more)

### Community 15 - "Compose Logging"
Cohesion: 0.27
Nodes (12): logging, logging, logging, logging, driver, options, logging, max-file (+4 more)

### Community 16 - "Core API Listings (TZ)"
Cohesion: 0.15
Nodes (14): GET /api/v1/listings (фильтры, сортировка, пагинация), GET /api/v1/listings/{id} (карточка), 3.5 Кэш (ключ с хэшем фильтров, TTL 600 с), 6.5 Границы ответственности команды, cache:version и инвалидация кэша, core-api (FastAPI, порт 8000), НФТ-10: p95 GET списка <300 мс с кэшем, <500 мс без, НФТ-12: Ошибки JSON API {error, message} (+6 more)

### Community 17 - "Client"
Cohesion: 0.18
Nodes (8): City, Client, Country, healthProber, fresh(), matchCity(), parallelProbe(), probeResult

### Community 18 - "Compose Infrastructure"
Cohesion: 0.11
Nodes (18): image, ports, restart, volumes, command, image, ports, restart (+10 more)

### Community 19 - "Notifier Requirements (TZ)"
Cohesion: 0.17
Nodes (12): 3.1 Объявление и валидация, 4.2 Данные PostgreSQL (схемы core и notifier), notifier (Go, go-redis, Telegram Bot API, порт 8080), PostgreSQL (схемы core и notifier, порт 5432), Redis (кэш, SET, Streams, порт 6379), Telegram Bot API (канал доставки уведомлений), НФТ-5: Volumes для PostgreSQL и Redis, НФТ-6: Миграции (Alembic core, SQL notifier) до готовности сервисов (+4 more)

### Community 20 - "Team Ownership"
Cohesion: 0.22
Nodes (10): AvitoApiAdapter, POST /collect/run (background batch collection), Collector (Python, httpx, Jinja2, HTMX, port 8001), content_hash (cross-source duplicate linking), Daniil Matveev (Go notifier, Telegram, Compose), Dima Budaev (UI, mock data, manual testing), MockAdapter, Mock publish modes (batch / stream) (+2 more)

### Community 21 - "Core API Dependencies"
Cohesion: 0.12
Nodes (14): python-ci workflow (ruff and tests), anyio 4.15.1, asyncpg 0.32.0, httpx2, pytest, FastAPI 0.162.0, opentelemetry-api 1.45.1, pydantic 2.14.1 (+6 more)

### Community 23 - "Compose Service Ordering"
Cohesion: 0.15
Nodes (14): build, depends_on, ports, restart, condition, db-roles-setup, redis, build (+6 more)

### Community 24 - "Reference Data (TZ)"
Cohesion: 0.24
Nodes (10): GET /api/v1/cities?country=BY, GET /api/v1/countries, GET /api/v1/currencies, GET /api/v1/sources, Курс rate_to_usd и округление ROUND_HALF_UP до целого USD, 3.2 Валюты и время (Decimal, NUMERIC, UTC/Europe/Minsk), 3.7 Справочники стран и городов, ФТ-1.3: Нормализация (USD, HTML, комнаты, справочники) (+2 more)

### Community 25 - "Core API Concepts"
Cohesion: 0.13
Nodes (17): redis (redis-py) 8.1.0, Consumer group delivery (XREADGROUP, XACK, XAUTOCLAIM), Core API (Python, FastAPI, SQLAlchemy, port 8000), listings.dead (dead-letter stream), POST /debug/event (X-Admin-Key protected demo event), Docker Compose orchestration, GET /api/v1/listings (search, sorting, pagination), GET /health (notifier health check) (+9 more)

### Community 26 - "htmx.min.js"
Cohesion: 0.08
Nodes (104): A(), ae(), ar(), at(), B(), be(), br(), bt() (+96 more)

### Community 27 - "Compose Healthchecks"
Cohesion: 0.50
Nodes (9): healthcheck, interval, retries, start_period, test, timeout, healthcheck, healthcheck (+1 more)

### Community 28 - "Collector Compose Service"
Cohesion: 0.29
Nodes (7): build, depends_on, ports, restart, condition, core-api, collector

### Community 29 - "Deduplication Rules"
Cohesion: 0.38
Nodes (7): Дедупликация по паре (source, external_id), 3.3 Дедупликация (url_hash, content_hash, dedup:urls), content_hash — связь «возможный дубль» между источниками, Redis SET dedup:urls, url_hash — SHA-256 от сериализации (source, external_id), ФТ-1.5: Redis-дедупликация Collector, ФТ-3.5: Журнал дедупликации уведомлений (user_id, listing_id)

### Community 30 - "Notifier SQL Schema"
Cohesion: 0.36
Nodes (7): notifications_log_deferred_idx, notifications_log_rate_idx, notifier.notifications_log, notifier.subscriptions, notifier.users, subscriptions_chat_id_idx, notifications_log_available_idx

### Community 31 - "test_postgres_listing_store.py"
Cohesion: 0.09
Nodes (33): build_content_hash(), build_url_hash(), CreateListingResult, ListingPriceMismatchError, ListingSearchResult, UnknownListingReferenceError, _get_listing(), PostgresListingStore (+25 more)

### Community 32 - "context.Context"
Cohesion: 0.11
Nodes (6): errStore, recordingStore, userGateStore, Memory, Postgres, Store

### Community 34 - "notifier"
Cohesion: 0.13
Nodes (13): HTTP, notifier, Запуск, Компоненты (`internal/`), Логи, Метрики, Миграции, Переменные окружения (+5 more)

### Community 36 - "SECURITY.ru.md"
Cohesion: 0.40
Nodes (4): Private vulnerability reporting, Политика безопасности, Сообщение об уязвимости, SECURITY.md (Security Policy)

### Community 50 - "test_listing_store.py"
Cohesion: 0.14
Nodes (19): _in_range(), InMemoryListingStore, _matches_filters(), build_listing_event(), OutboxEvent, StoredListing, anyio_backend(), listing() (+11 more)

### Community 51 - "postgres"
Cohesion: 0.07
Nodes (37): runs-on, services, steps, runs-on, services, steps, MIGRATION_TEST_DSN, POSTGRES_DB (+29 more)

### Community 52 - "ratelimit_test.go"
Cohesion: 0.10
Nodes (22): eventJSON, banDuration(), bucketKey(), NewPerMinute(), retryFor(), captureSlog(), TestAuthFailureBanProgressiveDoubles(), TestAuthFailuresBelowThresholdDoNotBan() (+14 more)

### Community 53 - "outbox.py"
Cohesion: 0.10
Nodes (15): invalidate_listings_cache(), _OutboxOperation, OutboxStore, publish_listing_event(), run_outbox_worker(), anyio_backend(), payload(), test_publish_listing_event_propagates_error_and_allows_retry() (+7 more)

### Community 54 - "main_test.go"
Cohesion: 0.13
Nodes (27): newMux(), newRequestID(), requestLogger(), captureSlog(), decodeHealth(), newDictsFake(), slogRecord(), TestBuildStoresDbModePgStack() (+19 more)

### Community 55 - "Event"
Cohesion: 0.13
Nodes (8): Event, noteRateLimited(), Dispatcher, Journal, journalKey, MemoryJournal, Sender, RateLimitError

### Community 56 - "listings.py"
Cohesion: 0.12
Nodes (13): ListingStore, create_listing(), DecimalJSONRequest, get_listing(), get_listing_store(), list_listings(), _listing_data(), ListingCreateResponse (+5 more)

### Community 57 - "test_reference_data.py"
Cohesion: 0.08
Nodes (3): upgrade(), anyio_backend(), references()

### Community 58 - "test_listings_http.py"
Cohesion: 0.10
Nodes (9): client(), payload(), redis_client(), test_created_listing_is_published_by_worker(), test_list_listings_filters_by_area(), test_list_listings_sorts_by_created_at(), test_listings_fall_back_when_redis_fails(), test_listings_fall_back_when_redis_times_out() (+1 more)

### Community 59 - "with"
Cohesion: 0.08
Nodes (24): runs-on, steps, concurrency, cancel-in-progress, group, jobs, build-and-deploy, name (+16 more)

### Community 60 - "CoreApiClient"
Cohesion: 0.15
Nodes (3): CoreApiClient, CoreApiError, lifespan()

### Community 61 - "migrate.go"
Cohesion: 0.16
Nodes (13): applied(), Apply(), migrationNames(), TestApplyOnEmptySchema(), TestApplyParallel(), TestMain(), TestVersionOfAndSort(), versionOf() (+5 more)

### Community 62 - "ListingCreate"
Cohesion: 0.17
Nodes (11): ListingCreate, ListingFields, payload(), test_invalid_value_is_rejected(), test_listing_photo_and_url_limits(), test_listing_text_limits(), test_minimal_listing_from_json(), test_optional_fields_accept_null() (+3 more)

### Community 63 - "parse_alter_table"
Cohesion: 0.20
Nodes (11): add_foreign_key(), entity_name(), Model, parse_alter_table(), parse_column(), parse_create_table(), parse_references(), parse_table_constraint() (+3 more)

### Community 64 - "ui.py"
Cohesion: 0.20
Nodes (11): city_options(), _clean_filter_params(), format_price(), get_core_client(), health_live(), health_ready(), listing_detail_page(), listings_page() (+3 more)

### Community 65 - "scripts/README.md"
Cohesion: 0.11
Nodes (11): coreapi-p95.sh script, psql_q(), notifier-p95.sh script, pgbench-run.sh script, backup.sh script, restore-verify.sh script, check(), ui-headless.sh script (+3 more)

### Community 66 - "main"
Cohesion: 0.11
Nodes (18): Connect(), dsnFromEnv(), quoteValue(), TestDsnFromEnv(), ConsumerName(), DefaultLenWarnThreshold(), DefaultWorkers(), TestConsumerName() (+10 more)

### Community 67 - "sync.Mutex"
Cohesion: 0.10
Nodes (8): blockingSender, hangingSender, Limiter, limiterKey, MemoryLimiter, mockLimiter, serialLimiter, slowSender

### Community 68 - "DeferredJob"
Cohesion: 0.20
Nodes (6): jobKey(), DeferredJob, DeferredQueue, MemoryQueue, mockQueue, PgQueue

### Community 69 - "Subscription"
Cohesion: 0.15
Nodes (9): Наблюдение: диспетчер читает все подписки на каждое событие, Subscription, MatchAll(), Recipients(), sameText(), collectSubscriptions(), derefStr(), scanSubscription() (+1 more)

### Community 70 - "test_ui.py"
Cohesion: 0.19
Nodes (9): _make_client(), _sample_listing(), test_detail_page_escapes_xss_and_blocks_unsafe_url(), test_detail_page_external_link_has_noopener_noreferrer(), handler(), test_listings_htmx_partial_returns_fragment_without_layout(), test_listings_page_renders_items_and_mock_badge(), handler() (+1 more)

### Community 71 - "dicts/client_test.go"
Cohesion: 0.19
Nodes (13): New(), newServer(), TestCachedHealthy(), TestCacheServesRepeatedCalls(), TestHealthy(), TestStaleCacheWhenCoreAPIDown(), TestUnavailableWithoutCache(), TestValidateAmbiguousBeatsLaterFetchFailure() (+5 more)

### Community 72 - "reference_data.py"
Cohesion: 0.21
Nodes (8): cities(), City, countries(), currencies(), Currency, NamedEntry, _rows(), sources()

### Community 73 - "test_health.py"
Cohesion: 0.17
Nodes (9): health_client(), test_dependency_check_timeout(), scenario(), hanging_operation(), test_health_summary(), test_probe_external_cancellation_propagates(), scenario(), test_ready() (+1 more)

### Community 74 - "json"
Cohesion: 0.24
Nodes (5): content_hash(), main(), _event_payload(), main(), main()

### Community 75 - "conftest.py"
Cohesion: 0.18
Nodes (6): run_alembic(), temporary_database(), _create_probe(), _lifecycle(), test_migrations_full_cycle(), _verify_schema()

### Community 76 - "2. Сценарии"
Cohesion: 0.12
Nodes (16): 0. Когда прогон возможен, 1. Предусловия, 2. Сценарии, 3. Критерии закрытия issue #20, 4. Инструменты, S10. Безопасность и ошибки (НФТ-1, 2, 3, 12), S1. Стартовая конфигурация, S2. Прямая публикация (без collector, доступен раньше остальных) (+8 more)

### Community 77 - "docs-links.yml"
Cohesion: 0.12
Nodes (15): runs-on, steps, jobs, check, name, on, pull_request, push (+7 more)

### Community 78 - "docs/README.md"
Cohesion: 0.19
Nodes (7): ER-диаграмма схемы core, ER-диаграмма схемы notifier, Как перегенерировать, Как перегенерировать, Схема notifier, docs, Правила изменений (ТЗ 6.5, кратко)

### Community 79 - "telegram/client.go"
Cohesion: 0.16
Nodes (5): ClientIP(), TestClientIPFromRemoteAddr(), retryAfterOf(), apiResponse, apiResponseParameters

### Community 80 - "Таблицы"
Cohesion: 0.14
Nodes (14): cities (ТЗ 3.7: уникальность города внутри страны), city_name_aliases (ТЗ 4.2: «таблица либо поле по решению Ильи» — выбрана таблица), countries (ТЗ 3.7), currencies (ТЗ 3.2: исходные курсы задаются миграциями), listing_duplicates (ТЗ 3.3: связь «возможный дубль», обе записи сохраняются), listing_photos (решение: отдельная таблица, не массив/JSONB), listings (ТЗ 3.1 + 3.3), outbox_events (ТЗ 4.3: transactional outbox, объявление + задание в одной транзакции) (+6 more)

### Community 81 - "runConsumer"
Cohesion: 0.22
Nodes (12): NewConsumer(), runConsumer(), TestConsumerDeadLetterOnBadPayload(), TestConsumerDeadLetterOnMissingData(), TestConsumerDeliversAndAcks(), TestConsumerGroupCreateFailureIsFatal(), TestConsumerKeepsPendingWhenDeadLetterFails(), TestConsumerKeepsPendingWhenHandlerFails() (+4 more)

### Community 82 - "test_config.py"
Cohesion: 0.15
Nodes (3): clean_settings_env(), test_database_url_rejects_wrong_driver(), test_database_url_validation_error_hides_password()

### Community 84 - "error_handlers.py"
Cohesion: 0.26
Nodes (4): http_error_handler(), internal_error_handler(), register_error_handlers(), validation_error_handler()

### Community 85 - "db-backup"
Cohesion: 0.15
Nodes (13): build, command, depends_on, restart, depends_on, entrypoint, image, restart (+5 more)

### Community 86 - "environment"
Cohesion: 0.15
Nodes (13): environment, BACKUP_AT, BACKUP_DIR, BACKUP_ON_START, BACKUP_VERIFY_DAY, PG_DB, PG_HOST, PG_PASSWORD (+5 more)

### Community 87 - "sql-to-er.py"
Cohesion: 0.23
Nodes (6): main(), parse_sql_text(), render(), split_statements(), split_top_level(), strip_comments()

### Community 90 - "mock_data.py"
Cohesion: 0.27
Nodes (5): CitySpec, compute_price_usd(), generate_mock_listings(), test_mock_dump_is_deterministic_and_prices_match_round_half_up(), test_mock_dump_meets_tz_3_4_thresholds()

### Community 91 - "collector"
Cohesion: 0.17
Nodes (10): collector, Локальный запуск и тесты, Принципы безопасности и надёжности (НФТ-9, НФТ-15, Issue #102), Реализованные маршруты (UI и health), Синтетический mock-дамп (`app/mock_data.py`, ТЗ 3.4), 1. Список объявлений (`GET /`), 2. Карточка объявления (`GET /item/{id}`), 3. Пустые результаты, ошибки API и XSS-гигиена (+2 more)

### Community 92 - "Runbook инцидентов — симптомы → диагноз → действия"
Cohesion: 0.17
Nodes (11): 1. Pending растёт (notifier не ест стрим), 2. Записи улетают в listings.dead, 3. Отложенные задания копятся (deferred растёт), 4. Core API отдаёт 500 на POST /api/v1/listings, 5. «Объявление не дошло до Telegram», 6. Notifier unhealthy / /health/ready 503, 7. Redis down, 8. Бэкап перестал обновляться (после PR #126) (+3 more)

### Community 93 - "metrics.go"
Cohesion: 0.17
Nodes (4): Handler(), TestHandlerServesMetrics(), instrument(), TestInstrumentCountsRequests()

### Community 94 - "parse_test.go"
Cohesion: 0.27
Nodes (11): ParseSubscription(), TestParseSubscription(), TestParseSubscriptionCityWithSpace(), TestParseSubscriptionErrors(), TestParseSubscriptionStudio(), baseEvent(), TestMatchAll(), TestRecipientsDedupsChats() (+3 more)

### Community 96 - "test_listing_filters_http.py"
Cohesion: 0.29
Nodes (6): client(), test_http_filters_defaults(), test_http_filters_explain_invalid_combinations(), test_http_filters_openapi_query_parameters(), test_http_filters_parse_query_parameters(), test_http_filters_return_validation_error()

### Community 97 - "env"
Cohesion: 0.22
Nodes (11): CORE_API_LOG_LEVEL, DATABASE_URL, MIGRATION_TEST_DSN, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_PORT, POSTGRES_USER (+3 more)

### Community 98 - "pytest"
Cohesion: 0.18
Nodes (11): pytest, image, options, ports, runs-on, services, image, options (+3 more)

### Community 99 - "ParseEvent"
Cohesion: 0.18
Nodes (10): int64OrZero(), isAlphaUpper2(), isHexDigit(), ParseEvent(), strOrEmpty(), validUUID(), TestEventMarshalJSONContractForm(), TestParseEventAddressNull() (+2 more)

### Community 100 - "smoke-flow.sh"
Cohesion: 0.40
Nodes (10): bad(), cleanup(), ok(), poll_count(), psql_q(), redis_cli(), redis_xlen(), smoke-flow.sh script (+2 more)

### Community 101 - "Быстрый старт по схеме core — для разработчиков"
Cohesion: 0.20
Nodes (10): Outbox (ТЗ 4.3), Быстрый старт по схеме core — для разработчиков, Дедупликация (ТЗ 3.3) — контракт для реализации, Деньги (ТЗ 3.2), Идентичности и массовая вставка (важно для дампа), Карта таблиц, Подъём базы, Роли (миграции 0002 и 0004) (+2 more)

### Community 102 - "Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1)"
Cohesion: 0.20
Nodes (10): Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1), Запросы (по contracts.md) и результаты, Как воспроизвести, Как воспроизвести, Методика, Наблюдение: available_at, Наблюдения (решить после реальных запросов, не менять молча), ПопBatch: была находка — уже внедрена (PR #72) (+2 more)

### Community 103 - "ci.yml"
Cohesion: 0.20
Nodes (9): concurrency, cancel-in-progress, group, name, on, pull_request, push, branches (+1 more)

### Community 104 - "pollOnce"
Cohesion: 0.29
Nodes (5): gaugeCounters, pollGauges(), pollOnce(), TestPollOnceSetsGauges(), TestPollOnceToleratesDeadRedis()

### Community 105 - "notifier-p95.sh — p95 доставки уведомлений (НФТ-11)"
Cohesion: 0.20
Nodes (9): coreapi-p95.sh — p95 времени GET списка (НФТ-10), notifier-p95.sh — p95 доставки уведомлений (НФТ-11), scripts/bench — бенчмарки, Замер «без кэша» (< 500 мс) — вручную, Ограничения, Переменные окружения, Предусловия, Что делает скрипт (+1 more)

### Community 107 - "backup-loop.sh"
Cohesion: 0.53
Nodes (8): dump(), log(), next_run(), prune(), backup-loop.sh script, verify_last_dump(), wait_for_pg(), weekly_copy()

### Community 108 - "db-roles-setup"
Cohesion: 0.25
Nodes (8): condition, depends_on, entrypoint, image, restart, volumes, core-migrations, db-roles-setup

### Community 109 - "CICD.md"
Cohesion: 0.25
Nodes (6): .github, Workflows ([workflows/](workflows/)), Заметки, Скрипты и конфиги, Pull request template, check-md-links.sh script

### Community 110 - "FormatEvent"
Cohesion: 0.25
Nodes (8): FormatEvent(), TestFormatEventGiantCurrencyUnconditionalTier(), TestFormatEventNewContract(), TestFormatEventNilAddressUnchanged(), TestFormatEventShortEventUnchanged(), TestFormatEventTruncatesGiantURL(), TestFormatEventTruncatesLongAddress(), truncateRunes()

### Community 111 - "reaper_test.go"
Cohesion: 0.50
Nodes (6): NewReaper(), TestReaperDeletesOnlyConfirmedBeforeMinPending(), TestReaperEmptyPendingUsesLastDelivered(), TestReaperNothingToCleanWhenGroupFresh(), TestReaperRaceNewPendingBetweenReads(), TestReaperSkipsAllWhenPendingAtHead()

### Community 112 - "core-api"
Cohesion: 0.29
Nodes (6): core-api, Запуск, Переменные окружения, Планируется, Тесты, Что есть сейчас

### Community 113 - "Резервное копирование и проверка восстановления"
Cohesion: 0.29
Nodes (7): Автоматическое расписание (db-backup, основной способ), Дамп, Проверка восстановления (обязательно для каждого дампа), Расписание и хранение, Резервное копирование и проверка восстановления, Ручной способ (хост), Что покрывается

### Community 114 - "Отчёт приёмочного замера НФТ-11 (p95 задержки доставки)"
Cohesion: 0.29
Nodes (6): Вердикт, Границы этого замера, Отклонения в ходе замера (зафиксировано для честности), Отчёт приёмочного замера НФТ-11 (p95 задержки доставки), Результат, Условия замера (НФТ-10: «фиксируются машина, состав данных и фильтры»)

### Community 115 - "on"
Cohesion: 0.29
Nodes (7): on, pull_request, push, workflow_dispatch, paths, branches, paths

### Community 117 - "x-core-postgres"
Cohesion: 0.33
Nodes (6): x-core-postgres, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_PORT, POSTGRES_USER

### Community 118 - "Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой)"
Cohesion: 0.33
Nodes (5): Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой), До демонстрации (подготовка, ~10 минут), Запасные ответы на вопросы комиссии, Кто что показывает, Порядок показа

### Community 120 - "db-roles-setup.sh"
Cohesion: 0.53
Nodes (5): check_pair(), check_role_name(), issue_password(), PGPASSWORD, db-roles-setup.sh script

### Community 121 - "Отчёт приёмочного замера НФТ-10 (p95 времени GET списка)"
Cohesion: 0.40
Nodes (5): Вердикт, Отклонения и границы (для честности), Отчёт приёмочного замера НФТ-10 (p95 времени GET списка), Результат, Условия замера (НФТ-10: «фиксируются машина, состав данных и фильтры»)

### Community 122 - "python-ci.yml"
Cohesion: 0.40
Nodes (4): concurrency, cancel-in-progress, group, name

### Community 123 - "jobs"
Cohesion: 0.40
Nodes (5): jobs, openapi-gate, ruff, runs-on, runs-on

### Community 124 - "strategy"
Cohesion: 0.50
Nodes (5): service, strategy, strategy, fail-fast, matrix

## Knowledge Gaps
- **61 isolated node(s):** `notifier`, `PGPASSWORD`, `4.6 Необязательный mock-сервер источника`, `НФТ-3: X-Admin-Key для /debug/*, /collect/run и статусов`, `ФТ-1.7: Веб-интерфейс Jinja2 + HTMX` (+56 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 585 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Схема notifier — анализ запросов (дополнение)` connect `Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1)` to `Subscription`?**
  _High betweenness centrality (0.330) - this node is a cross-community bridge._
- **Are the 9 inferred relationships involving `ListingFilters` (e.g. with `InMemoryListingStore` and `_matches_filters()`) actually correct?**
  _`ListingFilters` has 9 INFERRED edges - model-reasoned connections that need verification._
- **What connects `notifier`, `PGPASSWORD`, `4.6 Необязательный mock-сервер источника` to the rest of the system?**
  _61 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `testing.T` be split into smaller, more focused modules?**
  _Cohesion score 0.061296859169199594 - nodes in this community are weakly interconnected._
- **Why does `MatchAll()` connect `Subscription` to `main.go`, `parse_test.go`, `Event`?**
  _High betweenness centrality (0.330) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `testEvent()` (e.g. with `TestPgDispatcherRedeliveredOnceAfterDBFailure()` and `TestPgDispatcherDoubleDelivery()`) actually correct?**
  _`testEvent()` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Should `asyncio` be split into smaller, more focused modules?**
  _Cohesion score 0.12100840336134454 - nodes in this community are weakly interconnected._