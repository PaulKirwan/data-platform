FROM python:3.12-slim
RUN pip install --no-cache-dir \
    "pyarrow>=17,<19" "confluent-kafka>=2.5,<3" "jsonschema>=4.21,<5" \
    "pyiceberg[s3fs,pyarrow]>=0.9,<0.11" "psycopg[binary]>=3.2,<4"
WORKDIR /app
COPY alembic_platform/compute/pipelines/telemetry.py /app/telemetry.py
COPY alembic_platform/streaming/ingest/seed_loader.py alembic_platform/streaming/ingest/zava_bronze.py alembic_platform/streaming/ingest/zava_transformations.py alembic_platform/streaming/ingest/trip_event.schema.json alembic_platform/streaming/ingest/tlc_datasets.json /app/
ENTRYPOINT ["python", "/app/seed_loader.py"]
