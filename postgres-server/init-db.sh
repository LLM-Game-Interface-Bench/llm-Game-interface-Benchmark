#!/bin/bash
set -e

echo "Creating custom database and user..."
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE USER "$MYAPP_USER" WITH PASSWORD '$MYAPP_PASSWORD';
    CREATE DATABASE "$MYAPP_DB";
    GRANT ALL PRIVILEGES ON DATABASE "$MYAPP_DB" TO "$MYAPP_USER";
EOSQL
EOSQL
echo "Database and user created successfully."
