# Observability: профиль, алерты, дашборд SLO

Карточка 03 prod-10of10. Метрики notifier — карточка 01 (PR #164): `/metrics`
на том же порту, что и `/health` (8080). Метрики core-api и collector — их
части карточки 01: конфиг Prometheus готов, пока targets показываются `down`
(ожидаемо до их реализации).

## Подъём профиля

```bash
docker compose --profile observability up -d prometheus grafana
```

Дефолтный `docker compose up --build` без профиля стек не меняет (НФТ-13).
Наружу смотрит только Grafana: [http://127.0.0.1:3000](http://127.0.0.1:3000)
(анонимный Viewer, дашборд «Real Estate Pro — notifier SLO» автопровиженится
из `docs/dashboards/`). Prometheus снаружи не публикуется — скрейп по
compose-сети.

## Алерты

Правила: [../scripts/ops/observability/alerts.yml](../scripts/ops/observability/alerts.yml).
Пороги — из ТЗ: pending > 0 5 мин (ТЗ 4.3), стрим > 10000 (ТЗ 3.6),
dead-letter/quarantine, rate ошибок > 0.1/с, **SLO НФТ-11** (p95 доставки
> 5 с, critical), **SLO НФТ-10** (p95 GET > 300 мс с кэшем, critical;
метрика приедет с core-api).

**Куда шлются (зафиксировано)**: наружу — нигде; алерты видны в Prometheus
UI (`/alerts`) и на дашборде. Доставка (webhook в Telegram) — «when-needed»:
приёмник добавляется к этим же правилам без изменения выражений.

## Контрольный инцидент (приёмка карточки)

Остановить redis на 6 минут → `CoreApiOutboxBacklog` (метрика появится с
core-api-частью) и рост `notifier_stream_pending_events` → вернуть →
resolved. Живой p95 НФТ-11 при прогоне 100 событий через `/debug/event`
виден на панели «Доставка p95».

## Файлы

| Файл | Что это |
|---|---|
| `docker-compose.yml` — сервисы `prometheus`, `grafana` | Профиль `observability`, volumes `prometheusdata`/`grafanadata` |
| `scripts/ops/observability/prometheus.yml` | Scrape-конфиг (15s), retention 15d |
| `scripts/ops/observability/alerts.yml` | Правила алертов с порогами ТЗ |
| `scripts/ops/observability/grafana/provisioning/` | Источник данных + автопровижининг дашбордов |
| `docs/dashboards/notifier-slo.json` | Дашборд SLO (источник правды, read-only в UI) |
