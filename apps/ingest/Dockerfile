FROM python:3.12-slim
RUN pip install --no-cache-dir "pyarrow>=17,<19" "confluent-kafka>=2.5,<3"
WORKDIR /app
COPY seed_loader.py .
ENTRYPOINT ["python", "/app/seed_loader.py"]
