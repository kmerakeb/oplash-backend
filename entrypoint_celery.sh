#!/bin/bash
set -e

# ────────── CONFIG ──────────
DB_HOST="${POSTGRES_HOST:-db}"
LOG_DIR="/app/logs"
mkdir -p "$LOG_DIR"

echo "🟢 Starting Celery entrypoint..."

# Wait for database
wait_for_db() {
    echo "⏳ Waiting for PostgreSQL at $DB_HOST..."
    until python manage.py wait_for_db --timeout=60; do
        echo "❌ Database not ready yet, retrying..."
        sleep 3
    done
    echo "✅ PostgreSQL is ready!"
}

# Run migrations (if needed)
run_migrations() {
    echo "🛠 Running migrations..."
    python manage.py migrate --noinput || echo "⚠️ Migrations failed but continuing..."
}

# ────────── EXECUTION ──────────
wait_for_db
run_migrations

# Start Celery Worker or Beat based on $CELERY_MODE
if [ "$CELERY_MODE" = "worker" ]; then
    echo "🚀 Starting Celery Worker..."
    exec celery -A quiz_app worker -l info -c ${CELERY_WORKERS:-4} --max-tasks-per-child=100
elif [ "$CELERY_MODE" = "beat" ]; then
    echo "🚀 Starting Celery Beat..."
    exec celery -A quiz_app beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
else
    echo "❌ CELERY_MODE not set or invalid. Use 'worker' or 'beat'."
    exit 1
fi
