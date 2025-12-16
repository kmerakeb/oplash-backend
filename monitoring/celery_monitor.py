# monitoring/celery_monitor.py
from celery import Celery
from datetime import datetime, timedelta
import json

app = Celery('quiz_app')
app.config_from_object('django.conf:settings', namespace='CELERY')

def get_worker_stats():
    """Get comprehensive worker statistics."""
    inspect = app.control.inspect()
    
    stats = {
        'timestamp': datetime.now().isoformat(),
        'active_workers': [],
        'active_tasks': {},
        'scheduled_tasks': {},
        'reserved_tasks': {},
        'stats': {}
    }
    
    # Active workers
    active = inspect.active()
    if active:
        stats['active_workers'] = list(active.keys())
        stats['active_tasks'] = active
    
    # Scheduled tasks
    scheduled = inspect.scheduled()
    if scheduled:
        stats['scheduled_tasks'] = scheduled
    
    # Reserved tasks
    reserved = inspect.reserved()
    if reserved:
        stats['reserved_tasks'] = reserved
    
    # Worker stats
    worker_stats = inspect.stats()
    if worker_stats:
        stats['stats'] = worker_stats
    
    return stats

def check_task_queue_health():
    """Check health of task queues."""
    from redis import Redis
    import os
    
    redis_client = Redis(
        host=os.getenv('REDIS_HOST', 'localhost'),
        port=int(os.getenv('REDIS_PORT', 6379)),
        password=os.getenv('REDIS_PASSWORD'),
        db=0
    )
    
    queues = ['high_priority', 'default', 'low_priority']
    queue_stats = {}
    
    for queue in queues:
        queue_key = f'celery:{queue}'
        length = redis_client.llen(queue_key)
        queue_stats[queue] = {
            'length': length,
            'status': 'healthy' if length < 100 else 'warning' if length < 500 else 'critical'
        }
    
    return queue_stats

def get_task_failure_rate():
    """Calculate task failure rate."""
    from django_celery_results.models import TaskResult
    
    # Last hour
    one_hour_ago = datetime.now() - timedelta(hours=1)
    
    total = TaskResult.objects.filter(date_created__gte=one_hour_ago).count()
    failed = TaskResult.objects.filter(
        date_created__gte=one_hour_ago,
        status='FAILURE'
    ).count()
    
    failure_rate = (failed / total * 100) if total > 0 else 0
    
    return {
        'total_tasks': total,
        'failed_tasks': failed,
        'failure_rate': round(failure_rate, 2),
        'period': 'last_hour'
    }

if __name__ == '__main__':
    print("=== Celery Worker Statistics ===")
    print(json.dumps(get_worker_stats(), indent=2))
    
    print("\n=== Task Queue Health ===")
    print(json.dumps(check_task_queue_health(), indent=2))
    
    print("\n=== Task Failure Rate ===")
    print(json.dumps(get_task_failure_rate(), indent=2))