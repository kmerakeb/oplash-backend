# ============================================================
# .env.production - PRODUCTION ENVIRONMENT VARIABLES
# ============================================================
# SECURITY WARNING: Never commit this file to version control!
# Use .env.example as template
# ============================================================

# ==================== Django Settings ====================
DJANGO_SETTINGS_MODULE=quiz_app.settings
DJANGO_ENV=production
DEBUG=False
SECRET_KEY=your-super-secret-key-change-this-min-50-chars-long!!!
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com,your-ip-address

# ==================== Database ====================
POSTGRES_DB=quiz_app_prod
POSTGRES_USER=quiz_user_prod
POSTGRES_PASSWORD=super-secure-password-change-this
POSTGRES_HOST=db
POSTGRES_PORT=5432
DATABASE_URL=postgresql://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}:${POSTGRES_PORT}/${POSTGRES_DB}

# Database Connection Pool
DB_CONN_MAX_AGE=600
DB_CONN_POOL_SIZE=20

# ==================== Redis ====================
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=redis-secure-password-change-this
REDIS_DB=0
REDIS_URL=redis://:${REDIS_PASSWORD}@${REDIS_HOST}:${REDIS_PORT}/${REDIS_DB}

# ==================== Celery ====================
CELERY_BROKER_URL=redis://:${REDIS_PASSWORD}@redis:6379/0
CELERY_RESULT_BACKEND=redis://:${REDIS_PASSWORD}@redis:6379/1
CELERY_WORKERS=4
CELERY_BEAT_SCHEDULE=django_celery_beat.schedulers:DatabaseScheduler

# ==================== ChromaDB ====================
CHROMA_HOST=chroma
CHROMA_PORT=8000
CHROMA_AUTH_TOKEN=chroma-secure-token-change-this

# ==================== Ollama ====================
OLLAMA_HOST=http://ollama:11434
OLLAMA_MODEL=llama3

# ==================== Email Settings ====================
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-email-app-password
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
SERVER_EMAIL=admin@yourdomain.com

# ==================== Security ====================
CSRF_TRUSTED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_SSL_REDIRECT=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True

# ==================== AWS S3 (Optional) ====================
USE_S3=False
AWS_ACCESS_KEY_ID=your-aws-access-key
AWS_SECRET_ACCESS_KEY=your-aws-secret-key
AWS_STORAGE_BUCKET_NAME=your-bucket-name
AWS_S3_REGION_NAME=us-east-1
AWS_S3_CUSTOM_DOMAIN=${AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com
AWS_DEFAULT_ACL=public-read
AWS_S3_OBJECT_PARAMETERS={'CacheControl': 'max-age=86400'}

# ==================== Cloudflare (Optional) ====================
CLOUDFLARE_ZONE_ID=your-zone-id
CLOUDFLARE_API_TOKEN=your-api-token

# ==================== Monitoring ====================
SENTRY_DSN=https://your-sentry-dsn@sentry.io/project-id
SENTRY_ENVIRONMENT=production
SENTRY_TRACES_SAMPLE_RATE=0.1

# ==================== Grafana ====================
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=secure-grafana-password
GRAFANA_ROOT_URL=https://grafana.yourdomain.com

# ==================== Alertmanager ====================
ALERT_EMAIL_FROM=alerts@yourdomain.com
DEFAULT_ALERT_EMAIL=team@yourdomain.com
CRITICAL_ALERT_EMAIL=oncall@yourdomain.com
HIGH_PRIORITY_EMAIL=team@yourdomain.com
DBA_EMAIL=dba@yourdomain.com
BACKEND_TEAM_EMAIL=backend@yourdomain.com
DEVOPS_EMAIL=devops@yourdomain.com

# Slack
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL

# PagerDuty
PAGERDUTY_SERVICE_KEY=your-pagerduty-service-key

# SMTP for Alerts
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=alerts@yourdomain.com
SMTP_PASSWORD=your-smtp-password

# ==================== Gunicorn ====================
GUNICORN_WORKERS=4
GUNICORN_THREADS=2
LOG_LEVEL=info

# ==================== Backup ====================
BACKUP_ENABLED=True
BACKUP_RETENTION_DAYS=30
BACKUP_S3_BUCKET=your-backup-bucket

# ==================== Feature Flags ====================
ENABLE_REGISTRATION=True
ENABLE_API_DOCS=False
ENABLE_DEBUG_TOOLBAR=False
MAINTENANCE_MODE=False

# ==================== Rate Limiting ====================
RATELIMIT_ENABLE=True
RATELIMIT_USE_CACHE=redis

# ==================== Superuser Creation ====================
CREATE_SUPERUSER=false
DJANGO_SUPERUSER_USERNAME=admin
DJANGO_SUPERUSER_EMAIL=admin@yourdomain.com
DJANGO_SUPERUSER_PASSWORD=change-this-super-secure-password

# ==================== Application Settings ====================
SITE_NAME=Language Learning Platform
SITE_URL=https://yourdomain.com
CONTACT_EMAIL=contact@yourdomain.com
SUPPORT_EMAIL=support@yourdomain.com

# ==================== AI/ML Settings ====================
OPENAI_API_KEY=your-openai-api-key
HUGGINGFACE_TOKEN=your-huggingface-token

# TTS/ASR
TTS_MODEL_PATH=/app/learning/tts/models/coqui-vits
ASR_MODEL_PATH=/app/learning/asr/asr_kabyle_final

# ==================== Version ====================
VERSION=1.0.0
BUILD_DATE=2025-01-15
GIT_COMMIT=abc123

# ==================== Timeouts ====================
REQUEST_TIMEOUT=30
DATABASE_TIMEOUT=10
CACHE_TIMEOUT=300

# ==================== Localization ====================
LANGUAGE_CODE=en-us
TIME_ZONE=UTC
USE_I18N=True
USE_L10N=True
USE_TZ=True

# ==================== Media & Static ====================
MEDIA_ROOT=/app/media
STATIC_ROOT=/app/staticfiles
MEDIA_URL=/media/
STATIC_URL=/static/

# ==================== Logging ====================
LOG_FILE=/app/logs/django.log
LOG_MAX_BYTES=10485760
LOG_BACKUP_COUNT=5
