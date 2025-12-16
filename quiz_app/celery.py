# quiz_app/celery.py - FIXED VERSION
"""
Celery Configuration - Enterprise Edition
==========================================
CRITICAL FIX: Remove all direct task imports to prevent circular dependencies
"""

from __future__ import absolute_import, unicode_literals
import os
from celery import Celery
from celery.schedules import crontab
from celery.signals import task_prerun, task_postrun, task_failure, worker_ready
import logging

logger = logging.getLogger(__name__)

# Set default Django settings module FIRST
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'quiz_app.settings')

# Create Celery app
app = Celery('quiz_app')

# Load configuration from Django settings with CELERY namespace
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks from all installed apps
app.autodiscover_tasks()

# ==================== CELERY CONFIGURATION ====================

@app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """
    Setup periodic tasks using beat schedule.
    This runs after Celery is fully configured.
    """
    
    # ==================== Daily Tasks ====================
    
    sender.add_periodic_task(
        crontab(hour=2, minute=0),
        cleanup_old_temp_files.s(),
        name='cleanup-temp-files-daily'
    )
    
    sender.add_periodic_task(
        crontab(hour=3, minute=0),
        generate_daily_analytics_report.s(),
        name='generate-daily-analytics'
    )
    
    sender.add_periodic_task(
        crontab(hour=4, minute=0),
        calculate_all_analytics.s(),
        name='calculate-quiz-analytics-daily'
    )
    
    sender.add_periodic_task(
        crontab(hour=1, minute=0),
        cleanup_expired_sessions.s(),
        name='cleanup-expired-sessions'
    )
    
    sender.add_periodic_task(
        crontab(hour=5, minute=0),
        generate_pending_certificates.s(),
        name='generate-certificates-batch'
    )
    
    # ==================== Hourly Tasks ====================
    
    sender.add_periodic_task(
        crontab(minute=0),
        update_user_statistics.s(),
        name='update-user-statistics-hourly'
    )
    
    sender.add_periodic_task(
        crontab(hour='*/6', minute=0),
        cleanup_old_results.s(),
        name='cleanup-old-celery-results'
    )
    
    # ==================== Frequent Tasks ====================
    
    sender.add_periodic_task(
        crontab(minute='*/30'),
        check_ml_models_health.s(),
        name='check-model-health'
    )
    
    sender.add_periodic_task(
        crontab(hour='*/4', minute=0),
        sync_embeddings.s(),
        name='sync-chroma-embeddings'
    )
    
    sender.add_periodic_task(
        crontab(minute='*/5'),
        process_email_queue.s(),
        name='process-pending-emails'
    )
    
    # ==================== Weekly Tasks ====================
    
    sender.add_periodic_task(
        crontab(day_of_week=1, hour=6, minute=0),
        generate_weekly_report.s(),
        name='generate-weekly-reports'
    )
    
    sender.add_periodic_task(
        crontab(day_of_week=0, hour=3, minute=0),
        backup_user_data.s(),
        name='backup-user-progress'
    )
    
    sender.add_periodic_task(
        crontab(day_of_week=0, hour=2, minute=0),
        optimize_database.s(),
        name='optimize-database-tables'
    )


# ==================== TASK DEFINITIONS (Lazy Loading) ====================
# Define task signatures without importing the actual functions

@app.task(name='learning.tasks.cleanup_old_temp_files', bind=True)
def cleanup_old_temp_files(self):
    """Lazy-load and execute the actual task."""
    from learning.tasks import cleanup_old_temp_files as actual_task
    return actual_task()


@app.task(name='learning.tasks.generate_daily_analytics_report', bind=True)
def generate_daily_analytics_report(self):
    """Lazy-load and execute the actual task."""
    from learning.tasks import generate_daily_analytics_report as actual_task
    return actual_task()


@app.task(name='learning.tasks.check_ml_models_health', bind=True)
def check_ml_models_health(self):
    """Lazy-load and execute the actual task."""
    from learning.tasks import check_ml_models_health as actual_task
    return actual_task()


@app.task(name='learning.tasks.generate_weekly_report', bind=True)
def generate_weekly_report(self):
    """Lazy-load and execute the actual task."""
    from learning.tasks import generate_weekly_report as actual_task
    return actual_task()


@app.task(name='quiz_core.tasks.calculate_all_analytics', bind=True)
def calculate_all_analytics(self):
    """Lazy-load and execute the actual task."""
    from quiz_core.tasks import calculate_all_analytics as actual_task
    return actual_task()


@app.task(name='user_profiles.tasks.cleanup_expired_sessions', bind=True)
def cleanup_expired_sessions(self):
    """Lazy-load and execute the actual task."""
    from user_profiles.tasks import cleanup_expired_sessions as actual_task
    return actual_task()


@app.task(name='user_profiles.tasks.update_user_statistics', bind=True)
def update_user_statistics(self):
    """Lazy-load and execute the actual task."""
    from user_profiles.tasks import update_user_statistics as actual_task
    return actual_task()


@app.task(name='user_profiles.tasks.process_email_queue', bind=True)
def process_email_queue(self):
    """Lazy-load and execute the actual task."""
    from user_profiles.tasks import process_email_queue as actual_task
    return actual_task()


@app.task(name='user_profiles.tasks.backup_user_data', bind=True)
def backup_user_data(self):
    """Lazy-load and execute the actual task."""
    from user_profiles.tasks import backup_user_data as actual_task
    return actual_task()


@app.task(name='exam_management.tasks.generate_pending_certificates', bind=True)
def generate_pending_certificates(self):
    """Lazy-load and execute the actual task."""
    from exam_management.tasks import generate_pending_certificates as actual_task
    return actual_task()


@app.task(name='ai_tutor.tasks.sync_embeddings', bind=True)
def sync_embeddings(self):
    """Lazy-load and execute the actual task."""
    from ai_tutor.tasks import sync_embeddings as actual_task
    return actual_task()


@app.task(name='quiz_app.tasks.cleanup_old_results', bind=True)
def cleanup_old_results(self):
    """Lazy-load and execute the actual task."""
    from quiz_app.tasks import cleanup_old_results as actual_task
    return actual_task()


@app.task(name='quiz_app.tasks.optimize_database', bind=True)
def optimize_database(self):
    """Lazy-load and execute the actual task."""
    from quiz_app.tasks import optimize_database as actual_task
    return actual_task()


# ==================== CELERY SIGNALS ====================

@worker_ready.connect
def on_worker_ready(sender=None, conf=None, **kwargs):
    """Called when worker is ready."""
    logger.info(f"✅ Celery worker {sender} is ready")


@task_prerun.connect
def task_prerun_handler(sender=None, task_id=None, task=None, **kwargs):
    """Called before task execution."""
    logger.debug(f"▶️ Task {task.name}[{task_id}] starting")


@task_postrun.connect
def task_postrun_handler(sender=None, task_id=None, task=None, state=None, **kwargs):
    """Called after task execution."""
    logger.debug(f"✅ Task {task.name}[{task_id}] completed: {state}")


@task_failure.connect
def task_failure_handler(sender=None, task_id=None, exception=None, **kwargs):
    """Called when task fails."""
    logger.error(f"❌ Task {sender.name}[{task_id}] failed: {exception}")


# ==================== HEALTH CHECK ====================

@app.task(bind=True, name='celery.health_check')
def health_check(self):
    """Health check task."""
    return {
        'status': 'healthy',
        'worker_id': self.request.hostname,
        'task_id': self.request.id,
    }


# ==================== DEBUG INFO ====================

logger.info("=" * 60)
logger.info("🚀 Celery Application Initialized")
logger.info("=" * 60)
logger.info(f"Broker: {app.conf.broker_url or 'Not configured'}")
logger.info(f"Backend: {app.conf.result_backend or 'Not configured'}")
logger.info("=" * 60)