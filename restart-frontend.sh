#!/bin/bash

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

echo "🧹 Cleaning up port 3000..."

PID=$(lsof -ti:3000)

if [ -n "$PID" ]; then
  echo "⚠️  Killing process on port 3000 (PID: $PID)"
  kill -9 $PID
else
  echo "✅ Port 3000 is free"
fi

echo "🚀 Starting frontend..."
cd "$FRONTEND_DIR" || exit 1
npm start
