# Graph Report - real-estate-pro  (2026-12-24)

## Corpus Check
- 182 files · ~163,660 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: (none) 11, .example 1, .ini 1)

## Summary
- 2776 nodes · 7277 edges · 154 communities (124 shown, 30 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 1155 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `004c65b8`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.go
- ListingFilters
- context.Context
- health.py
- error_handlers.py
- steps
- steps
- Bot
- Stream Consumer & Claim
- Client
- Dependabot Config
- Compose Environment Vars
- Collector Requirements (TZ)
- Event Delivery & Notification Rules
- Team Process & Migrations
- Compose Logging
- Core API Listings (TZ)
- dicts/client_test.go
- services
- Notifier Requirements (TZ)
- Team Ownership
- Core API Dependencies
- fakeRedis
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
- collector/app/static/htmx.min.js
- notifier
- mock-avito/app/static/htmx.min.js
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
- telegram/client_test.go
- core-api/app/main.py
- testing.T
- test_publisher.py
- interactive_test.go
- test_postgres_listing_store.py
- sql-to-er.py
- mustAddUser
- pytest
- listings.py
- AsyncTokenBucketRateLimiter
- RawListing
- ListingCreate
- main
- test_adapters.py
- postgres
- test_pipeline.py
- test_listing_store.py
- Event
- testEvent
- notify_test.go
- test_listings_http.py
- postgres_listing_store.py
- collector/tests/conftest.py
- admin.py
- mock-avito/app/main.py
- CoreApiClient
- httpx
- main_test.go
- test_reference_data.py
- test_ui.py
- dicts.py
- test_admin.py
- test_stream.py
- MockAdapter
- normalize.py
- scripts/README.md
- ui.py
- environment
- generator.py
- migrate.go
- sync.Mutex
- reference_data.py
- test_health.py
- 2. Сценарии
- docs-links.yml
- asyncio
- interactive.go
- db-roles-setup
- docs/README.md
- consumer_test.go
- core-api/tests/test_config.py
- parse_retry_after
- Таблицы
- graphify-pages.yml
- collector/app/main.py
- test_lifespan.py
- Settings
- ci.yml
- notifier-pg-tests
- listing_body_limit.py
- collector
- test_listing_filters_http.py
- Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1)
- env.py
- mock_data.py
- with
- env
- pytest
- smoke-flow.sh
- Быстрый старт по схеме core — для разработчиков
- ParseEvent
- notifier-p95.sh — p95 доставки уведомлений (НФТ-11)
- get_settings
- test_chaos.py
- InlineKeyboardMarkup
- strip_html
- collector/tests/test_config.py
- CICD.md
- postgres
- mock-avito
- .DropChatJobs
- core-api
- Отчёт приёмочного замера НФТ-11 (p95 задержки доставки)
- on
- ListingPayload
- mock-avito
- Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой)
- db-roles-setup.sh
- Settings
- postgres
- Резервное копирование и проверка восстановления
- Отчёт приёмочного замера НФТ-10 (p95 времени GET списка)
- python-ci.yml
- jobs
- strategy
- test_dicts_sync.py
- Memory

## God Nodes (most connected - your core abstractions)
1. `normalize()` - 57 edges
2. `ListingFilters` - 53 edges
3. `testEvent()` - 47 edges
4. `Bot` - 43 edges
5. `NewDispatcher()` - 37 edges
6. `NewMemory()` - 37 edges
7. `NormalizeError` - 36 edges
8. `raw()` - 34 edges
9. `ListingCreate` - 34 edges
10. `CoreApiClient` - 32 edges

## Surprising Connections (you probably didn't know these)
- `Дедупликация (ТЗ 3.3) — контракт для реализации` --references--> `url_hash()`  [INFERRED]
  docs/db-quickstart-for-devs.md → collector/app/dedup.py
- `Правила изменений (ТЗ 6.5, кратко)` --references--> `RawListing`  [INFERRED]
  docs/README.md → collector/app/schemas.py
- `Компоненты (`internal/`)` --references--> `RawListing`  [INFERRED]
  notifier/README.md → collector/app/schemas.py
- `Наблюдение: диспетчер читает все подписки на каждое событие` --references--> `MatchAll()`  [INFERRED]
  docs/query-analysis.md → notifier/internal/model/subscription.go
- `Конфигурация и лимиты (ТЗ 3.6, НФТ-9, Issue #98)` --references--> `AsyncTokenBucketRateLimiter`  [INFERRED]
  collector/README.md → collector/app/rate_limit.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Поток данных листинга: Collector → Core API → outbox → Redis Stream → Notifier → Telegram** — docs_real_estate_pro_tz_collector, docs_contracts_post_api_v1_listings, docs_real_estate_pro_tz_transactional_outbox, docs_contracts_listings_new, docs_real_estate_pro_tz_notifier, docs_real_estate_pro_tz_telegram [EXTRACTED 1.00]
- **Listing delivery pipeline (collector -> core-api -> listings.new -> notifier -> Telegram)** — readme_collector, readme_core_api, readme_listings_new, readme_notifier, readme_telegram_bot_api [EXTRACTED 1.00]
- **Mock data ecosystem (adapters, modes, RawListing dump)** — readme_collector, readme_avito_api_adapter, readme_mock_adapter, readme_mock_modes, readme_rawlisting [EXTRACTED 1.00]
- **Надёжная доставка событий: outbox, pending/XAUTOCLAIM, DLQ, AOF, лимит уведомлений** — docs_real_estate_pro_tz_transactional_outbox, docs_real_estate_pro_tz_pending_ownership, docs_contracts_listings_dead, docs_real_estate_pro_tz_aof_durability, docs_contracts_notification_limit [EXTRACTED 1.00]
- **Required CI checks for merge (require-ci ruleset)** — contributing_ci_checks, contributing_require_ci, contributing_gitleaks, contributing_python_ci [EXTRACTED 1.00]
- **Многоуровневая дедупликация: Redis-хэш Collector → уникальность PostgreSQL → журнал уведомлений notifier** — docs_contracts_dedup_source_external_id, docs_real_estate_pro_tz_url_hash, docs_real_estate_pro_tz_dedup_urls, docs_real_estate_pro_tz_фт_3_5, docs_real_estate_pro_tz_exactly_once [INFERRED 0.85]

## Communities (154 total, 30 thin omitted)

### Community 1 - "ListingFilters"
Cohesion: 0.12
Nodes (23): listing_cache_key(), ListingFilters, test_listing_cache_key_distinguishes_pages_and_filters(), test_listing_cache_key_normalizes_equivalent_decimals(), test_listing_filters_accept_nonempty_text(), test_listing_filters_accept_valid_bounds(), test_listing_filters_accept_valid_choices(), test_listing_filters_accept_valid_country() (+15 more)

### Community 2 - "context.Context"
Cohesion: 0.08
Nodes (13): createFailure, errStore, recordingStore, stubValidator, Validator, Subscription, sameText(), collectSubscriptions() (+5 more)

### Community 3 - "health.py"
Cohesion: 0.26
Nodes (12): check_dependencies(), check_redis(), health_summary(), live(), DependencyState, HealthChecks, HealthReport, LiveReport (+4 more)

### Community 4 - "error_handlers.py"
Cohesion: 0.14
Nodes (5): http_error_handler(), internal_error_handler(), register_error_handlers(), validation_error_handler(), client()

### Community 5 - "steps"
Cohesion: 0.18
Nodes (16): steps, GITHUB_TOKEN, NOTIFIER_TEST_DSN, NOTIFIER_TEST_REDIS_ADDR, runs-on, steps, gitleaks, steps (+8 more)

### Community 6 - "steps"
Cohesion: 0.46
Nodes (8): steps, steps, steps, name, run, uses, with, python-version

### Community 7 - "Bot"
Cohesion: 0.18
Nodes (8): Bot, subscriptionWizard, wizardStep, Describe(), messageCommand(), callbackSubscriptionID(), dealChoice(), wizardPrompt()

### Community 8 - "Stream Consumer & Claim"
Cohesion: 0.10
Nodes (7): isBusyGroup(), NewConsumer(), streamLenWarnState(), TestStreamLenWarnStateHysteresis(), Consumer, Handler, Redis

### Community 9 - "Client"
Cohesion: 0.20
Nodes (5): API, CallbackQuery, Client, Message, Update

### Community 10 - "Dependabot Config"
Cohesion: 0.12
Nodes (15): prefix, patterns, patterns, docker, github-actions, day, interval, updates (+7 more)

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
Cohesion: 0.22
Nodes (10): Alembic migrations (schema core), CI required checks (notifier lint/test, gitleaks, docker compose), Secrets via .env, gitleaks (secret leak detection), require-ci ruleset, SQL migrations (schema notifier), PR checklist (branch, contracts, migrations, schema isolation, secrets), Ilya Golubev (PostgreSQL schemas, migrations) (+2 more)

### Community 15 - "Compose Logging"
Cohesion: 0.20
Nodes (14): logging, driver, options, logging, build, logging, ports, restart (+6 more)

### Community 16 - "Core API Listings (TZ)"
Cohesion: 0.15
Nodes (14): GET /api/v1/listings (фильтры, сортировка, пагинация), GET /api/v1/listings/{id} (карточка), 3.5 Кэш (ключ с хэшем фильтров, TTL 600 с), 6.5 Границы ответственности команды, cache:version и инвалидация кэша, core-api (FastAPI, порт 8000), НФТ-10: p95 GET списка <300 мс с кэшем, <500 мс без, НФТ-12: Ошибки JSON API {error, message} (+6 more)

### Community 17 - "dicts/client_test.go"
Cohesion: 0.11
Nodes (19): City, Client, Country, eventJSON, fresh(), matchCity(), New(), newServer() (+11 more)

### Community 18 - "services"
Cohesion: 0.14
Nodes (13): services, volumes, mock-avito-state, pgdata, redisdata, x-core-postgres, POSTGRES_DB, POSTGRES_HOST (+5 more)

### Community 19 - "Notifier Requirements (TZ)"
Cohesion: 0.17
Nodes (12): 3.1 Объявление и валидация, 4.2 Данные PostgreSQL (схемы core и notifier), notifier (Go, go-redis, Telegram Bot API, порт 8080), PostgreSQL (схемы core и notifier, порт 5432), Redis (кэш, SET, Streams, порт 6379), Telegram Bot API (канал доставки уведомлений), НФТ-5: Volumes для PostgreSQL и Redis, НФТ-6: Миграции (Alembic core, SQL notifier) до готовности сервисов (+4 more)

### Community 20 - "Team Ownership"
Cohesion: 0.22
Nodes (10): AvitoApiAdapter, POST /collect/run (background batch collection), Collector (Python, httpx, Jinja2, HTMX, port 8001), content_hash (cross-source duplicate linking), Daniil Matveev (Go notifier, Telegram, Compose), Dima Budaev (UI, mock data, manual testing), MockAdapter, Mock publish modes (batch / stream) (+2 more)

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
Cohesion: 0.22
Nodes (8): Core API (Python, FastAPI, SQLAlchemy, port 8000), listings.dead (dead-letter stream), POST /debug/event (X-Admin-Key protected demo event), GET /api/v1/listings (search, sorting, pagination), Listing cache (TTL 600s, cache:version, stale-after-Redis-failure), GET /api/v1/listings/{id} (listing card), listings.new event (Redis Streams), Reference data endpoints (/countries, /cities, /sources, /currencies)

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

### Community 33 - "collector/app/static/htmx.min.js"
Cohesion: 0.08
Nodes (104): A(), ae(), ar(), at(), B(), be(), br(), bt() (+96 more)

### Community 34 - "notifier"
Cohesion: 0.14
Nodes (12): HTTP, notifier, Telegram-бот, Запуск, Компоненты (`internal/`), Миграции, Переменные окружения, Статус (+4 more)

### Community 35 - "mock-avito/app/static/htmx.min.js"
Cohesion: 0.08
Nodes (104): A(), ae(), ar(), at(), B(), be(), br(), bt() (+96 more)

### Community 36 - "SECURITY.ru.md"
Cohesion: 0.40
Nodes (4): Private vulnerability reporting, Политика безопасности, Сообщение об уязвимости, SECURITY.md (Security Policy)

### Community 49 - "telegram/client_test.go"
Cohesion: 0.28
Nodes (8): newTestClient(), TestAnswerCallbackQuery(), TestGetUpdatesReceivesCallbackQuery(), TestOtherAPIErrorsNotRateLimited(), TestRateLimitedCarriesRetryAfter(), TestRateLimitedWithoutParametersUsesDefault(), TestSendMessageOK(), TestSendMessageWithKeyboard()

### Community 50 - "core-api/app/main.py"
Cohesion: 0.06
Nodes (18): _decimal_for_key(), ListingPageCache, setup_logging(), lifespan(), root(), _OutboxOperation, OutboxStore, run_outbox_worker() (+10 more)

### Community 51 - "testing.T"
Cohesion: 0.11
Nodes (45): FormatEvent(), TestFormatEventGiantCurrencyUnconditionalTier(), TestFormatEventNewContract(), TestFormatEventNilAddressUnchanged(), TestFormatEventShortEventUnchanged(), TestFormatEventTruncatesGiantURL(), TestFormatEventTruncatesLongAddress(), truncateRunes() (+37 more)

### Community 52 - "test_publisher.py"
Cohesion: 0.08
Nodes (19): CoreApiPublisher, DeliveryResult, _error_message(), http_date(), make_publisher(), test_422_not_retried(), test_4xx_body_other_than_object_gives_status_only(), test_duplicate_200() (+11 more)

### Community 53 - "interactive_test.go"
Cohesion: 0.09
Nodes (45): callbackAnswer, fakeAPI, mutableValidator, New(), newTestBot(), TestMenuShowsMainMenuWithoutRegistering(), TestStartEnsuresUser(), TestStartSubscribeStopStartScenario() (+37 more)

### Community 54 - "test_postgres_listing_store.py"
Cohesion: 0.10
Nodes (31): invalidate_listings_cache(), publish_listing_event(), _get_listing(), PostgresListingStore, anyio_backend(), listing_data(), outbox_listing(), pg_engine() (+23 more)

### Community 55 - "sql-to-er.py"
Cohesion: 0.09
Nodes (18): test_cyrillic_and_html_in_data(), add_foreign_key(), entity_name(), main(), Model, parse_alter_table(), parse_column(), parse_create_table() (+10 more)

### Community 56 - "mustAddUser"
Cohesion: 0.15
Nodes (37): NewPgJournal(), logRowCount(), mustAddUser(), newTestJournal(), resetTestDB(), TestPgJournalPayloadRoundTrip(), TestPgJournalRecordReason(), TestPgJournalRecordTwiceSingleRow() (+29 more)

### Community 57 - "pytest"
Cohesion: 0.17
Nodes (36): normalize(), NormalizeError, dicts_snapshot(), raw(), test_area_optional_and_quantized(), test_area_rounded_to_zero_rejected(), test_bad_deal_type_rejected(), test_bad_url_rejected() (+28 more)

### Community 58 - "listings.py"
Cohesion: 0.08
Nodes (17): ListingPriceMismatchError, ListingStore, UnknownListingReferenceError, create_listing(), DecimalJSONRequest, get_listing(), get_listing_page_cache(), get_listing_store() (+9 more)

### Community 59 - "AsyncTokenBucketRateLimiter"
Cohesion: 0.07
Nodes (10): AsyncTokenBucketRateLimiter, test_core_client_aborts_when_retry_after_exceeds_timeout(), test_core_client_check_health_bypasses_rate_limiter_and_uses_short_timeout(), test_core_client_does_not_retry_422_validation_error(), test_core_client_retries_429_honors_retry_after(), test_core_client_retries_429_with_http_date_retry_after(), test_core_client_retries_503_with_retry_after(), test_core_client_total_timeout_includes_rate_limiter_wait() (+2 more)

### Community 60 - "RawListing"
Cohesion: 0.08
Nodes (9): AvitoApiAdapter, published_moment(), _reason(), ListingAdapter, SourceConfigError, error_text(), RawListing, test_published_moment_normalizes_offsets() (+1 more)

### Community 61 - "ListingCreate"
Cohesion: 0.09
Nodes (18): build_content_hash(), build_url_hash(), ListingCreate, run_alembic(), temporary_database(), payload(), test_invalid_value_is_rejected(), test_listing_photo_and_url_limits() (+10 more)

### Community 62 - "main"
Cohesion: 0.08
Nodes (30): Connect(), dsnFromEnv(), quoteValue(), TestDsnFromEnv(), ConsumerName(), DefaultLenWarnThreshold(), DefaultWorkers(), inRange() (+22 more)

### Community 63 - "test_adapters.py"
Cohesion: 0.14
Nodes (20): FakeSource, make_adapter(), source_item(), source_items(), test_broken_items_skipped_with_reason(), test_fetch_new_failed_page_does_not_mark_record_processed(), test_fetch_new_first_call_only_sets_watermark(), test_fetch_new_first_call_reads_whole_watermark_moment() (+12 more)

### Community 64 - "postgres"
Cohesion: 0.07
Nodes (37): runs-on, services, steps, runs-on, services, steps, MIGRATION_TEST_DSN, POSTGRES_DB (+29 more)

### Community 65 - "test_pipeline.py"
Cohesion: 0.12
Nodes (16): RedisDedup, url_hash(), test_key_scoped_by_source(), test_mark_and_processed_in_dedup_urls_set(), test_redis_down_degrades_to_send(), test_redis_recovery_is_logged_once(), test_url_hash_follows_contract(), make_publisher() (+8 more)

### Community 66 - "test_listing_store.py"
Cohesion: 0.15
Nodes (18): InMemoryListingStore, _matches_filters(), build_listing_event(), OutboxEvent, StoredListing, anyio_backend(), listing(), test_build_listing_event_matches_stream_contract() (+10 more)

### Community 67 - "Event"
Cohesion: 0.12
Nodes (12): Event, logRateLimited(), DeferredJob, DeferredQueue, Dispatcher, Journal, journalKey, Limiter (+4 more)

### Community 68 - "testEvent"
Cohesion: 0.32
Nodes (28): TestPgDispatcherRedeliveredOnceAfterDBFailure(), TestPgDispatcherDoubleDelivery(), NewDispatcher(), newMockJournal(), TestChatLockSerializesAllow(), testEvent(), TestFlushDeliversAndMarksSent(), TestFlushDropsJobForDeletedUser() (+20 more)

### Community 69 - "notify_test.go"
Cohesion: 0.13
Nodes (25): TestStopDropsDeferredJobs(), NewMemoryLimiter(), newBlockingSender(), newTestDispatcher(), queueLen(), TestClaimRelease(), TestFlushRequeuesClaimedJob(), TestHandleConcurrentDeliveryNotDuplicated() (+17 more)

### Community 70 - "test_listings_http.py"
Cohesion: 0.08
Nodes (10): client(), payload(), redis_client(), test_created_listing_is_published_by_worker(), test_list_listings_filters_by_area(), test_list_listings_sorts_by_created_at(), test_listings_bypasses_cache_outside_cacheable_pagination(), test_listings_fall_back_when_redis_fails() (+2 more)

### Community 71 - "postgres_listing_store.py"
Cohesion: 0.13
Nodes (4): _in_range(), ListingFields, CreateListingResult, ListingSearchResult

### Community 72 - "collector/tests/conftest.py"
Cohesion: 0.11
Nodes (7): anyio_backend(), fake_redis(), FakeCoreApi, FakeRedis, load_fixture(), make_raw(), write_dump()

### Community 73 - "admin.py"
Cohesion: 0.19
Nodes (20): admin_bad_data(), admin_chaos(), admin_delay(), admin_mode(), admin_rate_limit(), admin_reset(), admin_state(), BadDataBody (+12 more)

### Community 74 - "mock-avito/app/main.py"
Cohesion: 0.14
Nodes (15): _fail_response(), get_item(), health(), http_error_handler(), image(), json_error(), lifespan(), _load_stream_seq() (+7 more)

### Community 75 - "CoreApiClient"
Cohesion: 0.14
Nodes (3): CoreApiClient, CoreApiError, test_core_client_retries_timeout_and_raises_504()

### Community 76 - "httpx"
Cohesion: 0.20
Nodes (12): DictsService, dictionaries(), items_without_code(), no_connection(), not_a_list(), test_malformed_entries_reject_whole_response(), handler(), test_malformed_response_keeps_last_valid_snapshot() (+4 more)

### Community 77 - "main_test.go"
Cohesion: 0.19
Nodes (15): healthProber, newMux(), parallelProbe(), decodeHealth(), newDictsFake(), TestBuildStoresDbModePgStack(), TestHealthAlwaysOkWithDbField(), TestHealthLivenessNoNetwork() (+7 more)

### Community 78 - "test_reference_data.py"
Cohesion: 0.11
Nodes (7): upgrade(), downgrade(), _log_transfer(), upgrade(), create_db_engine(), anyio_backend(), references()

### Community 79 - "test_ui.py"
Cohesion: 0.12
Nodes (12): _make_client(), _sample_listing(), test_city_options_htmx_fragment(), test_detail_page_escapes_xss_and_blocks_unsafe_url(), test_detail_page_external_link_has_noopener_noreferrer(), handler(), test_health_live_exposes_only_non_secret_config(), test_listings_htmx_partial_returns_fragment_without_layout() (+4 more)

### Community 80 - "dicts.py"
Cohesion: 0.14
Nodes (6): DictsSnapshot, _entry(), _is_str_list(), _key(), _rate(), _text()

### Community 81 - "test_admin.py"
Cohesion: 0.10
Nodes (6): require_admin(), admin_key(), _clean_knobs(), test_admin_auth(), test_admin_auth_non_ascii_header(), test_bad_data_reset_deterministic()

### Community 82 - "test_stream.py"
Cohesion: 0.11
Nodes (6): test_delay_applies_to_limited_paths(), stream_app(), test_fresh_item_sorts_first(), test_new_items_appear(), test_published_at_preserves_instant(), test_stream_item_reusable_generator()

### Community 83 - "MockAdapter"
Cohesion: 0.16
Nodes (8): AdapterError, _decimal(), MockAdapter, _vary(), test_mock_dump_problems(), test_stream_ids_unique_and_disjoint_from_dump(), test_stream_record_derives_from_dump_template(), test_stream_requires_dump()

### Community 84 - "normalize.py"
Cohesion: 0.12
Nodes (12): _currency_rate(), _limited(), _limited_text(), _parse_area(), _parse_photos(), _parse_published_at(), _parse_rooms(), _parse_url() (+4 more)

### Community 85 - "scripts/README.md"
Cohesion: 0.11
Nodes (11): coreapi-p95.sh script, psql_q(), notifier-p95.sh script, pgbench-run.sh script, backup.sh script, restore-verify.sh script, check(), ui-headless.sh script (+3 more)

### Community 86 - "ui.py"
Cohesion: 0.22
Nodes (11): city_options(), _clean_filter_params(), format_price(), get_core_client(), health_live(), health_ready(), listing_detail_page(), listings_page() (+3 more)

### Community 87 - "environment"
Cohesion: 0.12
Nodes (20): environment, COLLECTOR_ADMIN_KEY, COLLECTOR_CONNECT_TIMEOUT_SEC, COLLECTOR_HEALTH_TIMEOUT_SEC, COLLECTOR_HTTP_MAX_RETRIES, COLLECTOR_HTTP_TIMEOUT_SEC, COLLECTOR_INTERVAL_SEC, COLLECTOR_LOG_LEVEL (+12 more)

### Community 88 - "generator.py"
Cohesion: 0.15
Nodes (9): generate_batch(), generate_stream_item(), make_broken(), _make_item(), mix_broken(), Place, _place(), _tz_from_offset() (+1 more)

### Community 89 - "migrate.go"
Cohesion: 0.18
Nodes (13): applied(), Apply(), migrationNames(), TestApplyOnEmptySchema(), TestApplyParallel(), TestMain(), TestVersionOfAndSort(), versionOf() (+5 more)

### Community 90 - "sync.Mutex"
Cohesion: 0.13
Nodes (7): NewMemoryJournal(), TestMemoryJournalTTL(), hangingSender, MemoryJournal, serialLimiter, slowSender, syncBuf

### Community 91 - "reference_data.py"
Cohesion: 0.20
Nodes (8): cities(), City, countries(), currencies(), Currency, NamedEntry, _rows(), sources()

### Community 92 - "test_health.py"
Cohesion: 0.16
Nodes (8): health_client(), test_dependency_check_timeout(), scenario(), test_health_summary(), test_probe_external_cancellation_propagates(), scenario(), test_ready(), test_redis_unexpected_exception_is_reported()

### Community 93 - "2. Сценарии"
Cohesion: 0.12
Nodes (16): 0. Когда прогон возможен, 1. Предусловия, 2. Сценарии, 3. Критерии закрытия issue #20, 4. Инструменты, S10. Безопасность и ошибки (НФТ-1, 2, 3, 12), S1. Стартовая конфигурация, S2. Прямая публикация (без collector, доступен раньше остальных) (+8 more)

### Community 94 - "docs-links.yml"
Cohesion: 0.12
Nodes (15): runs-on, steps, jobs, check, name, on, pull_request, push (+7 more)

### Community 95 - "asyncio"
Cohesion: 0.22
Nodes (7): check_postgres(), _apply_notifier_sql(), _create_probe(), _lifecycle(), test_migrations_full_cycle(), test_migrations_offline_sql_export(), _verify_schema()

### Community 96 - "interactive.go"
Cohesion: 0.17
Nodes (12): pricePreset, wizardCallback, parseBudget(), parseWizardCallback(), positivePrice(), priceAction(), priceChoice(), pricePresets() (+4 more)

### Community 97 - "db-roles-setup"
Cohesion: 0.13
Nodes (15): build, command, condition, depends_on, restart, depends_on, entrypoint, image (+7 more)

### Community 98 - "docs/README.md"
Cohesion: 0.19
Nodes (7): ER-диаграмма схемы core, ER-диаграмма схемы notifier, Как перегенерировать, Как перегенерировать, Схема notifier, docs, Правила изменений (ТЗ 6.5, кратко)

### Community 99 - "consumer_test.go"
Cohesion: 0.28
Nodes (11): runConsumer(), TestConsumerDeadLetterOnBadPayload(), TestConsumerDeadLetterOnMissingData(), TestConsumerDeliversAndAcks(), TestConsumerGroupCreateFailureIsFatal(), TestConsumerKeepsPendingWhenDeadLetterFails(), TestConsumerKeepsPendingWhenHandlerFails(), TestConsumerStaysSilentBelowStreamLenThreshold() (+3 more)

### Community 100 - "core-api/tests/test_config.py"
Cohesion: 0.14
Nodes (4): clean_settings_env(), test_database_url_rejects_wrong_driver(), test_database_url_validation_error_hides_password(), test_zero_cache_ttl_is_rejected()

### Community 101 - "parse_retry_after"
Cohesion: 0.25
Nodes (6): parse_retry_after(), test_absent_header_is_no_pause(), test_delay_seconds(), test_http_date_is_measured_from_now(), test_http_date_without_clock_uses_now(), test_unparseable_header_is_no_pause()

### Community 102 - "Таблицы"
Cohesion: 0.14
Nodes (14): cities (ТЗ 3.7: уникальность города внутри страны), city_name_aliases (ТЗ 4.2: «таблица либо поле по решению Ильи» — выбрана таблица), countries (ТЗ 3.7), currencies (ТЗ 3.2: исходные курсы задаются миграциями), listing_duplicates (ТЗ 3.3: связь «возможный дубль», обе записи сохраняются), listing_photos (решение: отдельная таблица, не массив/JSONB), listings (ТЗ 3.1 + 3.3), outbox_events (ТЗ 4.3: transactional outbox, объявление + задание в одной транзакции) (+6 more)

### Community 103 - "graphify-pages.yml"
Cohesion: 0.14
Nodes (13): runs-on, concurrency, cancel-in-progress, group, jobs, build-and-deploy, name, on (+5 more)

### Community 107 - "ci.yml"
Cohesion: 0.15
Nodes (12): concurrency, cancel-in-progress, group, runs-on, jobs, docker, name, on (+4 more)

### Community 108 - "notifier-pg-tests"
Cohesion: 0.15
Nodes (13): run, notifier, notifier-pg-tests, defaults, defaults, runs-on, services, runs-on (+5 more)

### Community 110 - "collector"
Cohesion: 0.17
Nodes (10): collector, Конфигурация и лимиты (ТЗ 3.6, НФТ-9, Issue #98), Локальный запуск и тесты, Реализованные маршруты (UI и health), Синтетический mock-дамп (`app/mock_data.py`, ТЗ 3.4), 1. Список объявлений (`GET /`), 2. Карточка объявления (`GET /item/{id}`), 3. Пустые результаты, ошибки API и XSS-гигиена (+2 more)

### Community 111 - "test_listing_filters_http.py"
Cohesion: 0.27
Nodes (7): client(), test_http_filters_defaults(), test_http_filters_explain_invalid_combinations(), test_http_filters_openapi_query_parameters(), test_http_filters_parse_query_parameters(), test_http_filters_return_validation_error(), test_text_filter_length_limit()

### Community 112 - "Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1)"
Cohesion: 0.17
Nodes (12): Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1), Запросы (по contracts.md) и результаты, Как воспроизвести, Как воспроизвести, Методика, Наблюдение: available_at, Наблюдение: диспетчер читает все подписки на каждое событие, Наблюдения (решить после реальных запросов, не менять молча) (+4 more)

### Community 113 - "env.py"
Cohesion: 0.22
Nodes (4): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online()

### Community 114 - "mock_data.py"
Cohesion: 0.31
Nodes (5): CitySpec, compute_price_usd(), generate_mock_listings(), test_mock_dump_is_deterministic_and_prices_match_round_half_up(), test_mock_dump_meets_tz_3_4_thresholds()

### Community 115 - "with"
Cohesion: 0.18
Nodes (11): steps, name, run, uses, with, commit_message, github_token, keep_files (+3 more)

### Community 116 - "env"
Cohesion: 0.22
Nodes (11): CORE_API_LOG_LEVEL, DATABASE_URL, MIGRATION_TEST_DSN, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_PORT, POSTGRES_USER (+3 more)

### Community 117 - "pytest"
Cohesion: 0.18
Nodes (11): pytest, image, options, ports, runs-on, services, image, options (+3 more)

### Community 118 - "smoke-flow.sh"
Cohesion: 0.40
Nodes (10): bad(), cleanup(), ok(), poll_count(), psql_q(), redis_cli(), redis_xlen(), smoke-flow.sh script (+2 more)

### Community 119 - "Быстрый старт по схеме core — для разработчиков"
Cohesion: 0.20
Nodes (10): Outbox (ТЗ 4.3), Быстрый старт по схеме core — для разработчиков, Дедупликация (ТЗ 3.3) — контракт для реализации, Деньги (ТЗ 3.2), Идентичности и массовая вставка (важно для дампа), Карта таблиц, Подъём базы, Роли (миграции 0002 и 0004) (+2 more)

### Community 120 - "ParseEvent"
Cohesion: 0.20
Nodes (9): int64OrZero(), isAlphaUpper2(), isHexDigit(), ParseEvent(), strOrEmpty(), validUUID(), TestParseEventAddressNull(), TestParseEventRejects() (+1 more)

### Community 121 - "notifier-p95.sh — p95 доставки уведомлений (НФТ-11)"
Cohesion: 0.20
Nodes (9): coreapi-p95.sh — p95 времени GET списка (НФТ-10), notifier-p95.sh — p95 доставки уведомлений (НФТ-11), scripts/bench — бенчмарки, Замер «без кэша» (< 500 мс) — вручную, Ограничения, Переменные окружения, Предусловия, Что делает скрипт (+1 more)

### Community 122 - "get_settings"
Cohesion: 0.28
Nodes (3): get_settings(), require_admin_key(), Принципы безопасности и надёжности (НФТ-9, НФТ-15, Issue #102)

### Community 124 - "InlineKeyboardMarkup"
Cohesion: 0.56
Nodes (7): inlineButton(), inlineKeyboard(), mainMenuKeyboard(), subscriptionActionsKeyboard(), wizardKeyboard(), InlineKeyboardButton, InlineKeyboardMarkup

### Community 125 - "strip_html"
Cohesion: 0.22
Nodes (3): strip_html(), _TextExtractor, test_strip_html_broken_markup_falls_back()

### Community 126 - "collector/tests/test_config.py"
Cohesion: 0.39
Nodes (5): test_collector_admin_key_overrides_shared_admin_key(), test_settings_defaults(), test_settings_env_overrides_and_normalization(), test_settings_fail_fast_on_invalid_values(), test_settings_hide_secrets_from_repr()

### Community 127 - "CICD.md"
Cohesion: 0.25
Nodes (6): .github, Workflows ([workflows/](workflows/)), Заметки, Скрипты и конфиги, Pull request template, check-md-links.sh script

### Community 128 - "postgres"
Cohesion: 0.25
Nodes (8): POSTGRES_DB, POSTGRES_PASSWORD, POSTGRES_USER, env, image, options, ports, postgres

### Community 129 - "mock-avito"
Cohesion: 0.25
Nodes (7): mock-avito, Данные, Запуск, Переменные окружения, Ручки источника (их использует Collector), Тесты, Управление (X-Admin-Key)

### Community 131 - "core-api"
Cohesion: 0.29
Nodes (6): core-api, Запуск, Переменные окружения, Планируется, Тесты, Что есть сейчас

### Community 132 - "Отчёт приёмочного замера НФТ-11 (p95 задержки доставки)"
Cohesion: 0.29
Nodes (6): Вердикт, Границы этого замера, Отклонения в ходе замера (зафиксировано для честности), Отчёт приёмочного замера НФТ-11 (p95 задержки доставки), Результат, Условия замера (НФТ-10: «фиксируются машина, состав данных и фильтры»)

### Community 133 - "on"
Cohesion: 0.29
Nodes (7): on, pull_request, push, workflow_dispatch, paths, branches, paths

### Community 135 - "mock-avito"
Cohesion: 0.33
Nodes (6): build, ports, profiles, restart, volumes, mock-avito

### Community 136 - "Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой)"
Cohesion: 0.33
Nodes (5): Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой), До демонстрации (подготовка, ~10 минут), Запасные ответы на вопросы комиссии, Кто что показывает, Порядок показа

### Community 137 - "db-roles-setup.sh"
Cohesion: 0.53
Nodes (5): check_pair(), check_role_name(), issue_password(), PGPASSWORD, db-roles-setup.sh script

### Community 139 - "postgres"
Cohesion: 0.40
Nodes (5): image, ports, restart, volumes, postgres

### Community 140 - "Резервное копирование и проверка восстановления"
Cohesion: 0.40
Nodes (5): Дамп, Проверка восстановления (обязательно для каждого дампа), Расписание и хранение, Резервное копирование и проверка восстановления, Что покрывается

### Community 141 - "Отчёт приёмочного замера НФТ-10 (p95 времени GET списка)"
Cohesion: 0.40
Nodes (5): Вердикт, Отклонения и границы (для честности), Отчёт приёмочного замера НФТ-10 (p95 времени GET списка), Результат, Условия замера (НФТ-10: «фиксируются машина, состав данных и фильтры»)

### Community 142 - "python-ci.yml"
Cohesion: 0.40
Nodes (4): concurrency, cancel-in-progress, group, name

### Community 143 - "jobs"
Cohesion: 0.40
Nodes (5): jobs, openapi-gate, ruff, runs-on, runs-on

### Community 144 - "strategy"
Cohesion: 0.50
Nodes (5): service, strategy, strategy, fail-fast, matrix

### Community 145 - "test_dicts_sync.py"
Cohesion: 0.60
Nodes (3): _core_dicts(), test_mock_cities_in_core(), test_mock_countries_in_core()

## Knowledge Gaps
- **61 isolated node(s):** `notifier`, `PGPASSWORD`, `4.6 Необязательный mock-сервер источника`, `НФТ-3: X-Admin-Key для /debug/*, /collect/run и статусов`, `ФТ-1.7: Веб-интерфейс Jinja2 + HTMX` (+56 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 816 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **30 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Компоненты (`internal/`)` connect `notifier` to `testing.T`, `RawListing`, `ParseEvent`, `Memory`?**
  _High betweenness centrality (0.260) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `normalize()` (e.g. with `DictsSnapshot` and `.canonical_city()`) actually correct?**
  _`normalize()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `notifier`, `PGPASSWORD`, `4.6 Необязательный mock-сервер источника` to the rest of the system?**
  _61 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `ListingFilters` be split into smaller, more focused modules?**
  _Cohesion score 0.12063492063492064 - nodes in this community are weakly interconnected._
- **Why does `RawListing` connect `RawListing` to `notifier`, `pytest`, `test_pipeline.py`, `postgres_listing_store.py`, `MockAdapter`, `normalize.py`, `docs/README.md`, `ListingPayload`?**
  _High betweenness centrality (0.236) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `ListingFilters` (e.g. with `InMemoryListingStore` and `_matches_filters()`) actually correct?**
  _`ListingFilters` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `context.Context` be split into smaller, more focused modules?**
  _Cohesion score 0.07755102040816327 - nodes in this community are weakly interconnected._