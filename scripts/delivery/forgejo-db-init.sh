#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
  -v wp_user="$WOODPECKER_DB_USER" -v wp_password="$WOODPECKER_DB_PASSWORD" -v wp_db="$WOODPECKER_DB_NAME" <<'SQL'
SELECT format('CREATE USER %I WITH PASSWORD %L', :'wp_user', :'wp_password')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'wp_user') \gexec
SELECT format('CREATE DATABASE %I OWNER %I', :'wp_db', :'wp_user')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'wp_db') \gexec
SQL
