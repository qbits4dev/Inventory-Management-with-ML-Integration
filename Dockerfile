# syntax=docker/dockerfile:1

FROM node:alpine AS frontend-builder

WORKDIR /app/frontend
COPY velur_spun_pipes-main/frontend/package*.json ./
RUN npm ci
COPY velur_spun_pipes-main/frontend/ ./
RUN npm run build

FROM python:slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=5000 \
    ADMIN_EMAIL=admin@example.com \
    ADMIN_PASSWORD=AdminPass123! \
    DATABASE_PATH=/app/data/inventory.db

WORKDIR /app
RUN mkdir -p /app/data

COPY velur_spun_pipes-main/backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY velur_spun_pipes-main/backend/ /app/backend/
COPY --from=frontend-builder /app/frontend/dist/ /app/frontend/dist/

EXPOSE 5000
VOLUME ["/app/data"]

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.getenv('PORT', '5000') + '/healthz', timeout=3).read()"

CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-5000} --chdir /app/backend --workers 2 --threads 4 --timeout 120 app:app"]
