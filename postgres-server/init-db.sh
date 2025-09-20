#!/bin/bash
set -e

echo "Creating custom database and user..."
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE USER myapp_user WITH PASSWORD 'mypassword';
    CREATE DATABASE myapp_db;
    GRANT ALL PRIVILEGES ON DATABASE myapp_db TO myapp_user;
EOSQL
echo "Database and user created successfully."
