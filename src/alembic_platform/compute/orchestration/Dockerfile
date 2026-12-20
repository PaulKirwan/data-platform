FROM python:3.12-slim

RUN pip install --no-cache-dir \
    "dagster==1.13.33" "dagster-webserver==1.13.33" "docker>=7,<8"

WORKDIR /opt/dagster/app
COPY definitions.py workspace.yaml ./
