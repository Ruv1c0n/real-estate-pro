# notifier

Go-сервис уведомлений: Telegram-бот, consumer Redis Streams `listings.new`, журнал отправок, лимит 30/час, отложенная очередь. Порт **8080**. Зона ответственности — Даниил.

Реализует ФТ-3.1–3.7 и ТЗ 4.2/4.3. Корневой [README](../README.md) описывает поток данных; контракты — [docs/contracts.md](../docs/contracts.md).

## Компоненты (`internal/`)

| Пакет | Назначение |
|---|---|
| `bot` | Inline-меню, пошаговое создание и удаление подписок в личном чате; команды `/start`, `/menu`, `/subscribe`, `/list`, `/unsubscribe <id>`, `/cancel`, `/stop`; валидация по справочникам |
| `store` | Пользователи и подписки: `Postgres` (схема `notifier`) или `Memory` (fallback без БД) |
| `db` | Пул pgx, DSN из `POSTGRES_*` частей (keyword-value, quote-безопасный) или legacy `DATABASE_URL` |
| `migrate` | Встроенный раннер: применяет `migrations/*.sql` лексикографически при старте |
| `notify` | Journal (журнал, UNIQUE user+listing), Limiter (окно 30/час), Queue (отложенные, backoff по `available_at`), Dispatcher |
| `stream` | Consumer group `notifier` с позиции 0, `XREADGROUP`, `XAUTOCLAIM` (pending > 30 с), 8 воркеров |
| `dicts` | Клиент справочников Core API + кэш |
| `telegram` | Bot API: сообщения, inline-клавиатуры, `callback_query`; без токена — режим `log` (stdout) |
| `model` | `RawListing`-событие (`ParseEvent`/`Validate`), подписки |

## Telegram-бот

`/start` открывает главное меню с кнопками «Новая подписка», «Мои подписки» и «Помощь». Создание подписки идёт в последовательности «тип сделки → город → комнаты → бюджет → подтверждение». На каждом шаге доступны «Назад» и «Отмена», необязательные фильтры можно пропустить.

Город вводится обычным сообщением. Бюджет выбирается кнопкой или вводится как `600` (максимум), `300-600`, `от 300`, `до 600`. Перед сохранением бот показывает весь фильтр и требует подтверждения. В `/list` каждая подписка имеет кнопку удаления с дополнительным подтверждением.

Формат `/subscribe city=Minsk rooms=1 max=400 deal=rent` сохранён для совместимости. `/menu` возвращает то же главное меню, но без повторной регистрации пользователя. Черновики незавершённых диалогов хранятся в памяти 30 минут и очищаются при `/stop`, `/cancel` или запуске другой команды. Кнопки мастера привязаны к черновику и шагу, для которых показаны: нажатие в старом сообщении ничего не меняет — бот показывает текущий шаг.

Бот персональный — только личные чаты. Подписки и черновик мастера привязаны к `chat_id`, поэтому команды и нажатия кнопок из групп и каналов состояние не меняют: на команду бота он отвечает подсказкой открыть личный чат, остальные сообщения и команды других ботов игнорирует.

## HTTP

| Метод и путь | Назначение |
|---|---|
| `GET /health` | Liveness: `db`, `redis`, `dicts`, режим доставки |
| `GET /health/ready` | Readiness: 200 только при доступных Redis, справочниках и (в db-режиме) PostgreSQL; иначе 503 |
| `POST /debug/event` | Демо-событие в `listings.new`; заголовок `X-Admin-Key` (без ключа — 404) |

## Переменные окружения

| Переменная | Назначение |
|---|---|
| `TELEGRAM_BOT_TOKEN` | Без токена — режим `log` (совпадения в stdout) |
| `REDIS_URL` | Адрес Redis (в Compose `redis://redis:6379/0`) |
| `POSTGRES_HOST/PORT/USER/PASSWORD/DB` | Адрес PostgreSQL по частям; не заданы всё — memory-режим (лог `DB disabled: running in memory mode`) |
| `POSTGRES_SSLMODE` | `sslmode` в собираемом DSN; пусто = `disable` |
| `DATABASE_URL` | Legacy-вариант целиком (проверяется первым; только форматы, парсируемые pgx) |
| `CORE_API_URL` | Адрес Core API для справочников (дефолт `http://localhost:8000`) |
| `NOTIFIER_NOTIFICATIONS_PER_HOUR` | Лимит уведомлений за скользящий час на пользователя (ТЗ 3.6; дефолт 30). Неположительное или мусорное значение — фатальная ошибка старта |
| `NOTIFIER_WORKERS` | Размер пула воркеров consumer'а `listings.new` (ТЗ 3.6; дефолт 8) |
| `NOTIFIER_STREAM_LEN_THRESHOLD` | Мягкий порог WARN длины стрима `listings.new` (дефолт 10000); WARN не влияет на доставку и не обрезает стрим |
| `NOTIFIER_STREAM_CLEANUP_INTERVAL` | Период безопасной очистки стрима — только подтверждённые записи за границей min-pending (ТЗ 4.3; дефолт 5m) |
| `ADMIN_KEY` | Ключ `/debug/event`; пусто — эндпоинт отвечает 404 |

## Запуск

```bash
# в составе стенда (из корня репо)
docker compose up --build

# локально
cd notifier && go run .
```

БД недоступна на старте при заданных `POSTGRES_*` — сервис завершается с ошибкой (fail-fast). Memory-режим: подписки живут до рестарта.

## Миграции

SQL-миграции схемы `notifier` — [migrations/](migrations/) (`0001_init.sql`, `0002_available_at.sql`, `0003_reason.sql`). Готовит Илья; применение при деплое — зона Даниила. `embed.go` вшивает каталог в бинарник.

## Тесты

```bash
cd notifier && go vet ./... && go test ./...
# с живыми Postgres/Redis (джоба notifier-pg-tests в CI делает то же):
docker compose up -d postgres redis
NOTIFIER_TEST_DSN='host=127.0.0.1 port=5432 user=app password=app dbname=realestate_test' \
NOTIFIER_TEST_REDIS_ADDR='127.0.0.1:6379' go test -race -count=1 -p 1 ./...
```

Подробности и создание тестовой БД — [CONTRIBUTING.md](../CONTRIBUTING.md#postgresqlredis-tests).

## Статус

По коду ТЗ — 100%. Этап 2 и надёжностная волна в main (условный XACK, Pg-тесты в CI, UserExists, available_at-синк, очистка stream и env-параметры — см. раздел «Target configuration» корневого README). Follow-up issues #109/#110/#136/#144 (TestMain Pg-тестов, город-омонимы справочников, reason в журнале, раннер схемы под per-service роли) закрыты — открытых хвостов нет.
