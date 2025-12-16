# user_profiles/celery_config.py
"""
Celery Beat Schedule Configuration
===================================
Define periodic tasks for user profile management
"""

from celery.schedules import crontab

# Celery Beat Schedule
CELERYBEAT_SCHEDULE = {
    # ==================== CLEANUP TASKS ====================
    
    'cleanup-expired-sessions': {
        'task': 'user_profiles.tasks.cleanup_expired_sessions',
        'schedule': crontab(hour=0, minute=0),  # Daily at midnight
        'options': {
            'expires': 3600,  # Task expires after 1 hour
        }
    },
    
    'cleanup-old-login-attempts': {
        'task': 'user_profiles.tasks.cleanup_old_login_attempts',
        'schedule': crontab(hour=1, minute=0),  # Daily at 1 AM
        'options': {
            'expires': 3600,
        }
    },
    
    'cleanup-old-activities': {
        'task': 'user_profiles.tasks.cleanup_old_activities',
        'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
        'options': {
            'expires': 7200,  # 2 hours
        }
    },
    
    'cleanup-expired-verification-tokens': {
        'task': 'user_profiles.tasks.cleanup_expired_verification_tokens',
        'schedule': crontab(hour=3, minute=0),  # Daily at 3 AM
        'options': {
            'expires': 3600,
        }
    },
    
    'cleanup-expired-data-exports': {
        'task': 'user_profiles.tasks.cleanup_expired_data_exports',
        'schedule': crontab(hour=4, minute=0),  # Daily at 4 AM
        'options': {
            'expires': 3600,
        }
    },
    
    # ==================== GAMIFICATION TASKS ====================
    
    'calculate-user-streaks': {
        'task': 'user_profiles.tasks.calculate_user_streaks',
        'schedule': crontab(hour=0, minute=5),  # Daily at 00:05
        'options': {
            'expires': 3600,
        }
    },
    
    'award-automatic-badges': {
        'task': 'user_profiles.tasks.award_automatic_badges',
        'schedule': crontab(minute='0', hour='*/2'),  # Every 2 hours
        'options': {
            'expires': 7200,
        }
    },
    
    # ==================== ANALYTICS TASKS ====================
    
    'generate-daily-user-stats': {
        'task': 'user_profiles.tasks.generate_daily_user_stats',
        'schedule': crontab(hour=23, minute=30),  # Daily at 11:30 PM
        'options': {
            'expires': 1800,
        }
    },
    
    'send-admin-digest': {
        'task': 'user_profiles.tasks.send_admin_digest',
        'schedule': crontab(hour=8, minute=0),  # Daily at 8 AM
        'options': {
            'expires': 3600,
        }
    },
    
    # ==================== MONITORING TASKS ====================
    
    'check-system-health': {
        'task': 'user_profiles.tasks.check_system_health',
        'schedule': crontab(minute='*/5'),  # Every 5 minutes
        'options': {
            'expires': 300,  # 5 minutes
        }
    },
}


# ==================== CELERY CONFIGURATION ====================
# Add this to your main settings.py or quiz_app/celery.py

CELERY_CONFIG = {
    # Broker settings
    'broker_url': 'redis://localhost:6379/0',
    'result_backend': 'redis://localhost:6379/0',
    
    # Task settings
    'task_serializer': 'json',
    'result_serializer': 'json',
    'accept_content': ['json'],
    'timezone': 'UTC',
    'enable_utc': True,
    
    # Task execution settings
    'task_track_started': True,
    'task_time_limit': 300,  # 5 minutes hard limit
    'task_soft_time_limit': 240,  # 4 minutes soft limit
    'task_acks_late': True,  # Acknowledge after task completion
    'task_reject_on_worker_lost': True,
    
    # Worker settings
    'worker_prefetch_multiplier': 4,
    'worker_max_tasks_per_child': 1000,
    'worker_disable_rate_limits': False,
    
    # Result backend settings
    'result_expires': 3600,  # Results expire after 1 hour
    'result_persistent': True,
    
    # Beat schedule
    'beat_schedule': CELERYBEAT_SCHEDULE,
    
    # Task routes
    'task_routes': {
        'user_profiles.tasks.send_*': {'queue': 'emails'},
        'user_profiles.tasks.cleanup_*': {'queue': 'maintenance'},
        'user_profiles.tasks.process_data_export': {'queue': 'heavy'},
        'user_profiles.tasks.calculate_*': {'queue': 'analytics'},
    },
    
    # Task priorities
    'task_default_priority': 5,
    'task_inherit_parent_priority': True,
}


# ==================== EXAMPLE USAGE IN VIEWS ====================
"""
# In your api_views.py

from .tasks import send_verification_email, process_data_export

class RegisterAPIView(views.APIView):
    def post(self, request):
        # ... create user ...
        
        # Send email asynchronously
        send_verification_email.delay(user.id, verification.token)
        
        return success_response(...)


class RequestDataExportAPIView(views.APIView):
    def post(self, request):
        # Create export request
        export_request = DataExportRequest.objects.create(
            user=request.user,
            status='pending'
        )
        
        # Process asynchronously
        process_data_export.delay(export_request.id)
        
        return success_response(
            {'request_id': export_request.id},
            "Data export requested. You'll be notified when ready."
        )
"""


# ==================== MONITORING ====================
# You can monitor Celery tasks with Flower

"""
# Install Flower
pip install flower

# Run Flower
celery -A quiz_app flower --port=5555

# Access at http://localhost:5555
"""


# ==================== SYSTEMD SERVICE EXAMPLE ====================
"""
# /etc/systemd/system/celery-worker.service

[Unit]
Description=Celery Worker
After=network.target redis.target postgresql.target

[Service]
Type=forking
User=www-data
Group=www-data
WorkingDirectory=/path/to/quiz_app
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/celery -A quiz_app worker \
    --loglevel=info \
    --concurrency=4 \
    --max-tasks-per-child=1000 \
    --pidfile=/var/run/celery/worker.pid \
    --logfile=/var/log/celery/worker.log

ExecStop=/bin/kill -s TERM $MAINPID
Restart=always

[Install]
WantedBy=multi-user.target


# /etc/systemd/system/celery-beat.service

[Unit]
Description=Celery Beat Scheduler
After=network.target redis.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/path/to/quiz_app
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/celery -A quiz_app beat \
    --loglevel=info \
    --pidfile=/var/run/celery/beat.pid \
    --schedule=/var/run/celery/celerybeat-schedule \
    --logfile=/var/log/celery/beat.log

Restart=always

[Install]
WantedBy=multi-user.target


# Enable and start services
sudo systemctl enable celery-worker celery-beat
sudo systemctl start celery-worker celery-beat

# Check status
sudo systemctl status celery-worker
sudo systemctl status celery-beat
"""


# ==================== DOCKER-COMPOSE EXAMPLE ====================
"""
# Add to your docker-compose.yml

services:
  celery-worker:
    build: .
    command: celery -A quiz_app worker --loglevel=info --concurrency=4
    volumes:
      - .:/app
    depends_on:
      - redis
      - db
    environment:
      - DJANGO_SETTINGS_MODULE=quiz_app.settings
      - CELERY_BROKER_URL=redis://redis:6379/0
    restart: unless-stopped

  celery-beat:
    build: .
    command: celery -A quiz_app beat --loglevel=info
    volumes:
      - .:/app
    depends_on:
      - redis
      - db
    environment:
      - DJANGO_SETTINGS_MODULE=quiz_app.settings
      - CELERY_BROKER_URL=redis://redis:6379/0
    restart: unless-stopped

  celery-flower:
    build: .
    command: celery -A quiz_app flower --port=5555
    ports:
      - "5555:5555"
    depends_on:
      - redis
      - celery-worker
    environment:
      - CELERY_BROKER_URL=redis://redis:6379/0
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    restart: unless-stopped

volumes:
  redis_data:
"""
