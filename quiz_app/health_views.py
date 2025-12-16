# quiz_app/health_views.py
from django.http import JsonResponse
from django.db import connection
from django.core.cache import cache
from django.conf import settings
import redis
import logging
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from celery import current_app


logger = logging.getLogger(__name__)

def health_check(request):
    """
    Comprehensive health check endpoint.
    Returns 200 if all systems operational, 503 otherwise.
    """
    health_status = {
        'status': 'healthy',
        'checks': {},
        'version': settings.VERSION if hasattr(settings, 'VERSION') else '1.0.0',
    }
    
    # Check database
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        health_status['checks']['database'] = {'status': 'healthy'}
    except Exception as e:
        health_status['status'] = 'unhealthy'
        health_status['checks']['database'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
        logger.error(f"Database health check failed: {e}")
    
    # Check Redis
    try:
        cache.set('health_check', 'ok', timeout=10)
        if cache.get('health_check') == 'ok':
            health_status['checks']['cache'] = {'status': 'healthy'}
        else:
            raise Exception("Cache read/write failed")
    except Exception as e:
        health_status['status'] = 'unhealthy'
        health_status['checks']['cache'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
        logger.error(f"Cache health check failed: {e}")
    
    # Check TTS model
    try:
        from learning.tts.model_manager import tts_manager
        if tts_manager.is_ready():
            health_status['checks']['tts_model'] = {'status': 'healthy'}
        else:
            health_status['checks']['tts_model'] = {'status': 'degraded'}
    except Exception as e:
        health_status['checks']['tts_model'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
        logger.error(f"TTS model health check failed: {e}")
    
    # Check ASR models
    try:
        from learning.asr.model_manager import asr_manager
        models_status = {}
        for dialect in ['kabyle', 'tifinagh']:
            models_status[dialect] = 'healthy' if asr_manager.is_ready(dialect) else 'not_loaded'
        health_status['checks']['asr_models'] = models_status
    except Exception as e:
        health_status['checks']['asr_models'] = {
            'status': 'unhealthy',
            'error': str(e)
        }
        logger.error(f"ASR models health check failed: {e}")
    
    status_code = 200 if health_status['status'] == 'healthy' else 503
    return JsonResponse(health_status, status=status_code)

def readiness_check(request):
    """
    Readiness check for Kubernetes/load balancers.
    Returns 200 only if service is ready to accept traffic.
    """
    checks = []
    
    # Database
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        checks.append(True)
    except:
        checks.append(False)
    
    # Cache
    try:
        cache.set('readiness', 'ok', timeout=10)
        checks.append(cache.get('readiness') == 'ok')
    except:
        checks.append(False)
    
    is_ready = all(checks)
    status_code = 200 if is_ready else 503
    
    return JsonResponse({
        'ready': is_ready
    }, status=status_code)

def liveness_check(request):
    """
    Liveness check for Kubernetes.
    Returns 200 if process is alive (even if degraded).
    """
    return JsonResponse({'alive': True}, status=200)

def detailed_health_check(request):
    """
    Detailed health check endpoint for debugging.
    Includes timestamps and detailed error messages.
    """
    import datetime
    health_status = {
        'timestamp': datetime.datetime.utcnow().isoformat() + 'Z',
        'checks': {},
    }
    
    # Database
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        health_status['checks']['database'] = {
            'status': 'healthy',
            'checked_at': datetime.datetime.utcnow().isoformat() + 'Z'
        }
    except Exception as e:
        health_status['checks']['database'] = {
            'status': 'unhealthy',
            'error': str(e),
            'checked_at': datetime.datetime.utcnow().isoformat() + 'Z'
        }
    
    # Cache
    try:
        cache.set('detailed_health_check', 'ok', timeout=10)
        if cache.get('detailed_health_check') == 'ok':
            health_status['checks']['cache'] = {
                'status': 'healthy',
                'checked_at': datetime.datetime.utcnow().isoformat() + 'Z'
            }
        else:
            raise Exception("Cache read/write failed")
    except Exception as e:
        health_status['checks']['cache'] = {
            'status': 'unhealthy',
            'error': str(e),
            'checked_at': datetime.datetime.utcnow().isoformat() + 'Z'
        }
    
    status_code = 200 if all(check['status'] == 'healthy' for check in health_status['checks'].values()) else 503
    return JsonResponse(health_status, status=status_code)

@api_view(['GET'])
@permission_classes([AllowAny])
def celery_health(request):
    """Celery health check endpoint."""
    inspect = current_app.control.inspect()
    
    health = {
        'status': 'healthy',
        'workers': [],
        'active_tasks': 0,
        'scheduled_tasks': 0,
    }
    
    # Check workers
    stats = inspect.stats()
    if stats:
        health['workers'] = list(stats.keys())
    else:
        health['status'] = 'unhealthy'
        health['error'] = 'No workers available'
    
    # Count tasks
    active = inspect.active()
    if active:
        health['active_tasks'] = sum(len(tasks) for tasks in active.values())
    
    scheduled = inspect.scheduled()
    if scheduled:
        health['scheduled_tasks'] = sum(len(tasks) for tasks in scheduled.values())
    
    return Response(health)