# Real Estate Pro

[English](README.md) | [Русский](README.ru.md)

![CI](https://github.com/Ruv1c0n/real-estate-pro/actions/workflows/ci.yml/badge.svg)
![python-ci](https://github.com/Ruv1c0n/real-estate-pro/actions/workflows/python-ci.yml/badge.svg)
![migrations](https://github.com/Ruv1c0n/real-estate-pro/actions/workflows/migrations.yml/badge.svg)
![docs-links](https://github.com/Ruv1c0n/real-estate-pro/actions/workflows/docs-links.yml/badge.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)

Учебный командный проект (4 человека): микросервисный агрегатор объявлений об аренде и продаже квартир с поиском и Telegram-уведомлениями.

Моя часть: нотификатор на Go (Telegram Bot API, Redis Streams), Telegram-бот, совместный запуск сервисов.

## Стек и сервисы

| Компонент | Стек / порт | Назначение |
|---|---|---|
| `core-api` | Python, FastAPI, SQLAlchemy, Alembic / 8000 | Объявления, поиск, справочники, кэш, outbox, публикация событий |
| `collector` | Python, httpx, Jinja2, HTMX / 8001 | API-адаптер, mock-данные, нормализация, доставка, веб-маршруты |
| `notifier` | Go, go-redis, Telegram Bot API / 8080 | Пользователи, подписки, Streams, задания и отправка уведомлений |
| `postgres` | PostgreSQL / 5432 | Схемы `core` и `notifier` |
| `redis` | Один экземпляр Redis 7+ / 6379 | Кэш, предварительная дедупликация, Streams |

Парсинг HTML площадок не используется. Необязательный mock-сервер может быть добавлен отдельным Compose-профилем; три основных сервиса работают без него.

## Поток данных

```mermaid
flowchart LR
    S[Источник / mock] --> C[Collector]
    C -- POST /api/v1/listings --> A[Core API]
    A <--> DB[(PostgreSQL<br/>listings + outbox)]
    A -- XADD listings.new --> R[(Redis Streams)]
    A --> CACHE[Кэш]
    R --> NT[Notifier]
    NT <--> NDB[(PostgreSQL<br/>журнал + очередь)]
    NT --> TG[Telegram]
```

1. Адаптер преобразует ответ источника во внутренний `RawListing`. Mock-адаптер читает тот же внутренний формат из локального дампа.
2. Collector нормализует данные и вызывает `POST /api/v1/listings`.
3. Core API одной транзакцией сохраняет объявление и outbox-задание. Повторная отправка возвращает существующую запись.
4. Фоновая задача Core API инвалидирует кэш и добавляет событие в Redis Stream `listings.new`.
5. Notifier читает событие через consumer group, сохраняет задания доставки в PostgreSQL и подтверждает событие.
6. Задания отправляются в Telegram с учётом лимитов. Без токена совпадения пишутся в лог.

Collector и notifier не обращаются к схеме `core` напрямую: только через API и события.

## Источники и mock-режим

Обязательны два адаптера: `AvitoApiAdapter` и `MockAdapter`.

Реальный адаптер реализуется по конкретному документированному методу API Авито с необходимыми правами и авторизацией. Доступ к глобальному поиску, тариф или способ передачи учётных данных не предполагаются без проверки документации метода. Без реквизитов адаптер проверяется на фикстурах; это не заменяет проверку на реальном API. Демонстрация не требует покупки аккаунта.

Дамп содержит минимум 500 синтетических объявлений для 5 стран и 10 городов. Он хранит внутренний `RawListing`; образцы внешнего ответа API используются отдельно для тестов адаптера. Mock-данные для нескольких стран не выдаются за ответ Авито.

Два режима mock:

| Режим | Поведение |
|---|---|
| `batch` | Обработка дампа целиком вручную или по расписанию; внешние ID стабильны |
| `stream` | Новые объекты создаются по одному с интервалом 5–30 секунд; пакетный планировщик отключён, ручной импорт доступен |

Новый сгенерированный объект получает уникальный `external_id`; повтор доставки этого объекта сохраняет ID. Fallback реального источника на mock явно отражается в логах и `source=mock`.

## Запуск текущего каркаса

Нужен Docker с Compose, например Docker Desktop.

```bash
git clone https://github.com/Ruv1c0n/real-estate-pro.git
cd real-estate-pro
docker compose up --build
```

Для включения уже имеющегося Telegram-бота скопируйте `.env.example` в `.env` рядом с `docker-compose.yml` и заполните:

```dotenv
TELEGRAM_BOT_TOKEN=ваш_токен
ADMIN_KEY=ключ_для_debug_event
```

Без токена notifier пишет совпадения в stdout. В текущем Compose `MOCK_MODE` задан непосредственно как `true`; Python-логика mock пока отсутствует. Добавление переменной в `.env` само по себе не меняет значение, жёстко заданное в Compose.

После запуска каркаса:

- `http://localhost:8000` — core-api: отданы `/health`, `/health/live` и `/health/ready`, а также API объявлений (POST/GET с фильтрами, pg-стор, публикация outbox) и справочники; кэш списков — в PR #138.
- `http://localhost:8001` — заглушка collector: HTTP-сервер запущен, полноценного приложения пока нет.
- `http://localhost:8080/health` — проверка notifier: доступность Redis и справочников Core API, режим доставки (telegram/log).
- `http://localhost:8080/health/ready` — проверка готовности: 200, только когда доступны Redis, справочники Core API и — в db-режиме — PostgreSQL; иначе 503 с тем же JSON-телом.
- `POST http://localhost:8080/debug/event` с заголовком `X-Admin-Key` — демо-событие: тело валидируется и публикуется в стрим `listings.new`, проходя обычный путь доставки. Без заданного `ADMIN_KEY` эндпоинт отвечает 404.

Логи и остановка:

```bash
docker compose logs -f
docker compose down
```

`docker compose down -v` удаляет volumes, включая данные PostgreSQL. Для обычной остановки используйте команду без `-v`.

## Целевая конфигурация по ТЗ

Добавлены `.env.example`, Redis volume/AOF/noeviction и проверки готовности notifier. Этап 2 notifier реализован: встроенный раннер автоматически применяет при старте SQL-миграции схемы `notifier` из `notifier/migrations/` (готовит Илья; сейчас `0001`, `0002`, `0003`), а подписки, журнал уведомлений, счётчики лимита 30/час и отложенные задания хранятся в PostgreSQL. Если не заданы ни `DATABASE_URL`, ни переменные `POSTGRES_*`, notifier работает в memory-режиме (fallback: подписки живут до рестарта); если переменные заданы, но PostgreSQL недоступен на старте, сервис завершается фатальной ошибкой (fail-fast).

Как понять режим: при старте в memory-режиме notifier пишет в лог `DB disabled: running in memory mode`, а поле `db` в телах `GET /health` и `GET /health/ready` отражает наличие пула PostgreSQL. `db: false` при отсутствии пула (`nil`) — это memory-режим, а не авария, и readiness он не понижает.

После заполнения `.env` запуск выполняется одной командой `docker compose up --build`.

| Настройка | Назначение / значение |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Без токена — log-режим; реализовано в notifier |
| `POSTGRES_*` | Адрес PostgreSQL по частям (`HOST`, `PORT`, `USER`, `PASSWORD`, `DB`); так notifier и core-api получают его в Compose |
| `POSTGRES_SSLMODE` | Режим TLS для подключения notifier к PostgreSQL (`sslmode` в собранном DSN); пустое значение означает `disable` — встроенный дефолт |
| `DATABASE_URL` | Только для локального Core API (`postgresql+asyncpg`); notifier проверяет её первой — до `POSTGRES_*` — как legacy-DSN. Работают только форматы, которые разбирает pgx: значение `+asyncpg` из `.env.example` уронит локальный запуск notifier |
| `REDIS_URL` | Адрес Redis; сейчас задан в Compose |
| `CORE_API_URL` | Адрес Core API для collector и справочников notifier |
| `NOTIFIER_NOTIFICATIONS_PER_HOUR` | Лимит уведомлений Telegram за скользящий час на пользователя (ТЗ 3.6; по умолчанию значение ТЗ — 30). Мусорное или неположительное значение — фатальная ошибка старта |
| `NOTIFIER_WORKERS` | Размер пула воркеров consumer'а `listings.new` (ТЗ 3.6; по умолчанию значение ТЗ — 8) |
| `NOTIFIER_STREAM_LEN_THRESHOLD` | Мягкий порог WARN длины стрима `listings.new` (симптом отставания consumer'а; по умолчанию 10000), WARN не влияет на доставку и не обрезает стрим |
| `NOTIFIER_STREAM_CLEANUP_INTERVAL` | Период безопасной очистки стрима — удаляются только подтверждённые записи за границей min-pending (ТЗ 4.3; по умолчанию 5m) |
| `MOCK_MODE` | `true` по умолчанию; требуется подключить к конфигурации collector |
| `MOCK_PUBLISH_MODE` | `batch` по умолчанию или `stream`; предстоит реализовать |
| Ключ администратора | Переменная `ADMIN_KEY`, заголовок `X-Admin-Key`; пустое значение выключает `/debug/event` |
| Учётные данные API | Набор переменных определяется выбранным методом и его авторизацией |

Параметры по умолчанию: TTL кэша 600 с, сбор раз в 15 минут, до пяти повторов отправки после первой попытки с задержками 1–30 с, до 10 подписок и 30 уведомлений за скользящий час на пользователя, восемь воркеров notifier. Время обмена — UTC; отображение и расписание — Europe/Minsk.

## Целевой API

| Метод и путь | Назначение |
|---|---|
| `POST /api/v1/listings` | Новое объявление: 201 `{id, created:true}`; дубль: 200 `{id, created:false}` |
| `GET /api/v1/listings` | Поиск, сортировка и пагинация; ответ `{items, total, page, size}` |
| `GET /api/v1/listings/{id}` | Карточка; 404 при неизвестном ID |
| `GET /api/v1/countries` | Страны |
| `GET /api/v1/cities?country=BY` | Города выбранной страны |
| `GET /api/v1/sources` | Источники |
| `GET /api/v1/currencies` | Валюты и курсы |
| `POST /collect/run` | Фоновый пакетный сбор: 202 с `run_id`; 409, если уже выполняется |
| `GET /collect/runs/{run_id}` | Состояние пакетного сбора |
| `POST /debug/event` | Валидация и добавление тестового события в Streams |
| `GET /health` | Состояние сервиса и его зависимостей |
| `GET /health/ready` | Готовность: 200, только когда доступны Redis, справочники и (в db-режиме) PostgreSQL; иначе 503 с тем же телом |

Служебные маршруты collector и `/debug/*` защищаются `X-Admin-Key`. Core API предоставляет OpenAPI на `/docs`.

Фильтры: `deal_type`, `country`, `city`, `price_min`, `price_max`, `rooms`, `area_min`, `area_max`, `source`. Сортировка `sort`: `price_asc`, `price_desc`, `date_asc`, `date_desc` (по умолчанию); при равенстве используется `id`. `page` начинается с 1, `size` — 20 по умолчанию, максимум 100. Ошибки JSON API, включая 422: `{error, message}`.

Обязательные поля объявления: `source`, `external_id`, `url`, `deal_type`, `country`, `city`, `price`, `currency`, `price_usd`, `rooms`. `rooms` — целое ≥0, `0` означает студию; `null` недопустим. `title`, адрес, площадь, этаж, описание, фото и дата источника необязательны.

## Справочники, цены и дубли

- Страна: код ISO alpha-2, например `BY`. Город: каноническое латинское название, например `Minsk`, однозначное внутри страны. Альтернативы «Минск»/«Мінск» преобразуются через справочник; неизвестный или неоднозначный город даёт 422.
- `rate_to_usd` — цена единицы валюты в USD. Цена пересчитывается через Decimal и округляется `ROUND_HALF_UP` до целого USD; PostgreSQL использует NUMERIC. Источник курса — справочник Core API.
- Тождество — `(source, external_id)`; PostgreSQL обеспечивает уникальность даже при параллельных запросах. Хэш Redis отмечается после успешного ответа API.
- `content_hash` связывает возможные дубли между источниками, сохраняя обе записи; неполные данные не используются для автоматического связывания.
- TTL списков — 10 минут; ключ учитывает параметры, пагинацию и `cache:version`. После отказа Redis старый кэш не используется до успешной инвалидации.

## Событие `listings.new` — Redis Streams

Целевой формат: поле `data` содержит JSON. `event_id` — UUID outbox-задания, устойчивый при повторах; `id` — ID объявления в Core API.

```json
{
  "event_id": "550e8400-e29b-41d4-a716-446655440000",
  "id": 123,
  "source": "mock",
  "deal_type": "rent",
  "country": "BY",
  "city": "Minsk",
  "rooms": 1,
  "price": 380,
  "currency": "USD",
  "price_usd": 380,
  "address": "ул. Примерная, 1",
  "url": "https://example.com/listing/123",
  "created_at": "2026-10-27T10:00:00Z"
}
```

`event_id`, `source`, `country`, `city`, `currency`, `url` — строки; `id` — целое >0; `rooms` — целое ≥0; `deal_type` — `rent`/`sale`; цены — числа >0; `address` — строка или `null`; `created_at` — ISO 8601 UTC. Все ключи присутствуют. `area_m2`, `title` и `description` в базовое событие не входят; подписки по площади не фильтруются.

Доставка:

- Core API: `XADD listings.new * data <json>` после фиксации объявления и outbox в PostgreSQL. При отказе Redis задание остаётся для повтора.
- Notifier: группа `notifier` создаётся с начальной позицией `0` и `MKSTREAM`; чтение через `XREADGROUP`. Pending старше 30 с восстанавливается через `XAUTOCLAIM`; долгая обработка требует продления владения.
- `XACK` выполняется после сохранения заданий доставки. Некорректный payload сначала попадает в `listings.dead` с причиной, затем подтверждается.
- Модель доставки событий — как минимум один раз. Уникальная пара пользователя и объявления, резервирование и журнал предотвращают обычные повторы уведомлений. Неопределённый результат внешней отправки получает статус `unknown`; абсолютное exactly-once Telegram не гарантируется.
- Лимит пользователя откладывает отправку в PostgreSQL, а не удаляет уведомление. Log-режим учитывается отдельно от Telegram.
- 10 000 событий — мягкий порог контроля. Безусловная обрезка `MAXLEN` не используется: удалять можно только безопасно обработанные записи с учётом pending и ещё не прочитанных событий.
- Redis должен использовать volume, AOF `appendfsync everysec` и `noeviction`. Перезапуск notifier не теряет события; авария Redis может потерять последний интервал AOF. Удаление volume и потеря диска не покрываются гарантией.

## Telegram-команды

| Команда | Действие по ТЗ |
|---|---|
| `/start` | Регистрация пользователя |
| `/subscribe` | Создание подписки с проверкой справочников |
| `/list` | Свои подписки |
| `/unsubscribe <id>` | Удаление своей подписки |
| `/stop` | Удаление пользователя, подписок, журнала и отложенных заданий |

## Границы масштабирования (одиночный инстанс)

ТЗ ориентировано на один экземпляр каждого сервиса, и часть корректности
доставки на этом построена. Осознанные одиночно-инстансные допущения
(каждое задокументировано в коде):

- **notifier — ровно один инстанс**: клейм доставки in-process
  (`chatLocks`/`inFlight` в `notify.go`), флашер отложенных рассчитан на
  одного исполнителя, у reaper'а нет leader election. Второй инстанс дал бы
  двойную доставку; дедуп журнала погасил бы задвоение записи, но
  пользователь увидел бы повторные сообщения.
- **core-api** — outbox-воркер использует `FOR UPDATE SKIP LOCKED` (пережил
  бы N воркеров), но рассчитан на один; сам дедуп объявлений — на уровне
  БД и от числа инстансов не зависит. Кэш справочников (когда включён) —
  in-process на каждый инстанс: при N инстансах путь инвалидации
  `cache:version` в Redis нужно проверить и задокументировать
  (доработка карточки 08-А, ФТ-2.4).
- **collector** — «параллельные циклы одного источника не допускаются»
  (ФТ-1.4) обеспечивается в-process.
- **Telegram** — long polling предполагает одного потребителя; путь к
  нескольким инстансам — webhook + очередь.

Если второй инстанс понадобится: перенос клейма доставки на уровень БД
(`claimed_at` + `UPDATE ... RETURNING`), advisory-lock leader election
для reaper'а и флашера, распределённый лок для циклов collector'а.

## Команда

| Участник | Ответственность |
|---|---|
| Илья Голубев | Обе схемы PostgreSQL, миграции, справочники, связи, индексы, роли, резервное копирование |
| Дима Будаев | HTML/CSS и шаблоны по примерам, mock-данные, ручные проверки, документация |
| Тимур Гаджигасанов | Core API и collector, нормализация, кэш, outbox, публикация Streams, веб-маршруты |
| Даниил Матвеев | Go-notifier, Telegram, чтение Streams и доставка, Docker Compose и интеграция |

## Документация

- [Real_Estate_Pro_TZ.pdf](docs/Real_Estate_Pro_TZ.pdf) — ТЗ (требования пронумерованы: ФТ-x.x функциональные, НФТ-x нефункциональные).
- [docs/contracts.md](docs/contracts.md) — актуальные контракты между сервисами (Redis Streams, справочники, outbox). При расхождении с этим README приоритет у contracts.md.
- [Contributing](CONTRIBUTING.ru.md) — правила веток и коммитов, CI и требования ТЗ к изменению контрактов.
- [docs/incident-runbook.md](docs/incident-runbook.md) — runbook для дежурного: симптом → диагноз → действия (карточка 09).
- Доки сервисов: [notifier](notifier/README.md), [core-api](core-api/README.md), [collector](collector/README.md).
- CI/CD репозитория: [.github/CICD.md](.github/CICD.md) — workflows, гвард ссылок, шаблон PR, Dependabot.

### Архитектура и диаграммы (GitHub Pages)

- [Диаграмма архитектуры](https://ruv1c0n.github.io/real-estate-pro/architecture.html) — сервисы, порты, потоки данных; пунктирные рёбра — контракты, заявленные, но ещё не реализованные.
- [Trail-граф](https://ruv1c0n.github.io/real-estate-pro/trail-graph.html) — интерактивный граф разработки репозитория: issues, PR, коммиты, сообщества.
- [Graphify-граф](https://ruv1c0n.github.io/real-estate-pro/graph.html) — граф зависимости страниц/сборок, пересобирается в CI.

## Лицензия

MIT, см. [LICENSE](LICENSE).
