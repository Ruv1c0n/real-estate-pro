# Security Policy

[English](SECURITY.md) | [Русский](SECURITY.ru.md)

## Reporting a vulnerability

**Do not open a public issue for security reports.**

Use GitHub's private vulnerability reporting:
[Report a vulnerability](https://github.com/Ruv1c0n/real-estate-pro/security/advisories/new)

We will acknowledge reports within 7 days.

## Secrets management

All secrets live in the local `.env` only (spec §6.5); nothing is committed —
gitleaks in CI catches accidental commits. Chosen approach for the study
stack: `.env` + backup outside the machine (not on sync drives). Rotation
procedures for `TELEGRAM_BOT_TOKEN`, `POSTGRES_PASSWORD`, `ADMIN_KEY` and
`POSTGRES_SSLMODE` — [docs/secret-rotation.md](docs/secret-rotation.md).

Personal data in logs: notifier masks `chat_id` at INFO and above (full value
only at DEBUG), see `notifier/internal/logmask`.
