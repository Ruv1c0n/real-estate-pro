# scripts

Вспомогательные скрипты разработки и эксплуатации. Всё опционально: сервисы работают без них.

| Путь | Назначение |
|---|---|
| [bench/coreapi-p95.sh](bench/coreapi-p95.sh) | НФТ-10: p95 времени GET списка объявлений (100 запросов после прогрева); протокол и интерпретация — [bench/README.md](bench/README.md) |
| [bench/notifier-p95.sh](bench/notifier-p95.sh) | НФТ-11: p95 доставки уведомлений notifier (log-режим, ≤1 событие/5 с) |
| [bench/pgbench-run.sh](bench/pgbench-run.sh) | pgbench по таблице `listings` под типовые фильтры ФТ-2.2 (ТЗ 6.1, анализ запросов) |
| [db/backup.sh](db/backup.sh), [db/restore-verify.sh](db/restore-verify.sh) | Backup/restore-verify PostgreSQL (регламент «дамп без успешной restore-verify бэкапом не считается»; регламент — [docs/db-backup-restore.md](../docs/db-backup-restore.md)) |
| [db/gen-analysis-data.py](db/gen-analysis-data.py) | Генератор 500+ синтетических объявлений в `core.listings`/`listing_duplicates`/`outbox_events` напрямую в БД (НФТ-10/ТЗ 6.1) |
| [db/gen-notifier-data.py](db/gen-notifier-data.py) | Генератор синтетики для схемы `notifier`: users/subscriptions/журнал/deferred-очередь (ТЗ 6.1) |
| [e2e/smoke-flow.sh](e2e/smoke-flow.sh) | Автоматизированный дым сценария S2 протокола приёмки ([docs/qa/e2e-protocol.md](../docs/qa/e2e-protocol.md)): публикация через `/debug/event`, dead-letter, отказ без `X-Admin-Key` |
| [ops/db-roles-setup.sh](ops/db-roles-setup.sh) | Разовая выдача паролей сервисным ролям (`*_DB_USER`/`*_DB_PASSWORD`, миграция `0002` per-service) |
| [qa/openapi-check.py](qa/openapi-check.py) | OpenAPI-гейт: обязательные пути схемы core-api не исчезают (JSON схемы со stdin) |
| [qa/ui-headless.sh](qa/ui-headless.sh) | Каркас проверки НФТ-15: рендер страниц collector'а в headless Edge, поиск сырых трейсбеков |
| [tools/sql-to-er.py](tools/sql-to-er.py) | Mermaid erDiagram из SQL-миграций (в т.ч. составные FK); см. [tools/README.md](tools/README.md) |
| [trail-viz/gen.py](trail-viz/gen.py) | Детерминированная кластерная раскладка trail-графа (узлы/рёбра knowledge-graph) для GitHub Pages; рендер проверяется headless-браузером. |
