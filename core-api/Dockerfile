FROM python:3.15-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Non-root (issue #116, trivy DS-0002): процесс работает от непривилегированного
# пользователя (паттерн collector/Dockerfile). Состояние — в Postgres/Redis,
# на ФС контейнер ничего не пишет.
RUN groupadd --system app && useradd --system --gid app app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY alembic.ini .
COPY alembic ./alembic

USER app

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
