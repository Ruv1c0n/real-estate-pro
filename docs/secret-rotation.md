# Ротация секретов

Регламент замены секретов учебного стенда без пересоздания данных
(карточка 05 prod-10of10). Все секреты живут в локальном `.env` (ТЗ 6.5):
в репозитории их быть не должно — случайные коммиты ловит gitleaks в CI.

## Где живут секреты — решение по проекту

Выбрано: **`.env` + резервная копия вне машины**. Обоснование: sops/git-crypt
усложняют воспроизводимый учебный стенд без выигрыша (секретов четыре), а
GitHub secrets недоступны локальному compose-стенду. Правила:

- `.env` не на синхронизируемых дисках (Dropbox/OneDrive/git) — аудит
  security 20.11, P3-13;
- резервная копия `.env` — на съёмном носителе или менеджере паролей, отдельно
  от рабочей машины;
- `.env.example` описывает все переменные без значений.

## TELEGRAM_BOT_TOKEN

1. @BotFather → `/mybots` → бот → API Token → **Revoke current token**.
2. Новый токен в `.env`: `TELEGRAM_BOT_TOKEN=...`.
3. Перезапуск: `docker compose up -d notifier` (старый токен недействителен
   сразу после revoke — аптайм-окно с 503 от Telegram-вызовов до рестарта).
4. Проверка: `/health/ready` notifier → 200; `/stop`+`/start` в боте
   подтверждают приём апдейтов.

Параллельная работа двух токенов невозможна: revoke мгновенный.

## POSTGRES_PASSWORD

Пароль роли `app` задан при создании тома (`PGDATA` инициализируется
`POSTGRES_PASSWORD` один раз). Два пути:

### Путь A — сменить без пересоздания данных (ALTER ROLE)

1. `docker compose exec postgres psql -U app -d realestate -c "ALTER ROLE app PASSWORD 'новый';"`
2. Обновить `POSTGRES_PASSWORD` в `.env`.
3. Если заданы сервисные роли (`CORE_API_DB_PASSWORD`, `NOTIFIER_DB_PASSWORD`
   из миграции 0002, PR #82) — повторить `ALTER ROLE` для них и обновить их
   переменные; иначе сервисные роли продолжают работать со старыми паролями,
   а `db-roles-setup` при следующем старте выдаст им пароль из `.env`.
4. `docker compose up -d` — контейнеры перечитают переменные.
5. Проверка: `/health/ready` core-api и notifier → 200.

### Путь B — полный пересоздание (гарантированно чисто)

1. `docker compose down -v` — **удаляет данные** (сначала бэкап:
   `docker compose exec postgres pg_dump -U app realestate > dump.sql`,
   регламент — [db-backup-restore.md](db-backup-restore.md)).
2. Новый `POSTGRES_PASSWORD` в `.env`.
3. `docker compose up -d` — том создаётся с новым паролем, миграции
   накатываются контейнерами автоматически.

## ADMIN_KEY (notifier /debug/event)

1. Сгенерировать новый: `openssl rand -hex 32`.
2. Обновить `ADMIN_KEY` в `.env`.
3. `docker compose up -d notifier`.
4. Проверка: `POST /debug/event` со старым ключом → 401, с новым → 202.
   Отказы авторизации логируются (P2-25, PR #162/#131).

## POSTGRES_SSLMODE

Меняется только вместе с инфраструктурой БД (вынос с локального стенда на
удалённый хост с TLS): `POSTGRES_SSLMODE=require|verify-full` в `.env` +
сертификаты по документации PostgreSQL. Для локального стенда дефолт
`disable` — трафик не покидает docker-сеть.

## После ротации

- `git status` — убедиться, что секреты не попали в рабочее дерево;
- обновить резервную копию `.env` вне машины;
- проверить `/health/ready` всех сервисов.
