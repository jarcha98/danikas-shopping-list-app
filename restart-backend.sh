#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

echo "🧹 Cleaning up port 8000..."

PID=$(lsof -ti:8000)

if [ -n "$PID" ]; then
  echo "⚠️  Killing process on port 8000 (PID: $PID)"
  kill -9 $PID
else
  echo "✅ Port 8000 is free"
fi

echo "🛑 Stopping compose-managed containers..."
docker compose down 2>/dev/null || true

echo "🚀 Starting database..."
if docker ps -a --format '{{.Names}}' | grep -qx 'app_builder_db'; then
  echo "📦 Reusing legacy Postgres container (app_builder_db)..."
  docker start app_builder_db >/dev/null 2>&1 || true
elif ! docker compose up -d; then
  echo "❌ Could not start database. Is Docker Desktop running?"
  exit 1
fi

echo "⏳ Waiting for DB to be ready..."
sleep 3

echo "📦 Running database migrations..."
source "$SCRIPT_DIR/venv/bin/activate"
alembic upgrade head || {
  echo "❌ Migrations failed. Is Postgres running?"
  exit 1
}

echo "👉 Don’t forget: ./restart-frontend.sh"
echo "🐍 Starting backend..."

HOST="127.0.0.1"
if [ "${1:-}" = "--host" ] && [ -n "${2:-}" ]; then
  HOST="$2"
fi

uvicorn main:app --reload --host "$HOST" --port 8000
