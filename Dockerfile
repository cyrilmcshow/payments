FROM python:3.13-slim

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./

RUN pip install --no-cache-dir uv && uv sync --frozen --no-dev

COPY app ./app
COPY alembic.ini ./
COPY app/migrations/alembic ./app/migrations/alembic

ENV PYTHONUNBUFFERED=1

EXPOSE 8000

