

# ============================================================
# quiz_app/tasks.py (General app tasks)
# ============================================================
from celery import shared_task
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)


@shared_task(name='quiz_app.tasks.cleanup_old_results')
def cleanup_old_results():
    """
    Clean up old Celery result records.
    """
    from django_celery_results.models import TaskResult
    from datetime import datetime, timedelta
    
    cutoff_date = datetime.now() - timedelta(days=7)
    deleted_count, _ = TaskResult.objects.filter(
        date_created__lt=cutoff_date
    ).delete()
    
    logger.info(f"Cleaned up {deleted_count} old task results")
    return {'deleted': deleted_count}


@shared_task(name='quiz_app.tasks.optimize_database')
def optimize_database():
    """
    Weekly database optimization.
    """
    from django.db import connection
    
    with connection.cursor() as cursor:
        # PostgreSQL specific
        cursor.execute("VACUUM ANALYZE;")
    
    logger.info("Database optimization completed")
    return {'status': 'completed'}


@shared_task(name='quiz_app.tasks.health_check')
def health_check():
    """
    System health check task.
    """
    from django.db import connection
    from django.core.cache import cache
    
    health_status = {
        'database': 'unknown',
        'cache': 'unknown',
        'timestamp': timezone.now().isoformat()
    }
    
    # Check database
    try:
        connection.ensure_connection()
        health_status['database'] = 'healthy'
    except Exception as e:
        health_status['database'] = f'unhealthy: {str(e)}'
    
    # Check cache
    try:
        cache.set('health_check', 'ok', 10)
        if cache.get('health_check') == 'ok':
            health_status['cache'] = 'healthy'
        else:
            health_status['cache'] = 'unhealthy'
    except Exception as e:
        health_status['cache'] = f'unhealthy: {str(e)}'
    
    logger.info(f"Health check completed: {health_status}")
    return health_status


# e.g., in learning/tasks.py
from celery import shared_task
import os
from pathlib import Path
from django.conf import settings

@shared_task
def cleanup_old_temp_files():
    temp_dir = Path(settings.FILE_UPLOAD_TEMP_DIR)
    for file in temp_dir.glob("*"):
        try:
            file.unlink()
        except Exception as e:
            print(f"Failed to delete {file}: {e}")
