FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/storage/huggingface

WORKDIR /app

COPY requirements.txt ./

RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt

COPY . .

RUN python -m pip install --no-deps .

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "pulseflow.api.main:app", "--host", "0.0.0.0", "--port", "8000"]