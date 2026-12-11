# Graph Report - real-estate-pro  (2026-12-11)

## Corpus Check
- 159 files · ~116,845 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: (none) 11, .example 1, .ini 1)

## Summary
- 2402 nodes · 6164 edges · 144 communities (113 shown, 31 thin omitted)
- Extraction: 86% EXTRACTED · 14% INFERRED · 0% AMBIGUOUS · INFERRED: 874 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6cbc2758`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.go
- Core API Config & Filters
- context.Context
- health.py
- error_handlers.py
- Notifier CI Workflow
- steps
- Bot
- Stream Consumer & Claim
- InlineKeyboardMarkup
- Dependabot Config
- Compose Environment Vars
- Collector Requirements (TZ)
- Event Delivery & Notification Rules
- Team Process & Migrations
- Compose Logging
- Core API Listings (TZ)
- Client
- services
- Notifier Requirements (TZ)
- Team Ownership
- Core API Dependencies
- core-api
- Reference Data (TZ)
- Core API Concepts
- Notifier Concepts
- Compose Healthchecks
- Collector Compose Service
- Deduplication Rules
- Notifier SQL Schema
- Python Dev Tooling
- Redis Compose Service
- Project Documentation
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
- .Validate
- collector/app/static/htmx.min.js
- mock-avito/app/static/htmx.min.js
- test_postgres_listing_store.py
- notify_test.go
- testing.T
- sql-to-er.py
- listings.py
- mustAddUser
- postgres
- outbox.py
- interactive_test.go
- gen-analysis-data.py
- test_listings_http.py
- AsyncTokenBucketRateLimiter
- Event
- asyncio
- test_listing_store.py
- mock-avito/app/main.py
- ListingCreate
- main_test.go
- admin.py
- test_ui.py
- test_admin.py
- test_stream.py
- scripts/README.md
- ui.py
- environment
- consumer_test.go
- CoreApiClient
- migrate.go
- DeferredJob
- test_listing_filters_http.py
- dicts/client_test.go
- generator.py
- reference_data.py
- test_health.py
- 2. Сценарии
- db-roles-setup
- docs/README.md
- Таблицы
- decimal
- Settings
- collector
- listing_body_limit.py
- sqlalchemy
- Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1)
- telegram/client_test.go
- fakeRedis
- env.py
- test_lifespan.py
- mock_data.py
- graphify-pages.yml
- env
- pytest
- smoke-flow.sh
- Быстрый старт по схеме core — для разработчиков
- ci.yml
- notifier-p95.sh — p95 доставки уведомлений (НФТ-11)
- fastapi
- test_chaos.py
- CICD.md
- docs-links.yml
- collector/tests/test_config.py
- New
- mock-avito
- Reaper
- reaper_test.go
- notifier
- collector/app/main.py
- core-api
- Отчёт приёмочного замера НФТ-11 (p95 задержки доставки)
- on
- steps
- with
- on
- mock-avito
- Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой)
- .XRange
- db-roles-setup.sh
- Feature branch workflow
- Settings
- postgres
- Резервное копирование и проверка восстановления
- Отчёт приёмочного замера НФТ-10 (p95 времени GET списка)
- python-ci.yml
- jobs
- strategy
- test_dicts_sync.py

## God Nodes (most connected - your core abstractions)
1. `ListingFilters` - 53 edges
2. `testEvent()` - 47 edges
3. `Bot` - 43 edges
4. `NewDispatcher()` - 37 edges
5. `NewMemory()` - 37 edges
6. `ListingCreate` - 34 edges
7. `re()` - 32 edges
8. `re()` - 32 edges
9. `oe()` - 31 edges
10. `oe()` - 31 edges

## Surprising Connections (you probably didn't know these)
- `Наблюдение: диспетчер читает все подписки на каждое событие` --references--> `MatchAll()`  [INFERRED]
  docs/query-analysis.md → notifier/internal/model/subscription.go
- `Конфигурация и лимиты (ТЗ 3.6, НФТ-9, Issue #98)` --references--> `AsyncTokenBucketRateLimiter`  [INFERRED]
  collector/README.md → collector/app/rate_limit.py
- `Событие listings.new (Core API → Redis Streams → Notifier)` --shares_data_with--> `Redis (кэш, SET, Streams, порт 6379)`  [INFERRED]
  docs/contracts.md → docs/Real_Estate_Pro_TZ.pdf
- `ФТ-3.7: GET /health notifier и POST /debug/event` --references--> `Событие listings.new (Core API → Redis Streams → Notifier)`  [INFERRED]
  docs/Real_Estate_Pro_TZ.pdf → docs/contracts.md
- `ФТ-3.5: Журнал дедупликации уведомлений (user_id, listing_id)` --semantically_similar_to--> `Дедупликация по паре (source, external_id)`  [INFERRED] [semantically similar]
  docs/Real_Estate_Pro_TZ.pdf → docs/contracts.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Поток данных листинга: Collector → Core API → outbox → Redis Stream → Notifier → Telegram** — docs_real_estate_pro_tz_collector, docs_contracts_post_api_v1_listings, docs_real_estate_pro_tz_transactional_outbox, docs_contracts_listings_new, docs_real_estate_pro_tz_notifier, docs_real_estate_pro_tz_telegram [EXTRACTED 1.00]
- **Listing delivery pipeline (collector -> core-api -> listings.new -> notifier -> Telegram)** — readme_collector, readme_core_api, readme_listings_new, readme_notifier, readme_telegram_bot_api [EXTRACTED 1.00]
- **Mock data ecosystem (adapters, modes, RawListing dump)** — readme_collector, readme_avito_api_adapter, readme_mock_adapter, readme_mock_modes, readme_rawlisting [EXTRACTED 1.00]
- **Надёжная доставка событий: outbox, pending/XAUTOCLAIM, DLQ, AOF, лимит уведомлений** — docs_real_estate_pro_tz_transactional_outbox, docs_real_estate_pro_tz_pending_ownership, docs_contracts_listings_dead, docs_real_estate_pro_tz_aof_durability, docs_contracts_notification_limit [EXTRACTED 1.00]
- **Required CI checks for merge (require-ci ruleset)** — contributing_ci_checks, contributing_require_ci, contributing_gitleaks, contributing_python_ci [EXTRACTED 1.00]
- **Многоуровневая дедупликация: Redis-хэш Collector → уникальность PostgreSQL → журнал уведомлений notifier** — docs_contracts_dedup_source_external_id, docs_real_estate_pro_tz_url_hash, docs_real_estate_pro_tz_dedup_urls, docs_real_estate_pro_tz_фт_3_5, docs_real_estate_pro_tz_exactly_once [INFERRED 0.85]

## Communities (144 total, 31 thin omitted)

### Community 0 - "main.go"
Cohesion: 0.12
Nodes (16): checkResult, Connect(), dsnFromEnv(), quoteValue(), TestDsnFromEnv(), int64OrZero(), isAlphaUpper2(), isHexDigit() (+8 more)

### Community 1 - "Core API Config & Filters"
Cohesion: 0.09
Nodes (27): listing_cache_key(), ListingFilters, clean_settings_env(), test_database_url_rejects_wrong_driver(), test_database_url_validation_error_hides_password(), test_zero_cache_ttl_is_rejected(), test_listing_cache_key_distinguishes_pages_and_filters(), test_listing_cache_key_normalizes_equivalent_decimals() (+19 more)

### Community 2 - "context.Context"
Cohesion: 0.06
Nodes (15): errStore, recordingStore, Subscription, sameText(), collectSubscriptions(), derefStr(), scanSubscription(), Компоненты (`internal/`) (+7 more)

### Community 3 - "health.py"
Cohesion: 0.21
Nodes (13): check_dependencies(), check_postgres(), check_redis(), health_summary(), live(), DependencyState, HealthChecks, HealthReport (+5 more)

### Community 4 - "error_handlers.py"
Cohesion: 0.14
Nodes (5): http_error_handler(), internal_error_handler(), register_error_handlers(), validation_error_handler(), client()

### Community 5 - "Notifier CI Workflow"
Cohesion: 0.06
Nodes (40): run, runs-on, steps, GITHUB_TOKEN, NOTIFIER_TEST_DSN, NOTIFIER_TEST_REDIS_ADDR, POSTGRES_DB, POSTGRES_PASSWORD (+32 more)

### Community 6 - "steps"
Cohesion: 0.46
Nodes (8): steps, steps, steps, name, run, uses, with, python-version

### Community 7 - "Bot"
Cohesion: 0.10
Nodes (26): Bot, ChatCleaner, createFailure, pricePreset, subscriptionWizard, wizardCallback, wizardStep, Describe() (+18 more)

### Community 8 - "Stream Consumer & Claim"
Cohesion: 0.18
Nodes (7): isBusyGroup(), NewConsumer(), streamLenWarnState(), TestStreamLenWarnStateHysteresis(), Consumer, Handler, Redis

### Community 9 - "InlineKeyboardMarkup"
Cohesion: 0.15
Nodes (6): API, CallbackQuery, Client, InlineKeyboardMarkup, Message, Update

### Community 10 - "Dependabot Config"
Cohesion: 0.14
Nodes (14): prefix, patterns, patterns, docker, github-actions, day, interval, updates (+6 more)

### Community 11 - "Compose Environment Vars"
Cohesion: 0.15
Nodes (22): environment, environment, environment, ADMIN_KEY, CORE_API_CACHE_TTL_SECONDS, CORE_API_DB_PASSWORD, CORE_API_DB_USER, CORE_API_LOG_LEVEL (+14 more)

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
Nodes (14): logging, driver, options, logging, build, logging, ports, restart (+6 more)

### Community 16 - "Core API Listings (TZ)"
Cohesion: 0.15
Nodes (14): GET /api/v1/listings (фильтры, сортировка, пагинация), GET /api/v1/listings/{id} (карточка), 3.5 Кэш (ключ с хэшем фильтров, TTL 600 с), 6.5 Границы ответственности команды, cache:version и инвалидация кэша, core-api (FastAPI, порт 8000), НФТ-10: p95 GET списка <300 мс с кэшем, <500 мс без, НФТ-12: Ошибки JSON API {error, message} (+6 more)

### Community 17 - "Client"
Cohesion: 0.09
Nodes (14): City, Client, Country, eventJSON, healthProber, fresh(), matchCity(), retryAfterOf() (+6 more)

### Community 18 - "services"
Cohesion: 0.14
Nodes (13): services, volumes, mock-avito-state, pgdata, redisdata, x-core-postgres, POSTGRES_DB, POSTGRES_HOST (+5 more)

### Community 19 - "Notifier Requirements (TZ)"
Cohesion: 0.17
Nodes (12): 3.1 Объявление и валидация, 4.2 Данные PostgreSQL (схемы core и notifier), notifier (Go, go-redis, Telegram Bot API, порт 8080), PostgreSQL (схемы core и notifier, порт 5432), Redis (кэш, SET, Streams, порт 6379), Telegram Bot API (канал доставки уведомлений), НФТ-5: Volumes для PostgreSQL и Redis, НФТ-6: Миграции (Alembic core, SQL notifier) до готовности сервисов (+4 more)

### Community 20 - "Team Ownership"
Cohesion: 0.22
Nodes (9): AvitoApiAdapter, POST /collect/run (background batch collection), Collector (Python, httpx, Jinja2, HTMX, port 8001), Daniil Matveev (Go notifier, Telegram, Compose), Dima Budaev (UI, mock data, manual testing), Ilya Golubev (PostgreSQL schemas, migrations), MockAdapter, Mock publish modes (batch / stream) (+1 more)

### Community 21 - "Core API Dependencies"
Cohesion: 0.18
Nodes (10): anyio 4.15.1, asyncpg 0.32.0, FastAPI 0.162.0, opentelemetry-api 1.45.1, pydantic 2.14.1, pydantic-settings 2.16.1, python-dotenv 1.2.4, SQLAlchemy[asyncio] 2.1.6 (+2 more)

### Community 23 - "core-api"
Cohesion: 0.20
Nodes (11): build, depends_on, logging, ports, restart, condition, db-roles-setup, redis (+3 more)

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
Cohesion: 0.51
Nodes (10): healthcheck, interval, retries, start_period, test, timeout, healthcheck, healthcheck (+2 more)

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

### Community 34 - "Project Documentation"
Cohesion: 0.40
Nodes (3): docs/contracts.md (inter-service contracts), MIT License, Real_Estate_Pro_TZ.pdf (requirements spec)

### Community 36 - "SECURITY.ru.md"
Cohesion: 0.40
Nodes (4): Private vulnerability reporting, Политика безопасности, Сообщение об уязвимости, SECURITY.md (Security Policy)

### Community 49 - ".Validate"
Cohesion: 0.33
Nodes (3): mutableValidator, stubValidator, Validator

### Community 50 - "collector/app/static/htmx.min.js"
Cohesion: 0.08
Nodes (104): A(), ae(), ar(), at(), B(), be(), br(), bt() (+96 more)

### Community 51 - "mock-avito/app/static/htmx.min.js"
Cohesion: 0.08
Nodes (104): A(), ae(), ar(), at(), B(), be(), br(), bt() (+96 more)

### Community 52 - "test_postgres_listing_store.py"
Cohesion: 0.06
Nodes (40): _in_range(), _matches_filters(), build_listing_event(), OutboxEvent, ListingFields, CreateListingResult, ListingPriceMismatchError, ListingSearchResult (+32 more)

### Community 53 - "notify_test.go"
Cohesion: 0.14
Nodes (54): TestPgDispatcherDoubleDelivery(), NewDispatcher(), NewMemoryJournal(), NewMemoryLimiter(), newBlockingSender(), newMockJournal(), newTestDispatcher(), queueLen() (+46 more)

### Community 54 - "testing.T"
Cohesion: 0.10
Nodes (51): FormatEvent(), TestFormatEventGiantCurrencyUnconditionalTier(), TestFormatEventNewContract(), TestFormatEventNilAddressUnchanged(), TestFormatEventShortEventUnchanged(), TestFormatEventTruncatesGiantURL(), TestFormatEventTruncatesLongAddress(), TestStartSubscribeStopStartScenario() (+43 more)

### Community 55 - "sql-to-er.py"
Cohesion: 0.09
Nodes (18): test_cyrillic_and_html_in_data(), add_foreign_key(), entity_name(), main(), Model, parse_alter_table(), parse_column(), parse_create_table() (+10 more)

### Community 56 - "listings.py"
Cohesion: 0.08
Nodes (15): ListingPageCache, ListingStore, create_listing(), DecimalJSONRequest, get_listing(), get_listing_page_cache(), get_listing_store(), list_listings() (+7 more)

### Community 57 - "mustAddUser"
Cohesion: 0.16
Nodes (39): TestPgDispatcherRedeliveredOnceAfterDBFailure(), NewPgJournal(), logRowCount(), mustAddUser(), newTestJournal(), resetTestDB(), TestPgJournalPayloadRoundTrip(), TestPgJournalRecordReason() (+31 more)

### Community 58 - "postgres"
Cohesion: 0.07
Nodes (37): runs-on, services, steps, runs-on, services, steps, MIGRATION_TEST_DSN, POSTGRES_DB (+29 more)

### Community 59 - "outbox.py"
Cohesion: 0.11
Nodes (16): invalidate_listings_cache(), _OutboxOperation, OutboxStore, publish_listing_event(), run_outbox_worker(), anyio_backend(), payload(), test_publish_listing_event_propagates_error_and_allows_retry() (+8 more)

### Community 60 - "interactive_test.go"
Cohesion: 0.15
Nodes (31): callbackAnswer, fakeAPI, newTestBot(), buttonFrom(), callbackUpdate(), click(), clickCallback(), clickOn() (+23 more)

### Community 61 - "gen-analysis-data.py"
Cohesion: 0.10
Nodes (13): build_content_hash(), build_url_hash(), run_alembic(), temporary_database(), _apply_notifier_sql(), _create_probe(), _lifecycle(), test_migrations_full_cycle() (+5 more)

### Community 62 - "test_listings_http.py"
Cohesion: 0.07
Nodes (11): client(), payload(), redis_client(), test_create_returns_422_for_unknown_reference(), test_created_listing_is_published_by_worker(), test_list_listings_filters_by_area(), test_list_listings_sorts_by_created_at(), test_listings_bypasses_cache_outside_cacheable_pagination() (+3 more)

### Community 63 - "AsyncTokenBucketRateLimiter"
Cohesion: 0.08
Nodes (10): AsyncTokenBucketRateLimiter, test_core_client_check_health_bypasses_rate_limiter_and_uses_short_timeout(), test_core_client_does_not_retry_422_validation_error(), test_core_client_retries_429_with_retry_after_cap(), fake_sleep(), handler(), test_core_client_retries_timeout_and_raises_504(), test_core_client_total_timeout_includes_rate_limiter_wait() (+2 more)

### Community 64 - "Event"
Cohesion: 0.14
Nodes (8): Event, Recipients(), logRateLimited(), blockingSender, Dispatcher, Journal, journalKey, MemoryJournal

### Community 65 - "asyncio"
Cohesion: 0.12
Nodes (5): _decimal_for_key(), setup_logging(), lifespan(), root(), create_redis_client()

### Community 66 - "test_listing_store.py"
Cohesion: 0.19
Nodes (13): InMemoryListingStore, anyio_backend(), listing(), test_concurrent_duplicates_create_one_listing_and_event(), test_create_saves_listing_and_event(), test_duplicate_preserves_original_listing_and_event(), test_event_build_failure_does_not_save_listing(), test_failed_publication_stays_pending_until_successful_retry() (+5 more)

### Community 67 - "mock-avito/app/main.py"
Cohesion: 0.13
Nodes (16): make_broken(), _fail_response(), get_item(), health(), http_error_handler(), image(), json_error(), lifespan() (+8 more)

### Community 68 - "ListingCreate"
Cohesion: 0.12
Nodes (12): ListingCreate, payload(), test_invalid_value_is_rejected(), test_listing_photo_and_url_limits(), test_listing_text_limits(), test_minimal_listing_from_json(), test_optional_fields_accept_null(), test_photos_preserve_order_in_json() (+4 more)

### Community 69 - "main_test.go"
Cohesion: 0.15
Nodes (23): DefaultLenWarnThreshold(), DefaultWorkers(), DefaultCleanupInterval(), NewClient(), env(), envPositiveDuration(), envPositiveInt(), envPositiveInt64() (+15 more)

### Community 70 - "admin.py"
Cohesion: 0.19
Nodes (20): admin_bad_data(), admin_chaos(), admin_delay(), admin_mode(), admin_rate_limit(), admin_reset(), admin_state(), BadDataBody (+12 more)

### Community 71 - "test_ui.py"
Cohesion: 0.14
Nodes (12): _make_client(), _sample_listing(), test_city_options_htmx_fragment(), test_detail_page_escapes_xss_and_blocks_unsafe_url(), test_detail_page_external_link_has_noopener_noreferrer(), handler(), test_health_live_exposes_only_non_secret_config(), test_listings_htmx_partial_returns_fragment_without_layout() (+4 more)

### Community 72 - "test_admin.py"
Cohesion: 0.10
Nodes (6): require_admin(), admin_key(), _clean_knobs(), test_admin_auth(), test_admin_auth_non_ascii_header(), test_bad_data_reset_deterministic()

### Community 73 - "test_stream.py"
Cohesion: 0.11
Nodes (6): test_delay_applies_to_limited_paths(), stream_app(), test_fresh_item_sorts_first(), test_new_items_appear(), test_published_at_preserves_instant(), test_stream_item_reusable_generator()

### Community 74 - "scripts/README.md"
Cohesion: 0.11
Nodes (11): coreapi-p95.sh script, psql_q(), notifier-p95.sh script, pgbench-run.sh script, backup.sh script, restore-verify.sh script, check(), ui-headless.sh script (+3 more)

### Community 75 - "ui.py"
Cohesion: 0.22
Nodes (11): city_options(), _clean_filter_params(), format_price(), get_core_client(), health_live(), health_ready(), listing_detail_page(), listings_page() (+3 more)

### Community 76 - "environment"
Cohesion: 0.12
Nodes (20): environment, COLLECTOR_ADMIN_KEY, COLLECTOR_CONNECT_TIMEOUT_SEC, COLLECTOR_HEALTH_TIMEOUT_SEC, COLLECTOR_HTTP_MAX_RETRIES, COLLECTOR_HTTP_TIMEOUT_SEC, COLLECTOR_INTERVAL_SEC, COLLECTOR_LOG_LEVEL (+12 more)

### Community 77 - "consumer_test.go"
Cohesion: 0.18
Nodes (14): ConsumerName(), runConsumer(), TestConsumerDeadLetterOnBadPayload(), TestConsumerDeadLetterOnMissingData(), TestConsumerDeliversAndAcks(), TestConsumerGroupCreateFailureIsFatal(), TestConsumerKeepsPendingWhenDeadLetterFails(), TestConsumerKeepsPendingWhenHandlerFails() (+6 more)

### Community 78 - "CoreApiClient"
Cohesion: 0.21
Nodes (3): CoreApiClient, CoreApiError, _parse_retry_after()

### Community 79 - "migrate.go"
Cohesion: 0.18
Nodes (13): applied(), Apply(), migrationNames(), TestApplyOnEmptySchema(), TestApplyParallel(), TestMain(), TestVersionOfAndSort(), versionOf() (+5 more)

### Community 80 - "DeferredJob"
Cohesion: 0.20
Nodes (5): jobKey(), DeferredJob, DeferredQueue, mockQueue, PgQueue

### Community 81 - "test_listing_filters_http.py"
Cohesion: 0.16
Nodes (7): client(), test_http_filters_defaults(), test_http_filters_explain_invalid_combinations(), test_http_filters_openapi_query_parameters(), test_http_filters_parse_query_parameters(), test_http_filters_return_validation_error(), test_text_filter_length_limit()

### Community 82 - "dicts/client_test.go"
Cohesion: 0.19
Nodes (13): New(), newServer(), TestCachedHealthy(), TestCacheServesRepeatedCalls(), TestHealthy(), TestStaleCacheWhenCoreAPIDown(), TestUnavailableWithoutCache(), TestValidateAmbiguousBeatsLaterFetchFailure() (+5 more)

### Community 83 - "generator.py"
Cohesion: 0.18
Nodes (8): generate_batch(), generate_stream_item(), _make_item(), mix_broken(), Place, _place(), _tz_from_offset(), reset_items()

### Community 84 - "reference_data.py"
Cohesion: 0.21
Nodes (8): cities(), City, countries(), currencies(), Currency, NamedEntry, _rows(), sources()

### Community 85 - "test_health.py"
Cohesion: 0.17
Nodes (9): health_client(), test_dependency_check_timeout(), scenario(), hanging_operation(), test_health_summary(), test_probe_external_cancellation_propagates(), scenario(), test_ready() (+1 more)

### Community 86 - "2. Сценарии"
Cohesion: 0.12
Nodes (16): 0. Когда прогон возможен, 1. Предусловия, 2. Сценарии, 3. Критерии закрытия issue #20, 4. Инструменты, S10. Безопасность и ошибки (НФТ-1, 2, 3, 12), S1. Стартовая конфигурация, S2. Прямая публикация (без collector, доступен раньше остальных) (+8 more)

### Community 87 - "db-roles-setup"
Cohesion: 0.13
Nodes (15): build, command, condition, depends_on, restart, depends_on, entrypoint, image (+7 more)

### Community 88 - "docs/README.md"
Cohesion: 0.19
Nodes (7): ER-диаграмма схемы core, ER-диаграмма схемы notifier, Как перегенерировать, Как перегенерировать, Схема notifier, docs, Правила изменений (ТЗ 6.5, кратко)

### Community 89 - "Таблицы"
Cohesion: 0.14
Nodes (14): cities (ТЗ 3.7: уникальность города внутри страны), city_name_aliases (ТЗ 4.2: «таблица либо поле по решению Ильи» — выбрана таблица), countries (ТЗ 3.7), currencies (ТЗ 3.2: исходные курсы задаются миграциями), listing_duplicates (ТЗ 3.3: связь «возможный дубль», обе записи сохраняются), listing_photos (решение: отдельная таблица, не массив/JSONB), listings (ТЗ 3.1 + 3.3), outbox_events (ТЗ 4.3: transactional outbox, объявление + задание в одной транзакции) (+6 more)

### Community 90 - "decimal"
Cohesion: 0.19
Nodes (3): create_db_engine(), anyio_backend(), references()

### Community 92 - "collector"
Cohesion: 0.15
Nodes (11): collector, Конфигурация и лимиты (ТЗ 3.6, НФТ-9, Issue #98), Локальный запуск и тесты, Принципы безопасности и надёжности (НФТ-9, НФТ-15, Issue #102), Реализованные маршруты (UI и health), Синтетический mock-дамп (`app/mock_data.py`, ТЗ 3.4), 1. Список объявлений (`GET /`), 2. Карточка объявления (`GET /item/{id}`) (+3 more)

### Community 94 - "sqlalchemy"
Cohesion: 0.21
Nodes (4): upgrade(), downgrade(), _log_transfer(), upgrade()

### Community 95 - "Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1)"
Cohesion: 0.17
Nodes (12): Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1), Запросы (по contracts.md) и результаты, Как воспроизвести, Как воспроизвести, Методика, Наблюдение: available_at, Наблюдение: диспетчер читает все подписки на каждое событие, Наблюдения (решить после реальных запросов, не менять молча) (+4 more)

### Community 96 - "telegram/client_test.go"
Cohesion: 0.27
Nodes (8): newTestClient(), TestAnswerCallbackQuery(), TestGetUpdatesReceivesCallbackQuery(), TestOtherAPIErrorsNotRateLimited(), TestRateLimitedCarriesRetryAfter(), TestRateLimitedWithoutParametersUsesDefault(), TestSendMessageOK(), TestSendMessageWithKeyboard()

### Community 98 - "env.py"
Cohesion: 0.22
Nodes (4): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online()

### Community 100 - "mock_data.py"
Cohesion: 0.31
Nodes (5): CitySpec, compute_price_usd(), generate_mock_listings(), test_mock_dump_is_deterministic_and_prices_match_round_half_up(), test_mock_dump_meets_tz_3_4_thresholds()

### Community 101 - "graphify-pages.yml"
Cohesion: 0.18
Nodes (10): concurrency, cancel-in-progress, group, name, on, push, workflow_dispatch, permissions (+2 more)

### Community 102 - "env"
Cohesion: 0.22
Nodes (11): CORE_API_LOG_LEVEL, DATABASE_URL, MIGRATION_TEST_DSN, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_PORT, POSTGRES_USER (+3 more)

### Community 103 - "pytest"
Cohesion: 0.18
Nodes (11): pytest, image, options, ports, runs-on, services, image, options (+3 more)

### Community 104 - "smoke-flow.sh"
Cohesion: 0.40
Nodes (10): bad(), cleanup(), ok(), poll_count(), psql_q(), redis_cli(), redis_xlen(), smoke-flow.sh script (+2 more)

### Community 105 - "Быстрый старт по схеме core — для разработчиков"
Cohesion: 0.20
Nodes (10): Outbox (ТЗ 4.3), Быстрый старт по схеме core — для разработчиков, Дедупликация (ТЗ 3.3) — контракт для реализации, Деньги (ТЗ 3.2), Идентичности и массовая вставка (важно для дампа), Карта таблиц, Подъём базы, Роли (миграции 0002 и 0004) (+2 more)

### Community 106 - "ci.yml"
Cohesion: 0.20
Nodes (9): concurrency, cancel-in-progress, group, name, on, pull_request, push, branches (+1 more)

### Community 107 - "notifier-p95.sh — p95 доставки уведомлений (НФТ-11)"
Cohesion: 0.20
Nodes (9): coreapi-p95.sh — p95 времени GET списка (НФТ-10), notifier-p95.sh — p95 доставки уведомлений (НФТ-11), scripts/bench — бенчмарки, Замер «без кэша» (< 500 мс) — вручную, Ограничения, Переменные окружения, Предусловия, Что делает скрипт (+1 more)

### Community 110 - "CICD.md"
Cohesion: 0.22
Nodes (6): .github, Workflows ([workflows/](workflows/)), Заметки, Скрипты и конфиги, version, check-md-links.sh script

### Community 111 - "docs-links.yml"
Cohesion: 0.22
Nodes (8): runs-on, steps, jobs, check, name, name, run, uses

### Community 112 - "collector/tests/test_config.py"
Cohesion: 0.39
Nodes (5): test_collector_admin_key_overrides_shared_admin_key(), test_settings_defaults(), test_settings_env_overrides_and_normalization(), test_settings_fail_fast_on_invalid_values(), test_settings_hide_secrets_from_repr()

### Community 113 - "New"
Cohesion: 0.43
Nodes (7): New(), TestMenuShowsMainMenuWithoutRegistering(), TestStartEnsuresUser(), TestStopDeletesUserAndReportsCount(), TestStopDropsDeferredJobs(), TestStoreErrorShowsNeutralText(), TestSubscribeAddErrorShowsNeutralText()

### Community 114 - "mock-avito"
Cohesion: 0.25
Nodes (7): mock-avito, Данные, Запуск, Переменные окружения, Ручки источника (их использует Collector), Тесты, Управление (X-Admin-Key)

### Community 116 - "reaper_test.go"
Cohesion: 0.50
Nodes (6): NewReaper(), TestReaperDeletesOnlyConfirmedBeforeMinPending(), TestReaperEmptyPendingUsesLastDelivered(), TestReaperNothingToCleanWhenGroupFresh(), TestReaperRaceNewPendingBetweenReads(), TestReaperSkipsAllWhenPendingAtHead()

### Community 117 - "notifier"
Cohesion: 0.25
Nodes (8): HTTP, notifier, Telegram-бот, Запуск, Миграции, Переменные окружения, Статус, Тесты

### Community 119 - "core-api"
Cohesion: 0.29
Nodes (6): core-api, Запуск, Переменные окружения, Планируется, Тесты, Что есть сейчас

### Community 120 - "Отчёт приёмочного замера НФТ-11 (p95 задержки доставки)"
Cohesion: 0.29
Nodes (6): Вердикт, Границы этого замера, Отклонения в ходе замера (зафиксировано для честности), Отчёт приёмочного замера НФТ-11 (p95 задержки доставки), Результат, Условия замера (НФТ-10: «фиксируются машина, состав данных и фильтры»)

### Community 121 - "on"
Cohesion: 0.29
Nodes (7): on, pull_request, push, workflow_dispatch, paths, branches, paths

### Community 122 - "steps"
Cohesion: 0.29
Nodes (7): runs-on, steps, jobs, build-and-deploy, name, run, uses

### Community 123 - "with"
Cohesion: 0.29
Nodes (7): with, commit_message, github_token, keep_files, node-version, publish_dir, python-version

### Community 124 - "on"
Cohesion: 0.29
Nodes (7): on, pull_request, push, workflow_dispatch, paths, branches, paths

### Community 125 - "mock-avito"
Cohesion: 0.33
Nodes (6): build, ports, profiles, restart, volumes, mock-avito

### Community 126 - "Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой)"
Cohesion: 0.33
Nodes (5): Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой), До демонстрации (подготовка, ~10 минут), Запасные ответы на вопросы комиссии, Кто что показывает, Порядок показа

### Community 128 - "db-roles-setup.sh"
Cohesion: 0.53
Nodes (5): check_pair(), check_role_name(), issue_password(), PGPASSWORD, db-roles-setup.sh script

### Community 129 - "Feature branch workflow"
Cohesion: 0.40
Nodes (3): CI required checks (notifier lint/test, gitleaks, docker compose), gitleaks (secret leak detection), require-ci ruleset

### Community 131 - "postgres"
Cohesion: 0.40
Nodes (5): image, ports, restart, volumes, postgres

### Community 132 - "Резервное копирование и проверка восстановления"
Cohesion: 0.40
Nodes (5): Дамп, Проверка восстановления (обязательно для каждого дампа), Расписание и хранение, Резервное копирование и проверка восстановления, Что покрывается

### Community 133 - "Отчёт приёмочного замера НФТ-10 (p95 времени GET списка)"
Cohesion: 0.40
Nodes (5): Вердикт, Отклонения и границы (для честности), Отчёт приёмочного замера НФТ-10 (p95 времени GET списка), Результат, Условия замера (НФТ-10: «фиксируются машина, состав данных и фильтры»)

### Community 134 - "python-ci.yml"
Cohesion: 0.40
Nodes (4): concurrency, cancel-in-progress, group, name

### Community 135 - "jobs"
Cohesion: 0.40
Nodes (5): jobs, openapi-gate, ruff, runs-on, runs-on

### Community 136 - "strategy"
Cohesion: 0.50
Nodes (5): service, strategy, strategy, fail-fast, matrix

### Community 137 - "test_dicts_sync.py"
Cohesion: 0.60
Nodes (3): _core_dicts(), test_mock_cities_in_core(), test_mock_countries_in_core()

## Knowledge Gaps
- **61 isolated node(s):** `notifier`, `PGPASSWORD`, `4.6 Необязательный mock-сервер источника`, `НФТ-3: X-Admin-Key для /debug/*, /collect/run и статусов`, `ФТ-1.7: Веб-интерфейс Jinja2 + HTMX` (+56 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 677 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **31 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `notifier` connect `notifier` to `Project Documentation`, `context.Context`?**
  _High betweenness centrality (0.207) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `ListingFilters` (e.g. with `InMemoryListingStore` and `_matches_filters()`) actually correct?**
  _`ListingFilters` has 12 INFERRED edges - model-reasoned connections that need verification._
- **What connects `notifier`, `PGPASSWORD`, `4.6 Необязательный mock-сервер источника` to the rest of the system?**
  _61 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `main.go` be split into smaller, more focused modules?**
  _Cohesion score 0.12307692307692308 - nodes in this community are weakly interconnected._
- **Why does `Компоненты (`internal/`)` connect `context.Context` to `main.go`, `notifier`?**
  _High betweenness centrality (0.206) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `testEvent()` (e.g. with `TestPgDispatcherRedeliveredOnceAfterDBFailure()` and `TestPgDispatcherDoubleDelivery()`) actually correct?**
  _`testEvent()` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Should `Core API Config & Filters` be split into smaller, more focused modules?**
  _Cohesion score 0.09371980676328502 - nodes in this community are weakly interconnected._