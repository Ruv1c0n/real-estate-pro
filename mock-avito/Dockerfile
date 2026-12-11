FROM python:3.12-alpine
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && addgroup -S mock && adduser -S mock -G mock \
    && mkdir -p /data && chown mock:mock /data
COPY app/ ./app/
USER mock
EXPOSE 8002
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8002"]
