# Политика безопасности

[English](SECURITY.md) | [Русский](SECURITY.ru.md)

## Сообщение об уязвимости

**Не заводите публичный issue для сообщений о безопасности.**

Используйте приватное сообщение об уязвимости GitHub:
[Report a vulnerability](https://github.com/Ruv1c0n/real-estate-pro/security/advisories/new)

Мы подтверждаем получение отчёта в течение 7 дней.

## Управление секретами

Все секреты живут только в локальном `.env` (ТЗ 6.5); в репозитории их быть
не должно — случайные коммиты ловит gitleaks в CI. Выбранное решение для
учебного стенда: `.env` + резервная копия вне машины (не на синхронизируемых
дисках). Процедуры ротации `TELEGRAM_BOT_TOKEN`, `POSTGRES_PASSWORD`,
`ADMIN_KEY` и `POSTGRES_SSLMODE` — [docs/secret-rotation.md](docs/secret-rotation.md).

Персональные данные в логах: notifier маскирует `chat_id` на INFO и выше
(полный вид — только на DEBUG), см. `notifier/internal/logmask`.
