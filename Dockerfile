# ---------- stage 1: збірка wheel ----------
FROM python:3.12-slim AS builder

WORKDIR /build
RUN python -m pip install --no-cache-dir build
COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m build --wheel

# ---------- stage 2: runtime image (лише встановлений wheel, без build-інструментів) ----------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    LOG_LEVEL=INFO \
    DATABASE_URL=sqlite:////app/data/books.db \
    HOST=0.0.0.0 \
    PORT=8000

WORKDIR /app
COPY --from=builder /build/dist/*.whl /tmp/
RUN python -m pip install --no-cache-dir /tmp/*.whl \
    && rm /tmp/*.whl \
    && useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/data \
    && chown appuser:appuser /app/data

# контейнер працює не від root
USER appuser

# SQLite-база зберігається у volume і переживає перезапуск контейнера
VOLUME ["/app/data"]
EXPOSE 8000

CMD ["book-catalog"]
