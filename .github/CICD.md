# .github

CI/CD репозитория: GitHub Actions, гварды ссылок, шаблоны. Все workflow запускаются на PR в `main` и на push в `main`.

## Workflows ([workflows/](workflows/))

| Workflow | Что проверяет |
|---|---|
| [ci.yml](workflows/ci.yml) | notifier: `gofmt`, `go vet`, `go test` + джоба `notifier-pg-tests` (postgres/redis services, интеграционные Pg-тесты с `-race -p 1`); сборка docker-образов; gitleaks |
| [python-ci.yml](workflows/python-ci.yml) | `ruff` и `pytest` для core-api и collector (ruff гоняется из корня репо; фиксация конфига в `pyproject.toml` — issue #119) |
| [migrations.yml](workflows/migrations.yml) | Накат SQL-миграций notifier с нуля на чистой PostgreSQL; авто-job Alembic для схемы `core` активируется сама при появлении `alembic.ini` |
| [docs-links.yml](workflows/docs-links.yml) | Все относительные ссылки в markdown ведут на существующие файлы (якоря `#section` сознательно не проверяются) |
| [graphify-pages.yml](workflows/graphify-pages.yml) | Пересборка графа knowledge-graph и публикация GitHub Pages |
| [deploy.yml](workflows/deploy.yml) | Публикация образов core-api/collector/notifier в GHCR: тег `sha-<git>` + `latest` на push в main, тег версии `vX.Y.Z` на git-теге `v*`; SBOM (syft, SPDX) по каждому образу в артефактах прогона |

## Скрипты и конфиги

| Файл | Назначение |
|---|---|
| [scripts/check-md-links.sh](scripts/check-md-links.sh) | Локальный запуск той же проверки ссылок, что в docs-links: `bash .github/scripts/check-md-links.sh` |
| [CODEOWNERS](CODEOWNERS) | Блейк-правило: все PR назначаются на @Ruv1c0n и @Soulnier |
| [dependabot.yml](dependabot.yml) | Обновления: github-actions (одной группой), go-модули notifier, docker-образы notifier/core-api/collector |
| [PULL_REQUEST_TEMPLATE.md](PULL_REQUEST_TEMPLATE.md) | Чеклист PR: связка с ТЗ (ФТ/НФТ), контракты, миграции, секреты — повторяет правила раздела 6.5 |

## Заметки

- Правила веток/коммитов и процесс PR — [CONTRIBUTING.md](../CONTRIBUTING.md).
- Workflow-файлы: `ci.yml`, `python-ci.yml`, `migrations.yml`, `docs-links.yml`, `graphify-pages.yml`, `deploy.yml`; имена бейджей в корневом README (когда добавляются) должны соответствовать этим именам.

## Деплой из registry (deploy.yml + docker-compose.staging.yml)

Два пути поднятия стенда:

- **dev** — как раньше, сборка из исходников: `docker compose up --build`. Локальные образы тегируются `ghcr.io/ruv1c0n/real-estate-pro/<svc>:local` (переменная `IMAGE_TAG` в compose не задаётся).
- **staging** — образы из GHCR по тегу, без пересборки (переменная `STAGING_TAG`, дефолт `latest`; проект `real-estate-staging` — свои volumes `staging_*`, порты сдвинуты на 127.0.0.1:18000/18001/18080/15432/16379 и не конфликтуют с dev-стеком):

  ```bash
  STAGING_TAG=sha-abc1234 \
  docker compose -f docker-compose.yml -f docker-compose.staging.yml pull
  docker compose -f docker-compose.yml -f docker-compose.staging.yml up -d
  ```

  Миграции применяются теми же контейнерами: `core-migrations` (alembic схемы core) и встроенный раннер SQL-миграций notifier при старте — чистый staging-volume накатывается при первом `up` автоматически.

**Откат на предыдущий sha** — те же две команды с другим тегом (данные в volumes сохраняются; откат образа = откат кода):

```bash
STAGING_TAG=sha-<предыдущий> docker compose -f docker-compose.yml -f docker-compose.staging.yml pull
docker compose -f docker-compose.yml -f docker-compose.staging.yml up -d
docker image prune -f   # опционально: убрать старые образы
```

**Release-теги**: `git tag v1.2.3 && git push origin v1.2.3` → образы получают тег `v1.2.3` (плюс `latest` переезжает на них). Тегирование версий — по мере необходимости, semver.
