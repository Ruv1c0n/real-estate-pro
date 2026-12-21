# Запуск и демонстрация Real Estate Pro на Windows

## 0. Что нужно один раз

- **Docker Desktop** с WSL2 (проверка: `docker compose version`).
- **Git**.
- **Telegram-бот** (по желанию, для эффектной демонстрации): в @BotFather выполните `/newbot` и сохраните токен.
- Свободные порты: `5432`, `6379`, `8000`, `8001`, `8080`. Если `5432` занят локальным Postgres, поставьте `POSTGRES_PORT=5433` в `.env`.

Команды ниже даны для **PowerShell**.

---

## 1. Запуск с нуля

```powershell
git clone https://github.com/Ruv1c0n/real-estate-pro.git
cd real-estate-pro
Copy-Item .env.example .env
notepad .env
```

В `.env` заполните:

```dotenv
TELEGRAM_BOT_TOKEN=123456:ABC...   # пусто = log-режим без Telegram
ADMIN_KEY=demo-key                  # нужен для POST /debug/event
```

`.env` должен лежать рядом с `docker-compose.yml`. Запуск:

```powershell
docker compose down -v          # чистый старт (удаляет тома!)
docker compose up --build -d
docker compose ps -a
```

**Ожидаемый результат:**
- `postgres`, `redis`, `core-api`, `notifier` в состоянии `healthy` (core-api поднимается около 15–30 с).
- `core-migrations` и `db-roles-setup` в состоянии `Exited (0)`. Это нормально, это одноразовые задачи.
- `collector` в состоянии `Up`. Healthcheck у него пока нет.

Быстрая проверка:

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8080/health/ready
Invoke-RestMethod http://localhost:8001/health/ready
```

---

## 2. Загрузка тестовых данных (500+ объявлений)

В репозитории есть генератор `collector/app/mock_data.py` на 550 объявлений, 5 стран и 10 городов. Но код, который отправляет их в Core API (`POST /collect/run`), пока не реализован. Поэтому используйте готовый загрузчик `scripts\demo\load_mock.py` — он выполняется внутри контейнера collector:

```python
import httpx
from app.mock_data import generate_mock_listings

items = generate_mock_listings(550, 42)
created = dup = failed = 0
with httpx.Client(base_url="http://core-api:8000", timeout=15) as c:
    for it in items:
        body = {k: (str(v) if k in ("price", "area_m2") else v)
                for k, v in it.items()}
        r = c.post("/api/v1/listings", json=body)
        if r.status_code == 201:
            created += 1
        elif r.status_code == 200:
            dup += 1
        else:
            failed += 1
            if failed <= 3:
                print(r.status_code, r.text)
print(f"created={created} duplicates={dup} failed={failed}")
```

Запуск (в PowerShell нет оператора `<`, поэтому используем pipe):

```powershell
Get-Content scripts\demo\load_mock.py | docker compose exec -T collector python -
```

**Ожидаемый результат:** `created=550 duplicates=0 failed=0`. Повторный запуск даст `duplicates=550`, это и есть демонстрация дедупликации.

```powershell
(Invoke-RestMethod "http://localhost:8000/api/v1/listings?size=1").total   # 550
```

Загружайте данные до создания подписок. Тогда 550 событий уйдут в стрим, а пользователям ничего не придёт.

---

## 3. Сценарий демонстрации (10–15 минут)

### Шаг 1. Стенд и контракты
- `docker compose ps`: всё healthy.
- Откройте `http://localhost:8000/docs`, это OpenAPI Core API.
- Справочники:

```powershell
Invoke-RestMethod http://localhost:8000/api/v1/countries
Invoke-RestMethod "http://localhost:8000/api/v1/cities?country=BY"   # видны алиасы «минск», «мінск»
```

### Шаг 2. Поиск, фильтры, кэш (Core API + Redis)

```powershell
Invoke-RestMethod "http://localhost:8000/api/v1/listings?deal_type=rent&country=BY&city=Minsk&price_max=500&sort=price_asc&size=5"
docker compose exec redis redis-cli --scan --pattern "cache:*"
```

Повторите запрос и покажите ключи `cache:listings:v…` (TTL 600 с). Затем покажите валидацию: `?city=Minsk` без страны даёт `422 {error, message}`.

### Шаг 3. Веб-интерфейс collector (HTMX)
Откройте `http://localhost:8001`. Покажите:
- Фильтры. При выборе страны список городов подгружается через HTMX.
- Пагинацию и карточку объявления.
- Пометку «Синтетика · mock».

Если остановить core-api (`docker compose stop core-api`), UI покажет баннер недоступности вместо traceback. Потом запустите обратно: `docker compose start core-api`.

### Шаг 4. Подписка и мгновенное уведомление

**Вариант A: Telegram** (если задан токен). После `docker compose up -d` бот поднимется. Напишите ему:

```
/start
/subscribe city=Minsk rooms=1 max=400 deal=rent country=BY
/list
```

**Вариант B: log-режим** (токена нет). Создайте подписку напрямую в БД:

```powershell
docker compose exec postgres psql -U app -d realestate -c "INSERT INTO notifier.users(chat_id) VALUES (1) ON CONFLICT DO NOTHING; INSERT INTO notifier.subscriptions(chat_id,deal_type,country,city,rooms,max_price_usd) VALUES (1,'rent','BY','Minsk',1,400);"
```

Теперь отправьте новое объявление в Core API:

```powershell
$id = "demo-" + (Get-Date -Format "HHmmss")
$body = @{ source="mock"; external_id=$id; url="https://example.com/demo/$id"
  deal_type="rent"; country="BY"; city="Minsk"; rooms=1; price=380; currency="USD"
  price_usd=380; area_m2=38.5; title="1-к квартира"; address="ул. Примерная, 1" } | ConvertTo-Json
$bytes = [Text.Encoding]::UTF8.GetBytes($body)
Invoke-RestMethod -Method Post http://localhost:8000/api/v1/listings -ContentType "application/json" -Body $bytes
```

Ответ: `created = True`. Через 1–2 секунды придёт сообщение в Telegram. В log-режиме смотрите:

```powershell
docker compose logs -f notifier      # строка "MATCH: chat 1 <- listing ..."
```

Путь данных: `POST → Core API → transactional outbox в Postgres → XADD listings.new (Redis Streams) → notifier (consumer group) → Telegram`.

Для защиты: в реализации используются **Redis Streams** с consumer group, а не Pub/Sub. Они дают подтверждение (`XACK`), повторную доставку (`XAUTOCLAIM`) и dead-letter (`listings.dead`). Это надёжнее Pub/Sub.

### Шаг 5. Дедупликация
Выполните тот же `Invoke-RestMethod` ещё раз с тем же `$bytes`. Ответ: `created = False`, нового события и нового уведомления нет.

### Шаг 6. Отказоустойчивость (самый сильный момент)

**Outbox при падении Redis:**
```powershell
docker compose stop redis
Invoke-RestMethod -Method Post http://localhost:8000/api/v1/listings -ContentType "application/json" -Body $bytes2   # новый external_id → 201 даже без Redis
docker compose start redis
```
Объявление уже сохранено, событие ушло из outbox после восстановления Redis, уведомление придёт.

**Рестарт notifier:**
```powershell
docker compose restart notifier
```
Недоставленное досылается, дублей нет (журнал `UNIQUE(chat_id, listing_id)`).

### Шаг 7. Лимит 30 уведомлений в час (по желанию)
В `docker-compose.yml` переменные `NOTIFIER_*` не пробрасываются, поэтому создайте `docker-compose.override.yml`:

```yaml
services:
  notifier:
    environment:
      NOTIFIER_NOTIFICATIONS_PER_HOUR: "2"
```

```powershell
docker compose up -d notifier
```

Отправьте через `/debug/event` три события с разными `id` и `event_id`:

```powershell
$ev = @{ event_id=[guid]::NewGuid().ToString(); id=(Get-Random -Minimum 100000 -Maximum 900000000)
  source="demo"; deal_type="rent"; country="BY"; city="Minsk"; rooms=1; price=380
  currency="USD"; price_usd=380; address=$null; url="https://example.com/x"
  created_at=(Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ") } | ConvertTo-Json
Invoke-RestMethod -Method Post http://localhost:8080/debug/event -Headers @{"X-Admin-Key"="demo-key"} -ContentType "application/json" -Body $ev
```

Третье событие получит статус `deferred`:

```powershell
docker compose exec postgres psql -U app -d realestate -c "SELECT listing_id,status FROM notifier.notifications_log ORDER BY id;"
```

Чтобы показать досылку, сдвиньте окно и подождите около 30 секунд:

```powershell
docker compose exec postgres psql -U app -d realestate -c "UPDATE notifier.notifications_log SET sent_at = now() - interval '2 hours' WHERE status='sent';"
```

Потом удалите override-файл и выполните `docker compose up -d notifier`.

### Шаг 8. Завершение
В Telegram: `/stop`. Подписки, журнал и отложенные задания удаляются каскадом.

---

## 4. Дополнительно (если спросят про качество)

```powershell
# Тесты Go
cd notifier; go vet ./...; go test ./... ; cd ..

# Тесты Python
cd core-api; pip install -r requirements-dev.txt; python -m pytest; cd ..
cd collector; pip install -r requirements-dev.txt; python -m pytest; cd ..
```

Тесты с Postgres и Redis идут в CI (джоба `notifier-pg-tests`). Скрипты `scripts\bench\*.sh` и `scripts\db\backup.sh` запускайте из **Git Bash**. Бенчмарк `coreapi-p95.sh` проверяет НФТ-10 (p95 меньше 300 мс). Бэкап проверяется командой `restore-verify.sh`.

---

## 5. Подготовка перед защитой (чек-лист)

1. За день до защиты выполните полный прогон: `down -v` → `up --build -d` → загрузчик → шаги 4–6.
2. Заранее создайте подписку в Telegram и проверьте, что бот отвечает.
3. На стенде должен быть Docker Desktop с уже скачанными образами (без интернета `up --build` может упасть).
4. Держите открытыми: `/docs`, `localhost:8001` и два терминала (`docker compose logs -f notifier` и для команд).
5. Если что-то сломалось: `docker compose logs core-api --tail 50`, затем `docker compose down -v` и повтор.

## 6. Честные оговорки для комиссии

- Реальные парсеры (Авито и другие) в коде не реализованы. По ТЗ данные идут через `MockAdapter` и локальный дамп, а mock-данные явно помечены `source=mock`.
- Загрузчик выше временно заменяет `POST /collect/run`. Если Дима успеет его реализовать, замените шаг 2 на вызов этого эндпоинта.
