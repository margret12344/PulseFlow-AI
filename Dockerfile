# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app/src \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app


RUN pip install torch --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt ./
RUN pip install -r requirements.txt

RUN useradd --create-home --uid 10001 pulseflow


COPY alembic.ini ./
COPY migrations ./migrations
COPY configs ./configs
COPY data ./data
COPY src ./src


RUN mkdir -p /app/data/knowledge_base/processed /app/.cache/huggingface \
    && chown -R pulseflow:pulseflow /app/data/knowledge_base/processed /app/.cache

USER pulseflow

EXPOSE 8000


CMD ["uvicorn", "pulseflow.api.main:app", "--host", "0.0.0.0", "--port", "8000"]