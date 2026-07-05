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

echo "🛑 Stopping containers..."
docker compose down

echo "🚀 Starting database..."
docker compose up -d

echo "⏳ Waiting for DB to be ready..."
sleep 3

echo "👉 Don’t forget: ./restart-frontend.sh"
echo "🐍 Starting backend..."
source "$SCRIPT_DIR/venv/bin/activate"
uvicorn main:app --reload --host 127.0.0.1 --port 8000
