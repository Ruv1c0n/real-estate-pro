# Graph Report - real-estate-pro  (2026-12-24)

## Corpus Check
- 190 files · ~172,309 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: (none) 11, .example 1, .ini 1)

## Summary
- 2984 nodes · 7782 edges · 150 communities (121 shown, 29 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 1209 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `cf795faf`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.go
- ListingFilters
- testing.T
- Core API Health
- collector/app/error_handlers.py
- Notifier CI Workflow
- steps
- Bot
- consumer_test.go
- newTestClient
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
- Core API (Python, FastAPI, SQLAlchemy, port 8000)
- Core API Dependencies
- collector/app/static/htmx.min.js
- core-api
- Reference Data (TZ)
- mock-avito/app/static/htmx.min.js
- test_adapters.py
- Compose Healthchecks
- Collector Compose Service
- Deduplication Rules
- Notifier SQL Schema
- collector/tests/conftest.py
- Redis Compose Service
- DictsService
- notifier
- CollectRunner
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
- New
- context.Context
- sql-to-er.py
- test_postgres_listing_store.py
- asyncio
- interactive_test.go
- collector/app/main.py
- pytest
- json
- postgres
- mock-avito/app/main.py
- postgres_listing_store.py
- logging
- test_publisher.py
- test_runner.py
- core-api/app/main.py
- listings.py
- test_listings_http.py
- postgres_test.go
- runner.py
- mock-avito/app/admin.py
- test_pipeline.py
- CoreApiClient
- test_listing_store.py
- reaper_test.go
- httpx
- main
- NormalizeError
- RedisDedup
- test_admin.py
- environment
- dicts/client_test.go
- scripts/README.md
- parse_test.go
- ui.py
- test_stream.py
- test_admin_api.py
- collector/tests/test_health.py
- migrate.go
- fastapi
- reference_data.py
- 2. Сценарии
- docs-links.yml
- ListingCreate
- docs/README.md
- core-api/tests/test_config.py
- Settings
- parse_retry_after
- Таблицы
- graphify-pages.yml
- main_test.go
- test_listing_filters_http.py
- http_error_handler
- mock_data.py
- with
- env
- pytest
- smoke-flow.sh
- collector/tests/test_config.py
- Быстрый старт по схеме core — для разработчиков
- Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1)
- ci.yml
- ParseEvent
- notifier-p95.sh — p95 доставки уведомлений (НФТ-11)
- fastapi_testclient
- test_chaos.py
- strip_html
- CICD.md
- mock-avito
- FormatEvent
- wire_state
- Чек-лист ручной проверки веб-интерфейса collector (ФТ-1.7, НФТ-15, Issue #102)
- core-api
- Отчёт приёмочного замера НФТ-11 (p95 задержки доставки)
- on
- test_app_stops_while_core_api_does_not_respond
- DeliveryResult
- ListingPayload
- mock-avito
- Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой)
- db-roles-setup.sh
- RunInProgressError
- Settings
- db-roles-setup
- postgres
- Резервное копирование и проверка восстановления
- Отчёт приёмочного замера НФТ-10 (p95 времени GET списка)
- python-ci.yml
- jobs
- strategy
- test_dicts_sync.py
- test_core_client_retries_429_honors_retry_after
- test_core_client_retries_timeout_and_raises_504
- notifier
- test_stream_record_survives_unexpected_error_in_tick

## God Nodes (most connected - your core abstractions)
1. `normalize()` - 59 edges
2. `ListingFilters` - 53 edges
3. `testEvent()` - 47 edges
4. `Bot` - 43 edges
5. `CollectRunner` - 41 edges
6. `CoreApiClient` - 39 edges
7. `NormalizeError` - 38 edges
8. `RawListing` - 37 edges
9. `NewDispatcher()` - 37 edges
10. `NewMemory()` - 37 edges

## Surprising Connections (you probably didn't know these)
- `Дедупликация (ТЗ 3.3) — контракт для реализации` --references--> `url_hash()`  [INFERRED]
  docs/db-quickstart-for-devs.md → collector/app/dedup.py
- `Правила изменений (ТЗ 6.5, кратко)` --references--> `RawListing`  [INFERRED]
  docs/README.md → collector/app/schemas.py
- `Компоненты (`internal/`)` --references--> `RawListing`  [INFERRED]
  notifier/README.md → collector/app/schemas.py
- `Наблюдение: диспетчер читает все подписки на каждое событие` --references--> `MatchAll()`  [INFERRED]
  docs/query-analysis.md → notifier/internal/model/subscription.go
- `Событие listings.new (Core API → Redis Streams → Notifier)` --shares_data_with--> `Redis (кэш, SET, Streams, порт 6379)`  [INFERRED]
  docs/contracts.md → docs/Real_Estate_Pro_TZ.pdf

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Поток данных листинга: Collector → Core API → outbox → Redis Stream → Notifier → Telegram** — docs_real_estate_pro_tz_collector, docs_contracts_post_api_v1_listings, docs_real_estate_pro_tz_transactional_outbox, docs_contracts_listings_new, docs_real_estate_pro_tz_notifier, docs_real_estate_pro_tz_telegram [EXTRACTED 1.00]
- **Listing delivery pipeline (collector -> core-api -> listings.new -> notifier -> Telegram)** — readme_collector, readme_core_api, readme_listings_new, readme_notifier, readme_telegram_bot_api [EXTRACTED 1.00]
- **Mock data ecosystem (adapters, modes, RawListing dump)** — readme_collector, readme_avito_api_adapter, readme_mock_adapter, readme_mock_modes, readme_rawlisting [EXTRACTED 1.00]
- **Надёжная доставка событий: outbox, pending/XAUTOCLAIM, DLQ, AOF, лимит уведомлений** — docs_real_estate_pro_tz_transactional_outbox, docs_real_estate_pro_tz_pending_ownership, docs_contracts_listings_dead, docs_real_estate_pro_tz_aof_durability, docs_contracts_notification_limit [EXTRACTED 1.00]
- **Required CI checks for merge (require-ci ruleset)** — contributing_ci_checks, contributing_require_ci, contributing_gitleaks, contributing_python_ci [EXTRACTED 1.00]
- **Многоуровневая дедупликация: Redis-хэш Collector → уникальность PostgreSQL → журнал уведомлений notifier** — docs_contracts_dedup_source_external_id, docs_real_estate_pro_tz_url_hash, docs_real_estate_pro_tz_dedup_urls, docs_real_estate_pro_tz_фт_3_5, docs_real_estate_pro_tz_exactly_once [INFERRED 0.85]

## Communities (150 total, 29 thin omitted)

### Community 0 - "main.go"
Cohesion: 0.16
Nodes (6): pricePreset, checkResult, priceAction(), pricePresets(), limiterKey, quarantineRow

### Community 1 - "ListingFilters"
Cohesion: 0.15
Nodes (23): listing_cache_key(), ListingFilters, test_listing_cache_key_distinguishes_pages_and_filters(), test_listing_cache_key_normalizes_equivalent_decimals(), test_listing_filters_accept_nonempty_text(), test_listing_filters_accept_valid_bounds(), test_listing_filters_accept_valid_choices(), test_listing_filters_accept_valid_country() (+15 more)

### Community 2 - "testing.T"
Cohesion: 0.05
Nodes (111): Event, TestStopDropsDeferredJobs(), sameText(), TestPgDispatcherRedeliveredOnceAfterDBFailure(), NewPgJournal(), logRowCount(), mustAddUser(), newTestJournal() (+103 more)

### Community 3 - "Core API Health"
Cohesion: 0.05
Nodes (27): do_run_migrations(), run_async_migrations(), run_migrations_offline(), run_migrations_online(), check_dependencies(), check_postgres(), check_redis(), health_summary() (+19 more)

### Community 4 - "collector/app/error_handlers.py"
Cohesion: 0.08
Nodes (9): http_error_handler(), internal_error_handler(), register_error_handlers(), validation_error_handler(), http_error_handler(), internal_error_handler(), register_error_handlers(), validation_error_handler() (+1 more)

### Community 5 - "Notifier CI Workflow"
Cohesion: 0.06
Nodes (40): run, runs-on, steps, GITHUB_TOKEN, NOTIFIER_TEST_DSN, NOTIFIER_TEST_REDIS_ADDR, POSTGRES_DB, POSTGRES_PASSWORD (+32 more)

### Community 6 - "steps"
Cohesion: 0.46
Nodes (8): steps, steps, steps, name, run, uses, with, python-version

### Community 7 - "Bot"
Cohesion: 0.13
Nodes (20): Bot, ChatCleaner, subscriptionWizard, wizardCallback, wizardStep, Describe(), messageCommand(), callbackSubscriptionID() (+12 more)

### Community 8 - "consumer_test.go"
Cohesion: 0.06
Nodes (19): isBusyGroup(), NewConsumer(), streamLenWarnState(), runConsumer(), TestConsumerDeadLetterOnBadPayload(), TestConsumerDeadLetterOnMissingData(), TestConsumerDeliversAndAcks(), TestConsumerGroupCreateFailureIsFatal() (+11 more)

### Community 9 - "newTestClient"
Cohesion: 0.10
Nodes (14): API, NewClient(), newTestClient(), TestAnswerCallbackQuery(), TestGetUpdatesReceivesCallbackQuery(), TestOtherAPIErrorsNotRateLimited(), TestRateLimitedCarriesRetryAfter(), TestRateLimitedWithoutParametersUsesDefault() (+6 more)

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
Cohesion: 0.21
Nodes (10): Alembic migrations (schema core), CI required checks (notifier lint/test, gitleaks, docker compose), Secrets via .env, gitleaks (secret leak detection), require-ci ruleset, SQL migrations (schema notifier), Pull request template, PR checklist (branch, contracts, migrations, schema isolation, secrets) (+2 more)

### Community 15 - "Compose Logging"
Cohesion: 0.27
Nodes (12): logging, logging, logging, driver, options, logging, logging, max-file (+4 more)

### Community 16 - "Core API Listings (TZ)"
Cohesion: 0.15
Nodes (14): GET /api/v1/listings (фильтры, сортировка, пагинация), GET /api/v1/listings/{id} (карточка), 3.5 Кэш (ключ с хэшем фильтров, TTL 600 с), 6.5 Границы ответственности команды, cache:version и инвалидация кэша, core-api (FastAPI, порт 8000), НФТ-10: p95 GET списка <300 мс с кэшем, <500 мс без, НФТ-12: Ошибки JSON API {error, message} (+6 more)

### Community 17 - "Client"
Cohesion: 0.17
Nodes (8): City, Client, Country, eventJSON, healthProber, fresh(), parallelProbe(), probeResult

### Community 18 - "services"
Cohesion: 0.11
Nodes (18): build, command, depends_on, restart, services, core-migrations, volumes, mock-avito-state (+10 more)

### Community 19 - "Notifier Requirements (TZ)"
Cohesion: 0.17
Nodes (12): 3.1 Объявление и валидация, 4.2 Данные PostgreSQL (схемы core и notifier), notifier (Go, go-redis, Telegram Bot API, порт 8080), PostgreSQL (схемы core и notifier, порт 5432), Redis (кэш, SET, Streams, порт 6379), Telegram Bot API (канал доставки уведомлений), НФТ-5: Volumes для PostgreSQL и Redis, НФТ-6: Миграции (Alembic core, SQL notifier) до готовности сервисов (+4 more)

### Community 20 - "Core API (Python, FastAPI, SQLAlchemy, port 8000)"
Cohesion: 0.09
Nodes (28): redis (redis-py) 8.1.0, AvitoApiAdapter, POST /collect/run (background batch collection), Collector (Python, httpx, Jinja2, HTMX, port 8001), Consumer group delivery (XREADGROUP, XACK, XAUTOCLAIM), content_hash (cross-source duplicate linking), Core API (Python, FastAPI, SQLAlchemy, port 8000), Daniil Matveev (Go notifier, Telegram, Compose) (+20 more)

### Community 21 - "Core API Dependencies"
Cohesion: 0.12
Nodes (14): python-ci workflow (ruff and tests), anyio 4.15.1, asyncpg 0.32.0, httpx2, pytest, FastAPI 0.162.0, opentelemetry-api 1.45.1, pydantic 2.14.1 (+6 more)

### Community 22 - "collector/app/static/htmx.min.js"
Cohesion: 0.08
Nodes (104): A(), ae(), ar(), at(), B(), be(), br(), bt() (+96 more)

### Community 23 - "core-api"
Cohesion: 0.13
Nodes (18): depends_on, build, condition, depends_on, ports, restart, condition, condition (+10 more)

### Community 24 - "Reference Data (TZ)"
Cohesion: 0.24
Nodes (10): GET /api/v1/cities?country=BY, GET /api/v1/countries, GET /api/v1/currencies, GET /api/v1/sources, Курс rate_to_usd и округление ROUND_HALF_UP до целого USD, 3.2 Валюты и время (Decimal, NUMERIC, UTC/Europe/Minsk), 3.7 Справочники стран и городов, ФТ-1.3: Нормализация (USD, HTML, комнаты, справочники) (+2 more)

### Community 25 - "mock-avito/app/static/htmx.min.js"
Cohesion: 0.08
Nodes (104): A(), ae(), ar(), at(), B(), be(), br(), bt() (+96 more)

### Community 26 - "test_adapters.py"
Cohesion: 0.06
Nodes (28): AvitoApiAdapter, published_moment(), _reason(), AdapterError, SourceConfigError, make_adapter(), test_broken_items_skipped_with_reason(), test_fetch_new_failed_page_does_not_mark_record_processed() (+20 more)

### Community 27 - "Compose Healthchecks"
Cohesion: 0.51
Nodes (11): healthcheck, healthcheck, interval, retries, start_period, test, timeout, healthcheck (+3 more)

### Community 28 - "Collector Compose Service"
Cohesion: 0.50
Nodes (4): build, ports, restart, collector

### Community 29 - "Deduplication Rules"
Cohesion: 0.38
Nodes (7): Дедупликация по паре (source, external_id), 3.3 Дедупликация (url_hash, content_hash, dedup:urls), content_hash — связь «возможный дубль» между источниками, Redis SET dedup:urls, url_hash — SHA-256 от сериализации (source, external_id), ФТ-1.5: Redis-дедупликация Collector, ФТ-3.5: Журнал дедупликации уведомлений (user_id, listing_id)

### Community 30 - "Notifier SQL Schema"
Cohesion: 0.36
Nodes (7): notifications_log_deferred_idx, notifications_log_rate_idx, notifier.notifications_log, notifier.subscriptions, notifier.users, subscriptions_chat_id_idx, notifications_log_available_idx

### Community 31 - "collector/tests/conftest.py"
Cohesion: 0.06
Nodes (17): anyio_backend(), _created_handler(), fake_redis(), FakeCoreApi, FakeRedis, FakeSource, load_fixture(), make_raw() (+9 more)

### Community 32 - "Redis Compose Service"
Cohesion: 0.33
Nodes (6): command, image, ports, restart, volumes, redis

### Community 33 - "DictsService"
Cohesion: 0.08
Nodes (19): DictsService, DictsSnapshot, _entry(), _is_str_list(), _key(), _rate(), _text(), error_text() (+11 more)

### Community 34 - "notifier"
Cohesion: 0.14
Nodes (12): HTTP, notifier, Telegram-бот, Запуск, Компоненты (`internal/`), Миграции, Переменные окружения, Статус (+4 more)

### Community 35 - "CollectRunner"
Cohesion: 0.07
Nodes (7): ListingAdapter, _start_background(), CollectRunner, _now_iso(), RunInfo, StreamStats, wait_run_done()

### Community 36 - "SECURITY.ru.md"
Cohesion: 0.40
Nodes (4): Private vulnerability reporting, Политика безопасности, Сообщение об уязвимости, SECURITY.md (Security Policy)

### Community 49 - "New"
Cohesion: 0.21
Nodes (9): mutableValidator, stubValidator, Validator, New(), TestMenuShowsMainMenuWithoutRegistering(), TestStartEnsuresUser(), TestStopDeletesUserAndReportsCount(), TestStoreErrorShowsNeutralText() (+1 more)

### Community 50 - "context.Context"
Cohesion: 0.08
Nodes (12): createFailure, errStore, recordingStore, Subscription, collectSubscriptions(), derefStr(), scanSubscription(), ChatCleaner (+4 more)

### Community 51 - "sql-to-er.py"
Cohesion: 0.09
Nodes (18): test_cyrillic_and_html_in_data(), add_foreign_key(), entity_name(), main(), Model, parse_alter_table(), parse_column(), parse_create_table() (+10 more)

### Community 52 - "test_postgres_listing_store.py"
Cohesion: 0.11
Nodes (29): ListingPriceMismatchError, UnknownListingReferenceError, PostgresListingStore, anyio_backend(), listing_data(), outbox_listing(), pg_engine(), price_client() (+21 more)

### Community 53 - "asyncio"
Cohesion: 0.08
Nodes (16): _decimal_for_key(), invalidate_listings_cache(), _OutboxOperation, OutboxStore, publish_listing_event(), run_outbox_worker(), anyio_backend(), payload() (+8 more)

### Community 54 - "interactive_test.go"
Cohesion: 0.11
Nodes (38): callbackAnswer, fakeAPI, newTestBot(), TestStartSubscribeStopStartScenario(), TestStopRemovesAllSubscriptions(), TestStopWithoutCleanerStillWorks(), TestSubscribeLimitTenPerUser(), TestSubscribeRejectsWhenDictsUnavailable() (+30 more)

### Community 55 - "collector/app/main.py"
Cohesion: 0.07
Nodes (8): AsyncTokenBucketRateLimiter, test_core_client_check_health_bypasses_rate_limiter_and_uses_short_timeout(), test_core_client_does_not_retry_422_validation_error(), test_core_client_retries_429_with_http_date_retry_after(), test_core_client_retries_503_with_retry_after(), test_core_client_total_timeout_includes_rate_limiter_wait(), test_rate_limiter_enforces_burst_and_refill(), test_rate_limiter_rejects_invalid_params()

### Community 56 - "pytest"
Cohesion: 0.17
Nodes (35): normalize(), dicts_snapshot(), raw(), test_area_optional_and_quantized(), test_area_rounded_to_zero_rejected(), test_bad_deal_type_rejected(), test_bad_url_rejected(), test_city_alias_canonicalized() (+27 more)

### Community 57 - "json"
Cohesion: 0.09
Nodes (14): build_content_hash(), build_url_hash(), run_alembic(), temporary_database(), _apply_notifier_sql(), _create_probe(), _lifecycle(), test_migrations_full_cycle() (+6 more)

### Community 58 - "postgres"
Cohesion: 0.07
Nodes (37): runs-on, services, steps, runs-on, services, steps, MIGRATION_TEST_DSN, POSTGRES_DB (+29 more)

### Community 59 - "mock-avito/app/main.py"
Cohesion: 0.10
Nodes (19): generate_batch(), generate_stream_item(), make_broken(), _make_item(), mix_broken(), Place, _place(), _tz_from_offset() (+11 more)

### Community 60 - "postgres_listing_store.py"
Cohesion: 0.11
Nodes (10): _in_range(), _matches_filters(), build_listing_event(), OutboxEvent, ListingFields, CreateListingResult, ListingSearchResult, StoredListing (+2 more)

### Community 61 - "logging"
Cohesion: 0.07
Nodes (9): _probe_redis(), ready(), _within(), setup_logging(), upgrade(), downgrade(), _log_transfer(), upgrade() (+1 more)

### Community 62 - "test_publisher.py"
Cohesion: 0.10
Nodes (16): http_date(), make_publisher(), test_422_not_retried(), test_4xx_body_other_than_object_gives_status_only(), test_duplicate_200(), test_error_message_takes_only_present_fields(), test_exhausted_after_all_attempts(), test_network_error_retried() (+8 more)

### Community 63 - "test_runner.py"
Cohesion: 0.14
Nodes (25): dedup_hashes(), StubPublisher, test_all_sources_down_fails_the_run(), test_cycle_counts_and_marks_dedup(), test_cycle_stops_when_core_api_stays_down(), test_exhausted_delivery_not_marked(), test_external_api_failure_falls_back_to_mock_server(), test_external_api_is_used_when_mock_mode_off() (+17 more)

### Community 64 - "core-api/app/main.py"
Cohesion: 0.08
Nodes (7): create_db_engine(), ListingPageCache, lifespan(), root(), create_redis_client(), anyio_backend(), references()

### Community 65 - "listings.py"
Cohesion: 0.11
Nodes (14): ListingStore, create_listing(), DecimalJSONRequest, get_listing(), get_listing_page_cache(), get_listing_store(), list_listings(), _listing_data() (+6 more)

### Community 66 - "test_listings_http.py"
Cohesion: 0.08
Nodes (11): client(), payload(), redis_client(), test_create_returns_422_for_unknown_reference(), test_created_listing_is_published_by_worker(), test_list_listings_filters_by_area(), test_list_listings_sorts_by_created_at(), test_listings_bypasses_cache_outside_cacheable_pagination() (+3 more)

### Community 67 - "postgres_test.go"
Cohesion: 0.19
Nodes (24): assertSameInt(), assertSameInt64(), assertSameSub(), assertTablesEmpty(), mustAdd(), mustAddUser(), mustByChat(), mustCount() (+16 more)

### Community 68 - "runner.py"
Cohesion: 0.10
Nodes (9): _decimal(), MockAdapter, _vary(), RawListing, collector, Конвейер сбора (ФТ-1.1–1.8), Конфигурация и лимиты (ТЗ 3.6, НФТ-9, Issue #98), Локальный запуск и тесты (+1 more)

### Community 69 - "mock-avito/app/admin.py"
Cohesion: 0.17
Nodes (22): admin_bad_data(), admin_chaos(), admin_delay(), admin_mode(), admin_rate_limit(), admin_reset(), admin_state(), BadDataBody (+14 more)

### Community 70 - "test_pipeline.py"
Cohesion: 0.11
Nodes (11): CoreApiPublisher, _error_message(), make_publisher(), _no_sleep(), run_pipeline(), test_collector_and_core_agree_on_price_usd(), test_core_422_is_not_retried_and_not_marked(), test_incomplete_records_skipped_with_reason() (+3 more)

### Community 71 - "CoreApiClient"
Cohesion: 0.12
Nodes (6): CoreApiClient, CoreApiError, Реализованные маршруты (UI, health и сбор), wired_app(), factory(), test_core_client_aborts_when_retry_after_exceeds_timeout()

### Community 72 - "test_listing_store.py"
Cohesion: 0.19
Nodes (13): InMemoryListingStore, anyio_backend(), listing(), test_concurrent_duplicates_create_one_listing_and_event(), test_create_saves_listing_and_event(), test_duplicate_preserves_original_listing_and_event(), test_event_build_failure_does_not_save_listing(), test_failed_publication_stays_pending_until_successful_retry() (+5 more)

### Community 73 - "reaper_test.go"
Cohesion: 0.13
Nodes (9): inRange(), NewReaper(), compareStreamIDs(), TestReaperDeletesOnlyConfirmedBeforeMinPending(), TestReaperEmptyPendingUsesLastDelivered(), TestReaperNothingToCleanWhenGroupFresh(), TestReaperRaceNewPendingBetweenReads(), TestReaperSkipsAllWhenPendingAtHead() (+1 more)

### Community 74 - "httpx"
Cohesion: 0.13
Nodes (12): _make_client(), _sample_listing(), test_city_options_htmx_fragment(), test_detail_page_escapes_xss_and_blocks_unsafe_url(), test_detail_page_external_link_has_noopener_noreferrer(), handler(), test_health_live_exposes_only_non_secret_config(), test_listings_htmx_partial_returns_fragment_without_layout() (+4 more)

### Community 75 - "main"
Cohesion: 0.09
Nodes (20): Connect(), dsnFromEnv(), quoteValue(), TestDsnFromEnv(), ConsumerName(), DefaultLenWarnThreshold(), DefaultWorkers(), TestConsumerName() (+12 more)

### Community 76 - "NormalizeError"
Cohesion: 0.14
Nodes (13): _currency_rate(), _limited(), _limited_text(), NormalizeError, _parse_area(), _parse_photos(), _parse_published_at(), _parse_rooms() (+5 more)

### Community 77 - "RedisDedup"
Cohesion: 0.19
Nodes (7): RedisDedup, url_hash(), test_key_scoped_by_source(), test_mark_and_processed_in_dedup_urls_set(), test_redis_down_degrades_to_send(), test_redis_recovery_is_logged_once(), test_url_hash_follows_contract()

### Community 78 - "test_admin.py"
Cohesion: 0.09
Nodes (5): _clean_knobs(), test_admin_auth(), test_admin_auth_non_ascii_header(), test_bad_data_reset_deterministic(), test_delay_applies_to_limited_paths()

### Community 79 - "environment"
Cohesion: 0.10
Nodes (22): environment, COLLECTOR_ADMIN_KEY, COLLECTOR_CONNECT_TIMEOUT_SEC, COLLECTOR_HEALTH_TIMEOUT_SEC, COLLECTOR_HTTP_MAX_RETRIES, COLLECTOR_HTTP_TIMEOUT_SEC, COLLECTOR_INTERVAL_SEC, COLLECTOR_LOG_LEVEL (+14 more)

### Community 80 - "dicts/client_test.go"
Cohesion: 0.16
Nodes (14): matchCity(), New(), newServer(), TestCachedHealthy(), TestCacheServesRepeatedCalls(), TestHealthy(), TestStaleCacheWhenCoreAPIDown(), TestUnavailableWithoutCache() (+6 more)

### Community 81 - "scripts/README.md"
Cohesion: 0.11
Nodes (11): coreapi-p95.sh script, psql_q(), notifier-p95.sh script, pgbench-run.sh script, backup.sh script, restore-verify.sh script, check(), ui-headless.sh script (+3 more)

### Community 82 - "parse_test.go"
Cohesion: 0.13
Nodes (20): Наблюдение: диспетчер читает все подписки на каждое событие, parseBudget(), positivePrice(), priceChoice(), roomsChoice(), TestParseBudget(), ParseSubscription(), TestParseSubscription() (+12 more)

### Community 83 - "ui.py"
Cohesion: 0.21
Nodes (11): get_settings(), city_options(), _clean_filter_params(), format_price(), get_core_client(), health_live(), listing_detail_page(), listings_page() (+3 more)

### Community 84 - "test_stream.py"
Cohesion: 0.13
Nodes (4): stream_app(), test_fresh_item_sorts_first(), test_new_items_appear(), test_stream_item_reusable_generator()

### Community 85 - "test_admin_api.py"
Cohesion: 0.12
Nodes (5): test_collect_run_delivers_builtin_dump_end_to_end(), test_collect_run_fail_closed_without_key(), test_collect_run_requires_admin_key(), test_run_status_requires_admin_key(), block()

### Community 86 - "collector/tests/test_health.py"
Cohesion: 0.17
Nodes (11): hang(), ready_ok(), test_live(), test_ready_core_api_probe_is_its_readiness_under_health_timeout(), handler(), test_ready_degraded_on_core_outage(), test_ready_degraded_on_redis_down(), test_ready_ok_dicts_degraded() (+3 more)

### Community 87 - "migrate.go"
Cohesion: 0.18
Nodes (13): applied(), Apply(), migrationNames(), TestApplyOnEmptySchema(), TestApplyParallel(), TestMain(), TestVersionOfAndSort(), versionOf() (+5 more)

### Community 88 - "fastapi"
Cohesion: 0.14
Nodes (5): collect_run_status(), RunAccepted, start_collect_run(), require_admin_key(), Принципы безопасности и надёжности (НФТ-9, НФТ-15, Issue #102)

### Community 89 - "reference_data.py"
Cohesion: 0.21
Nodes (8): cities(), City, countries(), currencies(), Currency, NamedEntry, _rows(), sources()

### Community 90 - "2. Сценарии"
Cohesion: 0.12
Nodes (16): 0. Когда прогон возможен, 1. Предусловия, 2. Сценарии, 3. Критерии закрытия issue #20, 4. Инструменты, S10. Безопасность и ошибки (НФТ-1, 2, 3, 12), S1. Стартовая конфигурация, S2. Прямая публикация (без collector, доступен раньше остальных) (+8 more)

### Community 91 - "docs-links.yml"
Cohesion: 0.12
Nodes (15): runs-on, steps, jobs, check, name, on, pull_request, push (+7 more)

### Community 92 - "ListingCreate"
Cohesion: 0.24
Nodes (10): ListingCreate, payload(), test_invalid_value_is_rejected(), test_listing_photo_and_url_limits(), test_listing_text_limits(), test_minimal_listing_from_json(), test_optional_fields_accept_null(), test_photos_preserve_order_in_json() (+2 more)

### Community 93 - "docs/README.md"
Cohesion: 0.19
Nodes (7): ER-диаграмма схемы core, ER-диаграмма схемы notifier, Как перегенерировать, Как перегенерировать, Схема notifier, docs, Правила изменений (ТЗ 6.5, кратко)

### Community 94 - "core-api/tests/test_config.py"
Cohesion: 0.14
Nodes (4): clean_settings_env(), test_database_url_rejects_wrong_driver(), test_database_url_validation_error_hides_password(), test_zero_cache_ttl_is_rejected()

### Community 96 - "parse_retry_after"
Cohesion: 0.25
Nodes (6): parse_retry_after(), test_absent_header_is_no_pause(), test_delay_seconds(), test_http_date_is_measured_from_now(), test_http_date_without_clock_uses_now(), test_unparseable_header_is_no_pause()

### Community 97 - "Таблицы"
Cohesion: 0.14
Nodes (14): cities (ТЗ 3.7: уникальность города внутри страны), city_name_aliases (ТЗ 4.2: «таблица либо поле по решению Ильи» — выбрана таблица), countries (ТЗ 3.7), currencies (ТЗ 3.2: исходные курсы задаются миграциями), listing_duplicates (ТЗ 3.3: связь «возможный дубль», обе записи сохраняются), listing_photos (решение: отдельная таблица, не массив/JSONB), listings (ТЗ 3.1 + 3.3), outbox_events (ТЗ 4.3: transactional outbox, объявление + задание в одной транзакции) (+6 more)

### Community 98 - "graphify-pages.yml"
Cohesion: 0.14
Nodes (13): runs-on, concurrency, cancel-in-progress, group, jobs, build-and-deploy, name, on (+5 more)

### Community 99 - "main_test.go"
Cohesion: 0.36
Nodes (10): newMux(), decodeHealth(), newDictsFake(), TestHealthAlwaysOkWithDbField(), TestHealthLivenessNoNetwork(), TestHealthReadyDbDown(), TestHealthReadyDbModeOk(), TestHealthReadyMemoryModeOk() (+2 more)

### Community 100 - "test_listing_filters_http.py"
Cohesion: 0.24
Nodes (7): client(), test_http_filters_defaults(), test_http_filters_explain_invalid_combinations(), test_http_filters_openapi_query_parameters(), test_http_filters_parse_query_parameters(), test_http_filters_return_validation_error(), test_text_filter_length_limit()

### Community 101 - "http_error_handler"
Cohesion: 0.26
Nodes (6): _fail_response(), http_error_handler(), json_error(), ops_middleware(), search_listings(), validation_error_handler()

### Community 102 - "mock_data.py"
Cohesion: 0.31
Nodes (5): CitySpec, compute_price_usd(), generate_mock_listings(), test_mock_dump_is_deterministic_and_prices_match_round_half_up(), test_mock_dump_meets_tz_3_4_thresholds()

### Community 103 - "with"
Cohesion: 0.18
Nodes (11): steps, name, run, uses, with, commit_message, github_token, keep_files (+3 more)

### Community 104 - "env"
Cohesion: 0.22
Nodes (11): CORE_API_LOG_LEVEL, DATABASE_URL, MIGRATION_TEST_DSN, POSTGRES_DB, POSTGRES_HOST, POSTGRES_PASSWORD, POSTGRES_PORT, POSTGRES_USER (+3 more)

### Community 105 - "pytest"
Cohesion: 0.18
Nodes (11): pytest, image, options, ports, runs-on, services, image, options (+3 more)

### Community 106 - "smoke-flow.sh"
Cohesion: 0.40
Nodes (10): bad(), cleanup(), ok(), poll_count(), psql_q(), redis_cli(), redis_xlen(), smoke-flow.sh script (+2 more)

### Community 107 - "collector/tests/test_config.py"
Cohesion: 0.33
Nodes (7): test_collector_admin_key_overrides_shared_admin_key(), test_empty_core_api_url_fails_fast(), test_empty_optional_source_settings_mean_not_set(), test_settings_defaults(), test_settings_env_overrides_and_normalization(), test_settings_fail_fast_on_invalid_values(), test_settings_hide_secrets_from_repr()

### Community 108 - "Быстрый старт по схеме core — для разработчиков"
Cohesion: 0.20
Nodes (10): Outbox (ТЗ 4.3), Быстрый старт по схеме core — для разработчиков, Дедупликация (ТЗ 3.3) — контракт для реализации, Деньги (ТЗ 3.2), Идентичности и массовая вставка (важно для дампа), Карта таблиц, Подъём базы, Роли (миграции 0002 и 0004) (+2 more)

### Community 109 - "Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1)"
Cohesion: 0.20
Nodes (10): Анализ запросов и индексов схемы core (НФТ-10, ТЗ 6.1), Запросы (по contracts.md) и результаты, Как воспроизвести, Как воспроизвести, Методика, Наблюдение: available_at, Наблюдения (решить после реальных запросов, не менять молча), ПопBatch: была находка — уже внедрена (PR #72) (+2 more)

### Community 110 - "ci.yml"
Cohesion: 0.20
Nodes (9): concurrency, cancel-in-progress, group, name, on, pull_request, push, branches (+1 more)

### Community 111 - "ParseEvent"
Cohesion: 0.20
Nodes (9): int64OrZero(), isAlphaUpper2(), isHexDigit(), ParseEvent(), strOrEmpty(), validUUID(), TestParseEventAddressNull(), TestParseEventRejects() (+1 more)

### Community 112 - "notifier-p95.sh — p95 доставки уведомлений (НФТ-11)"
Cohesion: 0.20
Nodes (9): coreapi-p95.sh — p95 времени GET списка (НФТ-10), notifier-p95.sh — p95 доставки уведомлений (НФТ-11), scripts/bench — бенчмарки, Замер «без кэша» (< 500 мс) — вручную, Ограничения, Переменные окружения, Предусловия, Что делает скрипт (+1 more)

### Community 115 - "strip_html"
Cohesion: 0.22
Nodes (3): strip_html(), _TextExtractor, test_strip_html_broken_markup_falls_back()

### Community 116 - "CICD.md"
Cohesion: 0.22
Nodes (6): .github, Workflows ([workflows/](workflows/)), Заметки, Скрипты и конфиги, version, check-md-links.sh script

### Community 117 - "mock-avito"
Cohesion: 0.22
Nodes (8): mock-avito, Данные, Запуск, Как с ним работает Collector, Переменные окружения, Ручки источника (их использует Collector), Тесты, Управление (X-Admin-Key)

### Community 118 - "FormatEvent"
Cohesion: 0.25
Nodes (8): FormatEvent(), TestFormatEventGiantCurrencyUnconditionalTier(), TestFormatEventNewContract(), TestFormatEventNilAddressUnchanged(), TestFormatEventShortEventUnchanged(), TestFormatEventTruncatesGiantURL(), TestFormatEventTruncatesLongAddress(), truncateRunes()

### Community 119 - "wire_state"
Cohesion: 0.43
Nodes (3): lifespan(), run_app(), wire_state()

### Community 120 - "Чек-лист ручной проверки веб-интерфейса collector (ФТ-1.7, НФТ-15, Issue #102)"
Cohesion: 0.29
Nodes (5): 1. Список объявлений (`GET /`), 2. Карточка объявления (`GET /item/{id}`), 3. Пустые результаты, ошибки API и XSS-гигиена, 4. Автоматизированная headless-проверка (`scripts/qa/ui-headless.sh`), Чек-лист ручной проверки веб-интерфейса collector (ФТ-1.7, НФТ-15, Issue #102)

### Community 121 - "core-api"
Cohesion: 0.29
Nodes (6): core-api, Запуск, Переменные окружения, Планируется, Тесты, Что есть сейчас

### Community 122 - "Отчёт приёмочного замера НФТ-11 (p95 задержки доставки)"
Cohesion: 0.29
Nodes (6): Вердикт, Границы этого замера, Отклонения в ходе замера (зафиксировано для честности), Отчёт приёмочного замера НФТ-11 (p95 задержки доставки), Результат, Условия замера (НФТ-10: «фиксируются машина, состав данных и фильтры»)

### Community 123 - "on"
Cohesion: 0.29
Nodes (7): on, pull_request, push, workflow_dispatch, paths, branches, paths

### Community 127 - "mock-avito"
Cohesion: 0.33
Nodes (6): build, ports, profiles, restart, volumes, mock-avito

### Community 128 - "Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой)"
Cohesion: 0.33
Nodes (5): Демо-сценарий сдачи (черновик Даниила; порядок показа согласуется с командой), До демонстрации (подготовка, ~10 минут), Запасные ответы на вопросы комиссии, Кто что показывает, Порядок показа

### Community 129 - "db-roles-setup.sh"
Cohesion: 0.53
Nodes (5): check_pair(), check_role_name(), issue_password(), PGPASSWORD, db-roles-setup.sh script

### Community 132 - "db-roles-setup"
Cohesion: 0.40
Nodes (5): entrypoint, image, restart, volumes, db-roles-setup

### Community 133 - "postgres"
Cohesion: 0.40
Nodes (5): image, ports, restart, volumes, postgres

### Community 134 - "Резервное копирование и проверка восстановления"
Cohesion: 0.40
Nodes (5): Дамп, Проверка восстановления (обязательно для каждого дампа), Расписание и хранение, Резервное копирование и проверка восстановления, Что покрывается

### Community 135 - "Отчёт приёмочного замера НФТ-10 (p95 времени GET списка)"
Cohesion: 0.40
Nodes (5): Вердикт, Отклонения и границы (для честности), Отчёт приёмочного замера НФТ-10 (p95 времени GET списка), Результат, Условия замера (НФТ-10: «фиксируются машина, состав данных и фильтры»)

### Community 136 - "python-ci.yml"
Cohesion: 0.40
Nodes (4): concurrency, cancel-in-progress, group, name

### Community 137 - "jobs"
Cohesion: 0.40
Nodes (5): jobs, openapi-gate, ruff, runs-on, runs-on

### Community 138 - "strategy"
Cohesion: 0.50
Nodes (5): service, strategy, strategy, fail-fast, matrix

### Community 139 - "test_dicts_sync.py"
Cohesion: 0.60
Nodes (3): _core_dicts(), test_mock_cities_in_core(), test_mock_countries_in_core()

### Community 142 - "notifier"
Cohesion: 0.50
Nodes (4): build, ports, restart, notifier

## Knowledge Gaps
- **61 isolated node(s):** `notifier`, `PGPASSWORD`, `4.6 Необязательный mock-сервер источника`, `НФТ-3: X-Admin-Key для /debug/*, /collect/run и статусов`, `ФТ-1.7: Веб-интерфейс Jinja2 + HTMX` (+56 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 900 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Компоненты (`internal/`)` connect `notifier` to `context.Context`, `postgres_test.go`, `runner.py`, `ParseEvent`?**
  _High betweenness centrality (0.263) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `normalize()` (e.g. with `DictsSnapshot` and `.canonical_city()`) actually correct?**
  _`normalize()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `notifier`, `PGPASSWORD`, `4.6 Необязательный mock-сервер источника` to the rest of the system?**
  _61 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `testing.T` be split into smaller, more focused modules?**
  _Cohesion score 0.051393188854489166 - nodes in this community are weakly interconnected._
- **Why does `RawListing` connect `runner.py` to `test_adapters.py`, `notifier`, `CollectRunner`, `pytest`, `test_pipeline.py`, `NormalizeError`, `RedisDedup`, `docs/README.md`, `ListingPayload`?**
  _High betweenness centrality (0.246) - this node is a cross-community bridge._
- **Are the 12 inferred relationships involving `ListingFilters` (e.g. with `InMemoryListingStore` and `_matches_filters()`) actually correct?**
  _`ListingFilters` has 12 INFERRED edges - model-reasoned connections that need verification._
- **Should `Core API Health` be split into smaller, more focused modules?**
  _Cohesion score 0.05069124423963134 - nodes in this community are weakly interconnected._