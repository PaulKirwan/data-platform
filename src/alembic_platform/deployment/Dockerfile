FROM python:3.12-slim

RUN pip install --no-cache-dir \
    "fastapi>=0.115,<1" "uvicorn>=0.30,<1" \
    "pyyaml>=6.0.1,<7" "requests>=2.31,<3" \
    "httpx>=0.27,<1" "psycopg[binary]>=3.2,<4" \
    "kafka-python>=3.0,<4" "jsonschema>=4.19,<5"

WORKDIR /app
COPY . /app/src
ENV PYTHONPATH=/app/src
