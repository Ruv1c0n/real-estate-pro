# Graph Report - real-estate-pro  (2026-11-29)

## Corpus Check
- 143 files · ~101,341 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 10, .example 1, .ini 1)

## Summary
- 1957 nodes · 4906 edges · 112 communities (90 shown, 22 thin omitted)
- Extraction: 85% EXTRACTED · 15% INFERRED · 0% AMBIGUOUS · INFERRED: 718 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a741fa7b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.go
- ListingFilters
- Subscription
- test_health.py
- test_listing_filters_http.py
- Notifier CI Workflow
- steps
- testing.T
- Stream Consumer & Claim
- Telegram API Client
- Dependabot Config
- Compose Environment Vars
- Collector Requirements (TZ)
- Event Delivery & Notification Rules
- Team Process & Migrations
- Compose Logging
- Core API Listings (TZ)
- ratelimit_test.go
- Compose Infrastructure
- Notifier Requirements (TZ)
- Team Ownership
- Core API Dependencies
- htmx.min.js
- Compose Service Ordering
- Reference Data (TZ)
- Core API Concepts
- Notifier Concepts
- Compose Healthchecks
- Collector Compose Service
- Deduplication Rules
- Notifier SQL Schema
- Python Dev Tooling
- Redis Compose Service
- notifier
- sql-to-er.py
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
- context.Context
- test_postgres_listing_store.py
- core-api/app/main.py
- test_listing_store.py
- postgres_test.go
- listings.py
- Event
- asyncio
- fakeRedis
- test_listings_http.py
- test_outbox.py
- event.go
- ui.py
- scripts/README.md
- postgres
- bot_test.go
- main_test.go
- migrate.go
- test_ui.py
- dicts/client_test.go
- ListingCreate
- 2. Сценарии
- docs-links.yml
- CoreApiClient
- db-roles-setup
- docs/README.md
- DeferredJob
- typing
- Таблицы
- graphify-pages.yml
- test_config.py
- collector/app/main.py
- collector
- Reaper
- with
- steps
- env
- pytest
- ratelimit.go
- smoke-flow.sh
- Быстрый старт по схеме core — для разработчиков
- ci.yml
- go_pkg_strings
- notifier-p95.sh — p95 доставки уведомлений (НФТ-11)
- CICD.md
- pydantic
- core-api
- Отчёт приёмочного замера НФТ-11 (p95 задержки доставки)
- on
- on
- x-core-postgres
- Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой)
- db-roles-setup.sh
- Feature branch workflow
- Settings
- Резервное копирование и проверка восстановления
- Отчёт приёмочного замера НФТ-10 (p95 времени GET списка)
- python-ci.yml
- jobs
- strategy

## God Nodes (most connected - your core abstractions)
1. `ListingFilters` - 48 edges
2. `testEvent()` - 47 edges
3. `NewDispatcher()` - 37 edges
4. `NewMemory()` - 35 edges
5. `ListingCreate` - 34 edges
6. `re()` - 32 edges
7. `oe()` - 31 edges
8. `PostgresListingStore` - 29 edges
9. `Event` - 29 edges
10. `ae()` - 27 edges

## Surprising Connections (you probably didn't know these)
- `Наблюдение: диспетчер читает все подписки на каждое событие` --references--> `MatchAll()`  [INFERRED]
  docs/query-analysis.md → notifier/internal/model/subscription.go
- `Дедупликация (ТЗ 3.3) — контракт для реализации` --references--> `content_hash()`  [INFERRED]
  docs/db-quickstart-for-devs.md → scripts/db/gen-analysis-data.py
- `S3. Полный поток (ТЗ 4.4)` --references--> `content_hash()`  [INFERRED]
  docs/qa/e2e-protocol.md → scripts/db/gen-analysis-data.py
- `Запросы (по contracts.md) и результаты` --references--> `content_hash()`  [INFERRED]
  docs/query-analysis.md → scripts/db/gen-analysis-data.py
- `Методика` --references--> `content_hash()`  [INFERRED]
  docs/query-analysis.md → scripts/db/gen-analysis-data.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Поток данных листинга: Collector → Core API → outbox → Redis Stream → Notifier → Telegram** — docs_real_estate_pro_tz_collector, docs_contracts_post_api_v1_listings, docs_real_estate_pro_tz_transactional_outbox, docs_contracts_listings_new, docs_real_estate_pro_tz_notifier, docs_real_estate_pro_tz_telegram [EXTRACTED 1.00]
- **Listing delivery pipeline (collector -> core-api -> listings.new -> notifier -> Telegram)** — readme_collector, readme_core_api, readme_listings_new, readme_notifier, readme_telegram_bot_api [EXTRACTED 1.00]
- **Mock data ecosystem (adapters, modes, RawListing dump)** — readme_collector, readme_avito_api_adapter, readme_mock_adapter, readme_mock_modes, readme_rawlisting [EXTRACTED 1.00]
- **Надёжная доставка событий: outbox, pending/XAUTOCLAIM, DLQ, AOF, лимит уведомлений** — docs_real_estate_pro_tz_transactional_outbox, docs_real_estate_pro_tz_pending_ownership, docs_contracts_listings_dead, docs_real_estate_pro_tz_aof_durability, docs_contracts_notification_limit [EXTRACTED 1.00]
- **Required CI checks for merge (require-ci ruleset)** — contributing_ci_checks, contributing_require_ci, contributing_gitleaks, contributing_python_ci [EXTRACTED 1.00]
- **Многоуровневая дедупликация: Redis-хэш Collector → уникальность PostgreSQL → журнал уведомлений notifier** — docs_contracts_dedup_source_external_id, docs_real_estate_pro_tz_url_hash, docs_real_estate_pro_tz_dedup_urls, docs_real_estate_pro_tz_фт_3_5, docs_real_estate_pro_tz_exactly_once [INFERRED 0.85]

## Communities (112 total, 22 thin omitted)

### Community 0 - "main.go"
Cohesion: 0.11
Nodes (20): checkResult, Connect(), dsnFromEnv(), quoteValue(), TestDsnFromEnv(), ConsumerName(), DefaultLenWarnThreshold(), DefaultWorkers() (+12 more)

### Community 1 - "ListingFilters"
Cohesion: 0.22
Nodes (18): ListingFilters, test_listing_filters_accept_nonempty_text(), test_listing_filters_accept_valid_bounds(), test_listing_filters_accept_valid_choices(), test_listing_filters_accept_valid_country(), test_listing_filters_accept_valid_location(), test_listing_filters_accept_valid_pagination(), test_listing_filters_accept_valid_ranges() (+10 more)

### Community 2 - "Subscription"
Cohesion: 0.08
Nodes (12): Bot, ChatCleaner, stubValidator, Validator, Subscription, Describe(), Recipients(), sameText() (+4 more)

### Community 3 - "test_health.py"
Cohesion: 0.08
Nodes (11): health_client(), test_dependency_check_timeout(), scenario(), hanging_operation(), test_health_summary(), test_probe_external_cancellation_propagates(), scenario(), test_ready() (+3 more)

### Community 4 - "test_listing_filters_http.py"
Cohesion: 0.05
Nodes (20): http_error_handler(), internal_error_handler(), register_error_handlers(), validation_error_handler(), ListingBodyLimit, cities(), City, countries() (+12 more)

### Community 5 - "Notifier CI Workflow"
Cohesion: 0.06
Nodes (40): run, runs-on, steps, GITHUB_TOKEN, NOTIFIER_TEST_DSN, NOTIFIER_TEST_REDIS_ADDR, POSTGRES_DB, POSTGRES_PASSWORD (+32 more)

### Community 6 - "steps"
Cohesion: 0.46
Nodes (8): steps, steps, steps, name, run, uses, with, python-version

### Community 7 - "testing.T"
Cohesion: 0.06
Nodes (114): New(), newTestBot(), TestStartEnsuresUser(), TestStartSubscribeStopStartScenario(), TestStopDeletesUserAndReportsCount(), TestStopDropsDeferredJobs(), TestStopRemovesAllSubscriptions(), TestStopWithoutCleanerStillWorks() (+106 more)

### Community 8 - "Stream Consumer & Claim"
Cohesion: 0.10
Nodes (5): isBusyGroup(), NewConsumer(), Consumer, Handler, Redis

### Community 9 - "Telegram API Client"
Cohesion: 0.17
Nodes (6): API, fakeAPI, NewClient(), Client, Message, Update

### Community 10 - "Dependabot Config"
Cohesion: 0.14
Nodes (14): prefix, patterns, patterns, docker, github-actions, day, interval, updates (+6 more)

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
Cohesion: 0.36
Nodes (8): Alembic migrations (schema core), Secrets via .env, SQL migrations (schema notifier), Pull request template, PR checklist (branch, contracts, migrations, schema isolation, secrets), POST /api/v1/listings, PostgreSQL (schemas core and notifier, port 5432), RawListing (internal data format)

### Community 15 - "Compose Logging"
Cohesion: 0.20
Nodes (14): build, logging, ports, restart, logging, driver, options, logging (+6 more)

### Community 16 - "Core API Listings (TZ)"
Cohesion: 0.15
Nodes (14): GET /api/v1/listings (фильтры, сортировка, пагинация), GET /api/v1/listings/{id} (карточка), 3.5 Кэш (ключ с хэшем фильтров, TTL 600 с), 6.5 Границы ответственности команды, cache:version и инвалидация кэша, core-api (FastAPI, порт 8000), НФТ-10: p95 GET списка <300 мс с кэшем, <500 мс без, НФТ-12: Ошибки JSON API {error, message} (+6 more)

### Community 17 - "ratelimit_test.go"
Cohesion: 0.06
Nodes (30): City, Client, Country, eventJSON, healthProber, fresh(), matchCity(), banDuration() (+22 more)

### Community 18 - "Compose Infrastructure"
Cohesion: 0.17
Nodes (11): image, ports, restart, volumes, services, postgres, volumes, pgdata (+3 more)

### Community 19 - "Notifier Requirements (TZ)"
Cohesion: 0.17
Nodes (12): 3.1 Объявление и валидация, 4.2 Данные PostgreSQL (схемы core и notifier), notifier (Go, go-redis, Telegram Bot API, порт 8080), PostgreSQL (схемы core и notifier, порт 5432), Redis (кэш, SET, Streams, порт 6379), Telegram Bot API (канал доставки уведомлений), НФТ-5: Volumes для PostgreSQL и Redis, НФТ-6: Миграции (Alembic core, SQL notifier) до готовности сервисов (+4 more)

### Community 20 - "Team Ownership"
Cohesion: 0.22
Nodes (9): AvitoApiAdapter, POST /collect/run (background batch collection), Collector (Python, httpx, Jinja2, HTMX, port 8001), Daniil Matveev (Go notifier, Telegram, Compose), Dima Budaev (UI, mock data, manual testing), Ilya Golubev (PostgreSQL schemas, migrations), MockAdapter, Mock publish modes (batch / stream) (+1 more)

### Community 21 - "Core API Dependencies"
Cohesion: 0.18
Nodes (10): anyio 4.15.1, asyncpg 0.32.0, FastAPI 0.162.0, opentelemetry-api 1.45.1, pydantic 2.14.1, pydantic-settings 2.16.1, python-dotenv 1.2.4, SQLAlchemy[asyncio] 2.1.6 (+2 more)

### Community 22 - "htmx.min.js"
Cohesion: 0.08
Nodes (104): A(), ae(), ar(), at(), B(), be(), br(), bt() (+96 more)

### Community 23 - "Compose Service Ordering"
Cohesion: 0.22
Nodes (10): depends_on, condition, db-roles-setup, redis, build, depends_on, ports, restart (+2 more)

### Community 24 - "Reference Data (TZ)"
Cohesion: 0.24
Nodes (10): GET /api/v1/cities?country=BY, GET /api/v1/countries, GET /api/v1/currencies, GET /api/v1/sources, Курс rate_to_usd и округление ROUND_HALF_UP до целого USD, 3.2 Валюты и время (Decimal, NUMERIC, UTC/Europe/Minsk), 3.7 Справочники стран и городов, ФТ-1.3: Нормализация (USD, HTML, комнаты, справочники) (+2 more)

### Community 25 - "Core API Concepts"
Cohesion: 0.20
Nodes (9): content_hash (cross-source duplicate linking), Core API (Python, FastAPI, SQLAlchemy, port 8000), listings.dead (dead-letter stream), POST /debug/event (X-Admin-Key protected demo event), GET /api/v1/listings (search, sorting, pagination), Listing cache (TTL 600s, cache:version, stale-after-Redis-failure), GET /api/v1/listings/{id} (listing card), listings.new event (Redis Streams) (+1 more)

### Community 26 - "Notifier Concepts"
Cohesion: 0.25
Nodes (9): redis (redis-py) 8.1.0, Consumer group delivery (XREADGROUP, XACK, XAUTOCLAIM), Docker Compose orchestration, GET /health (notifier health check), Notifier (Go, go-redis, Telegram Bot API, port 8080), Rate limits and deferral (10 subscriptions, 30 notifications/hour, defer to PostgreSQL), Redis 7+ (cache, dedup, Streams, port 6379), Telegram Bot API (+1 more)

### Community 27 - "Compose Healthchecks"
Cohesion: 0.50
Nodes (9): healthcheck, interval, retries, start_period, test, timeout, healthcheck, healthcheck (+1 more)

### Community 28 - "Collector Compose Service"
Cohesion: 0.25
Nodes (8): build, depends_on, logging, ports, restart, condition, core-api, collector

### Community 29 - "Deduplication Rules"
Cohesion: 0.38
Nodes (7): Дедупликация по паре (source, external_id), 3.3 Дедупликация (url_hash, content_hash, dedup:urls), content_hash — связь «возможный дубль» между источниками, Redis SET dedup:urls, url_hash — SHA-256 от сериализации (source, external_id), ФТ-1.5: Redis-дедупликация Collector, ФТ-3.5: Журнал дедупликации уведомлений (user_id, listing_id)

### Community 30 - "Notifier SQL Schema"
Cohesion: 0.36
Nodes (7): notifications_log_deferred_idx, notifications_log_rate_idx, notifier.notifications_log, notifier.subscriptions, notifier.users, subscriptions_chat_id_idx, notifications_log_available_idx

### Community 31 - "Python Dev Tooling"
Cohesion: 0.40
Nodes (4): python-ci workflow (ruff and tests), httpx2, pytest, ruff 0.17.3

### Community 32 - "Redis Compose Service"
Cohesion: 0.33
Nodes (6): command, image, ports, restart, volumes, redis

### Community 34 - "notifier"
Cohesion: 0.15
Nodes (11): HTTP, notifier, Запуск, Компоненты (`internal/`), Миграции, Переменные окружения, Статус, Тесты (+3 more)

### Community 35 - "sql-to-er.py"
Cohesion: 0.05
Nodes (39): run_alembic(), temporary_database(), _create_probe(), _lifecycle(), test_migrations_full_cycle(), _verify_schema(), Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1), Запросы (по contracts.md) и результаты (+31 more)

### Community 36 - "SECURITY.ru.md"
Cohesion: 0.40
Nodes (4): Private vulnerability reporting, Политика безопасности, Сообщение об уязвимости, SECURITY.md (Security Policy)

### Community 49 - "context.Context"
Cohesion: 0.12
Nodes (5): errStore, recordingStore, ChatCleaner, Limiter, mockLimiter

### Community 50 - "test_postgres_listing_store.py"
Cohesion: 0.09
Nodes (32): build_content_hash(), build_url_hash(), CreateListingResult, ListingPriceMismatchError, UnknownListingReferenceError, _get_listing(), PostgresListingStore, anyio_backend() (+24 more)

### Community 51 - "core-api/app/main.py"
Cohesion: 0.06
Nodes (9): upgrade(), create_db_engine(), _decimal_for_key(), setup_logging(), lifespan(), root(), create_redis_client(), anyio_backend() (+1 more)

### Community 52 - "test_listing_store.py"
Cohesion: 0.11
Nodes (22): _in_range(), InMemoryListingStore, _matches_filters(), build_listing_event(), OutboxEvent, ListingFields, ListingSearchResult, StoredListing (+14 more)

### Community 53 - "postgres_test.go"
Cohesion: 0.13
Nodes (32): baseEvent(), TestEventMarshalJSONContractForm(), TestMatchAll(), TestRecipientsDedupsChats(), TestSubscriptionMatches(), Int64Ptr(), IntPtr(), collectSubscriptions() (+24 more)

### Community 54 - "listings.py"
Cohesion: 0.09
Nodes (13): ListingPageCache, ListingStore, create_listing(), DecimalJSONRequest, get_listing(), get_listing_store(), list_listings(), _listing_data() (+5 more)

### Community 55 - "Event"
Cohesion: 0.11
Nodes (8): Event, MatchAll(), logRateLimited(), Dispatcher, Journal, journalKey, MemoryJournal, Sender

### Community 56 - "asyncio"
Cohesion: 0.12
Nodes (17): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), check_dependencies(), check_postgres(), check_redis(), health_summary() (+9 more)

### Community 57 - "fakeRedis"
Cohesion: 0.10
Nodes (19): inRange(), runConsumer(), TestConsumerDeadLetterOnBadPayload(), TestConsumerDeadLetterOnMissingData(), TestConsumerDeliversAndAcks(), TestConsumerGroupCreateFailureIsFatal(), TestConsumerKeepsPendingWhenDeadLetterFails(), TestConsumerKeepsPendingWhenHandlerFails() (+11 more)

### Community 58 - "test_listings_http.py"
Cohesion: 0.09
Nodes (12): listing_cache_key(), client(), payload(), redis_client(), test_create_returns_422_for_unknown_reference(), test_created_listing_is_published_by_worker(), test_list_listings_filters_by_area(), test_list_listings_sorts_by_created_at() (+4 more)

### Community 59 - "test_outbox.py"
Cohesion: 0.12
Nodes (14): invalidate_listings_cache(), _OutboxOperation, OutboxStore, publish_listing_event(), run_outbox_worker(), anyio_backend(), payload(), test_publish_listing_event_propagates_error_and_allows_retry() (+6 more)

### Community 60 - "event.go"
Cohesion: 0.18
Nodes (11): int64OrZero(), isAlphaUpper2(), isHexDigit(), ParseEvent(), strOrEmpty(), validUUID(), TestParseEventAddressNull(), TestParseEventRejects() (+3 more)

### Community 61 - "ui.py"
Cohesion: 0.20
Nodes (11): city_options(), _clean_filter_params(), format_price(), get_core_client(), health_live(), health_ready(), listing_detail_page(), listings_page() (+3 more)

### Community 62 - "scripts/README.md"
Cohesion: 0.11
Nodes (11): coreapi-p95.sh script, psql_q(), notifier-p95.sh script, pgbench-run.sh script, backup.sh script, restore-verify.sh script, check(), ui-headless.sh script (+3 more)

### Community 63 - "postgres"
Cohesion: 0.11
Nodes (19): runs-on, services, runs-on, services, POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, jobs (+11 more)

### Community 64 - "bot_test.go"
Cohesion: 0.18
Nodes (11): FormatEvent(), TestFormatEventGiantCurrencyUnconditionalTier(), TestFormatEventNewContract(), TestFormatEventNilAddressUnchanged(), TestFormatEventShortEventUnchanged(), TestFormatEventTruncatesGiantURL(), TestFormatEventTruncatesLongAddress(), truncateRunes() (+3 more)

### Community 65 - "main_test.go"
Cohesion: 0.26
Nodes (16): newMux(), decodeHealth(), newDictsFake(), TestBuildStoresDbModePgStack(), TestDebugEventBruteForceTriggersBan(), TestDebugEventDisabledWithoutAdminKey(), TestDebugEventRateLimitedBeforeAuth(), TestDebugEventUnauthorizedAttemptIsLogged() (+8 more)

### Community 66 - "migrate.go"
Cohesion: 0.18
Nodes (13): applied(), Apply(), migrationNames(), TestApplyOnEmptySchema(), TestApplyParallel(), TestMain(), TestVersionOfAndSort(), versionOf() (+5 more)

### Community 67 - "test_ui.py"
Cohesion: 0.19
Nodes (9): _make_client(), _sample_listing(), test_detail_page_escapes_xss_and_blocks_unsafe_url(), test_detail_page_external_link_has_noopener_noreferrer(), handler(), test_listings_htmx_partial_returns_fragment_without_layout(), test_listings_page_renders_items_and_mock_badge(), handler() (+1 more)

### Community 68 - "dicts/client_test.go"
Cohesion: 0.19
Nodes (13): New(), newServer(), TestCachedHealthy(), TestCacheServesRepeatedCalls(), TestHealthy(), TestStaleCacheWhenCoreAPIDown(), TestUnavailableWithoutCache(), TestValidateAmbiguousBeatsLaterFetchFailure() (+5 more)

### Community 69 - "ListingCreate"
Cohesion: 0.24
Nodes (10): ListingCreate, payload(), test_invalid_value_is_rejected(), test_listing_photo_and_url_limits(), test_listing_text_limits(), test_minimal_listing_from_json(), test_optional_fields_accept_null(), test_photos_preserve_order_in_json() (+2 more)

### Community 70 - "2. Сценарии"
Cohesion: 0.12
Nodes (16): 0. Когда прогон возможен, 1. Предусловия, 2. Сценарии, 3. Критерии закрытия issue #20, 4. Инструменты, S10. Безопасность и ошибки (НФТ-1, 2, 3, 12), S1. Стартовая конфигурация, S2. Прямая публикация (без collector, доступен раньше остальных) (+8 more)

### Community 71 - "docs-links.yml"
Cohesion: 0.12
Nodes (15): runs-on, steps, jobs, check, name, on, pull_request, push (+7 more)

### Community 73 - "db-roles-setup"
Cohesion: 0.13
Nodes (15): build, command, condition, depends_on, restart, depends_on, entrypoint, image (+7 more)

### Community 74 - "docs/README.md"
Cohesion: 0.19
Nodes (7): ER-диаграмма схемы core, ER-диаграмма схемы notifier, Как перегенерировать, Как перегенерировать, Схема notifier, docs, Правила изменений (ТЗ 6.5, кратко)

### Community 75 - "DeferredJob"
Cohesion: 0.26
Nodes (5): jobKey(), DeferredJob, DeferredQueue, mockQueue, PgQueue

### Community 76 - "typing"
Cohesion: 0.23
Nodes (5): CitySpec, compute_price_usd(), generate_mock_listings(), test_mock_dump_is_deterministic_and_prices_match_round_half_up(), test_mock_dump_meets_tz_3_4_thresholds()

### Community 77 - "Таблицы"
Cohesion: 0.14
Nodes (14): cities (ТЗ 3.7: уникальность города внутри страны), city_name_aliases (ТЗ 4.2: «таблица либо поле по решению Ильи» — выбрана таблица), countries (ТЗ 3.7), currencies (ТЗ 3.2: исходные курсы задаются миграциями), listing_duplicates (ТЗ 3.3: связь «возможный дубль», обе записи сохраняются), listing_photos (решение: отдельная таблица, не массив/JSONB), listings (ТЗ 3.1 + 3.3), outbox_events (ТЗ 4.3: transactional outbox, объявление + задание в одной транзакции) (+6 more)

### Community 78 - "graphify-pages.yml"
Cohesion: 0.14
Nodes (13): runs-on, concurrency, cancel-in-progress, group, jobs, build-and-deploy, name, on (+5 more)

### Community 79 - "test_config.py"
Cohesion: 0.15
Nodes (3): clean_settings_env(), test_database_url_rejects_wrong_driver(), test_database_url_validation_error_hides_password()

### Community 81 - "collector"
Cohesion: 0.17
Nodes (10): collector, Локальный запуск и тесты, Принципы безопасности и надёжности (НФТ-9, НФТ-15, Issue #102), Реализованные маршруты (UI и health), Синтетический mock-дамп (`app/mock_data.py`, ТЗ 3.4), 1. Список объявлений (`GET /`), 2. Карточка объявления (`GET /item/{id}`), 3. Пустые результаты, ошибки API и XSS-гигиена (+2 more)

### Community 83 - "with"
Cohesion: 0.18
Nodes (11): steps, name, run, uses, with, commit_message, github_token, keep_files (+3 more)

### Community 84 - "steps"
Cohesion: 0.27
Nodes (11): steps, steps, MIGRATION_TEST_DSN, steps, env, name, run, uses (+3 more)

### Community 85 - "env"
Cohesion: 0.22
Nodes (11): CORE_API_LOG_LEVEL, DATABASE_URL, MIGRATION_TEST_DSN, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_PORT, POSTGRES_USER (+3 more)

### Community 86 - "pytest"
Cohesion: 0.18
Nodes (11): pytest, image, options, ports, runs-on, services, image, options (+3 more)

### Community 88 - "smoke-flow.sh"
Cohesion: 0.40
Nodes (10): bad(), cleanup(), ok(), poll_count(), psql_q(), redis_cli(), redis_xlen(), smoke-flow.sh script (+2 more)

### Community 89 - "Быстрый старт по схеме core — для разработчиков"
Cohesion: 0.20
Nodes (10): Outbox (ТЗ 4.3), Быстрый старт по схеме core — для разработчиков, Дедупликация (ТЗ 3.3) — контракт для реализации, Деньги (ТЗ 3.2), Идентичности и массовая вставка (важно для дампа), Карта таблиц, Подъём базы, Роли (миграции 0002 и 0004) (+2 more)

### Community 90 - "ci.yml"
Cohesion: 0.20
Nodes (9): concurrency, cancel-in-progress, group, name, on, pull_request, push, branches (+1 more)

### Community 91 - "go_pkg_strings"
Cohesion: 0.31
Nodes (5): ParseSubscription(), TestParseSubscription(), TestParseSubscriptionCityWithSpace(), TestParseSubscriptionErrors(), TestParseSubscriptionStudio()

### Community 92 - "notifier-p95.sh — p95 доставки уведомлений (НФТ-11)"
Cohesion: 0.20
Nodes (9): coreapi-p95.sh — p95 времени GET списка (НФТ-10), notifier-p95.sh — p95 доставки уведомлений (НФТ-11), scripts/bench — бенчмарки, Замер «без кэша» (< 500 мс) — вручную, Ограничения, Переменные окружения, Предусловия, Что делает скрипт (+1 more)

### Community 93 - "CICD.md"
Cohesion: 0.22
Nodes (6): .github, Workflows ([workflows/](workflows/)), Заметки, Скрипты и конфиги, version, check-md-links.sh script

### Community 95 - "core-api"
Cohesion: 0.29
Nodes (6): core-api, Запуск, Переменные окружения, Планируется, Тесты, Что есть сейчас

### Community 96 - "Отчёт приёмочного замера НФТ-11 (p95 задержки доставки)"
Cohesion: 0.29
Nodes (6): Вердикт, Границы этого замера, Отклонения в ходе замера (зафиксировано для честности), Отчёт приёмочного замера НФТ-11 (p95 задержки доставки), Результат, Условия замера (НФТ-10: «фиксируются машина, состав данных и фильтры»)

### Community 97 - "on"
Cohesion: 0.29
Nodes (7): on, pull_request, push, workflow_dispatch, paths, branches, paths

### Community 98 - "on"
Cohesion: 0.29
Nodes (7): on, pull_request, push, workflow_dispatch, paths, branches, paths

### Community 99 - "x-core-postgres"
Cohesion: 0.33
Nodes (6): x-core-postgres, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_PORT, POSTGRES_USER

### Community 100 - "Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой)"
Cohesion: 0.33
Nodes (5): Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой), До демонстрации (подготовка, ~10 минут), Запасные ответы на вопросы комиссии, Кто что показывает, Порядок показа

### Community 101 - "db-roles-setup.sh"
Cohesion: 0.53
Nodes (5): check_pair(), check_role_name(), issue_password(), PGPASSWORD, db-roles-setup.sh script

### Community 102 - "Feature branch workflow"
Cohesion: 0.40
Nodes (3): CI required checks (notifier lint/test, gitleaks, docker compose), gitleaks (secret leak detection), require-ci ruleset

### Community 104 - "Резервное копирование и проверка восстановления"
Cohesion: 0.40
Nodes (5): Дамп, Проверка восстановления (обязательно для каждого дампа), Расписание и хранение, Резервное копирование и проверка восстановления, Что покрывается

### Community 105 - "Отчёт приёмочного замера НФТ-10 (p95 времени GET списка)"
Cohesion: 0.40
Nodes (5): Вердикт, Отклонения и границы (для честности), Отчёт приёмочного замера НФТ-10 (p95 времени GET списка), Результат, Условия замера (НФТ-10: «фиксируются машина, состав данных и фильтры»)

### Community 106 - "python-ci.yml"
Cohesion: 0.40
Nodes (4): concurrency, cancel-in-progress, group, name

### Community 107 - "jobs"
Cohesion: 0.40
Nodes (5): jobs, openapi-gate, ruff, runs-on, runs-on

### Community 108 - "strategy"
Cohesion: 0.50
Nodes (5): service, strategy, strategy, fail-fast, matrix

## Knowledge Gaps
- **61 isolated node(s):** `notifier`, `PGPASSWORD`, `4.6 Необязательный mock-сервер источника`, `НФТ-3: X-Admin-Key для /debug/*, /collect/run и статусов`, `ФТ-1.7: Веб-интерфейс Jinja2 + HTMX` (+56 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 545 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **22 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1)` connect `sql-to-er.py` to `docs/README.md`?**
  _High betweenness centrality (0.367) - this node is a cross-community bridge._
- **Are the 9 inferred relationships involving `ListingFilters` (e.g. with `InMemoryListingStore` and `_matches_filters()`) actually correct?**
  _`ListingFilters` has 9 INFERRED edges - model-reasoned connections that need verification._
- **What connects `notifier`, `PGPASSWORD`, `4.6 Необязательный mock-сервер источника` to the rest of the system?**
  _61 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `main.go` be split into smaller, more focused modules?**
  _Cohesion score 0.10852713178294573 - nodes in this community are weakly interconnected._
- **Why does `MatchAll()` connect `Event` to `Subscription`, `sql-to-er.py`, `event.go`, `postgres_test.go`?**
  _High betweenness centrality (0.364) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `testEvent()` (e.g. with `TestPgDispatcherRedeliveredOnceAfterDBFailure()` and `TestPgDispatcherDoubleDelivery()`) actually correct?**
  _`testEvent()` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Should `Subscription` be split into smaller, more focused modules?**
  _Cohesion score 0.08084163898117387 - nodes in this community are weakly interconnected._