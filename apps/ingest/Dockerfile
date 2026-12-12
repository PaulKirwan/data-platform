FROM python:3.12-slim
RUN pip install --no-cache-dir "pyarrow>=17,<19" "confluent-kafka>=2.5,<3" "jsonschema>=4.21,<5"
WORKDIR /app
COPY seed_loader.py trip_event.schema.json ./
ENTRYPOINT ["python", "/app/seed_loader.py"]
