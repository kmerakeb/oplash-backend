#!/bin/bash
set -e

# ────────── CONFIG ──────────
DB_HOST="${POSTGRES_HOST:-db}"
CREATE_SUPERUSER="${CREATE_SUPERUSER:-false}"
LOG_DIR="/app/logs"
mkdir -p "$LOG_DIR"

echo "🟢 Starting entrypoint script..."

# ────────── FUNCTIONS ──────────

# Wait for PostgreSQL to be ready
wait_for_db() {
    echo "⏳ Waiting for PostgreSQL at $DB_HOST..."
    until python manage.py wait_for_db --timeout=60; do
        echo "❌ Database not ready yet, retrying..."
        sleep 3
    done
    echo "✅ PostgreSQL is ready!"
}

# Run Django migrations
run_migrations() {
    echo "🛠 Running migrations..."
    if ! python manage.py migrate --noinput; then
        echo "❌ Migration failed"
        exit 1
    fi
    echo "✅ Migrations completed."
}

# Collect static files
collect_static() {
    echo "📂 Collecting static files..."
    python manage.py collectstatic --noinput --clear || echo "⚠️ Static collection failed but continuing..."
}

# Create Django superuser if required
create_superuser() {
    if [ "$CREATE_SUPERUSER" = "true" ]; then
        echo "👤 Creating superuser..."
        python manage.py shell <<'EOF'
from django.contrib.auth import get_user_model
import os

User = get_user_model()
username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
email = os.environ.get("DJANGO_SUPERUSER_EMAIL")
password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

if username and email and password:
    if not User.objects.filter(username=username).exists():
        User.objects.create_superuser(username, email, password)
        print(f"✅ Superuser '{username}' created.")
    else:
        print(f"ℹ️ Superuser '{username}' already exists.")
else:
    print("⚠️ Missing superuser environment variables.")
EOF
    fi
}

# Seed database (for development)
seed_database() {
    if [ "$DJANGO_ENV" = "development" ]; then
        echo "📦 Checking database seeding..."
        python manage.py shell <<'EOF'
from learning.models import Category
import subprocess
if not Category.objects.exists():
    print("🔹 Seeding database...")
    subprocess.run(["python", "manage.py", "seed_cat_sub_topic", "--file=learning/fixtures/initial_seed_cat_sub_topics.json"], check=False)
    subprocess.run(["python", "manage.py", "seed_items", "--file=learning/fixtures/seeding_items.json"], check=False)
    print("✅ Seeding completed.")
else:
    print("ℹ️ Database already seeded.")
EOF
    fi
}

# ────────── EXECUTION ──────────

wait_for_db
run_migrations
collect_static
create_superuser
seed_database

# Start Gunicorn
echo "🚀 Starting Gunicorn..."
exec gunicorn quiz_app.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers ${GUNICORN_WORKERS:-4} \
    --threads ${GUNICORN_THREADS:-2} \
    --timeout 60 \
    --max-requests 1000 \
    --max-requests-jitter 100 \
    --access-logfile - \
    --error-logfile - \
    --log-level info
