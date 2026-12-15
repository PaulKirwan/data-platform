FROM python:3.12-slim
RUN pip install --no-cache-dir "pyarrow>=17,<19" "confluent-kafka>=2.5,<3" "jsonschema>=4.21,<5"
WORKDIR /app
COPY pipelines/telemetry.py /app/telemetry.py
COPY ingest/seed_loader.py ingest/trip_event.schema.json /app/
ENTRYPOINT ["python", "/app/seed_loader.py"]
