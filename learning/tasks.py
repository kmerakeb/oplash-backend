# learning/tasks.py

from django.core.cache import cache
from django.core.mail import send_mail
from django.conf import settings
import logging

from celery.utils.log import get_task_logger
from django.core.files.base import ContentFile
from pathlib import Path
import os

logger = get_task_logger(__name__)
from celery import shared_task



@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60
)
def generate_tts_audio_async(self, text, speaker, variant, user_id):
    """
    Asynchronously generate TTS audio.
    
    Args:
        text: Text to convert to speech
        speaker: Speaker voice
        variant: Language variant
        user_id: User requesting generation
        
    Returns:
        str: Path to generated audio file
    """
    try:
        from learning.tts.utils import generate_tts_audio
        from learning.models import LearningItem
        
        logger.info(f"Generating TTS for user {user_id}")
        
        audio_path = generate_tts_audio(text, speaker, variant)
        
        # Store result in cache
        cache_key = f'tts_result_{self.request.id}'
        cache.set(cache_key, audio_path, timeout=3600)  # 1 hour
        
        return audio_path
        
    except Exception as e:
        logger.error(f"TTS generation failed: {e}", exc_info=True)
        
        # Retry on failure
        raise self.retry(exc=e)

@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60
)
def transcribe_audio_async(self, audio_file_path, script, user_id):
    """
    Asynchronously transcribe audio file.
    
    Args:
        audio_file_path: Path to audio file
        script: Script type (kabyle, tifinagh)
        user_id: User requesting transcription
        
    Returns:
        str: Transcription text
    """
    try:
        from learning.asr.utils import transcribe_audio_file
        
        logger.info(f"Transcribing audio for user {user_id}, script: {script}")
        
        transcription = transcribe_audio_file(audio_file_path, script)
        
        # Store result
        cache_key = f'asr_result_{self.request.id}'
        cache.set(cache_key, transcription, timeout=3600)
        
        return transcription
        
    except Exception as e:
        logger.error(f"ASR transcription failed: {e}", exc_info=True)
        raise self.retry(exc=e)

@shared_task
def cleanup_old_temp_files():
    """
    Periodic task to clean up old temporary audio files.
    Run this daily via Celery Beat.
    """
    import os
    import time
    from django.conf import settings
    
    temp_dir = os.path.join(settings.MEDIA_ROOT, 'temp')
    if not os.path.exists(temp_dir):
        return
    
    current_time = time.time()
    deleted_count = 0
    
    for filename in os.listdir(temp_dir):
        filepath = os.path.join(temp_dir, filename)
        
        # Delete files older than 24 hours
        if os.path.isfile(filepath):
            file_age = current_time - os.path.getmtime(filepath)
            if file_age > 86400:  # 24 hours
                try:
                    os.remove(filepath)
                    deleted_count += 1
                except Exception as e:
                    logger.error(f"Failed to delete {filepath}: {e}")
    
    logger.info(f"Cleaned up {deleted_count} old temp files")
    return deleted_count

@shared_task
def generate_learning_analytics(user_id):
    """
    Generate comprehensive learning analytics for a user.
    This can be computationally expensive, so run asynchronously.
    """
    from user_profiles.models import CustomUser
    from learning.models import LearningProgress
    from django.db.models import Avg, Count, Sum
    
    try:
        user = CustomUser.objects.get(id=user_id)
        
        analytics = {
            'total_items_studied': LearningProgress.objects.filter(
                user=user
            ).count(),
            'average_score': LearningProgress.objects.filter(
                user=user
            ).aggregate(Avg('score'))['score__avg'] or 0,
            'total_time_spent': LearningProgress.objects.filter(
                user=user
            ).aggregate(Sum('time_spent'))['time_spent__sum'] or 0,
            'mastery_level': calculate_mastery_level(user),
            'weak_areas': identify_weak_areas(user),
            'recommended_items': get_recommendations(user),
        }
        
        # Cache analytics
        cache_key = f'user_analytics_{user_id}'
        cache.set(cache_key, analytics, timeout=3600)
        
        return analytics
        
    except Exception as e:
        logger.error(f"Analytics generation failed for user {user_id}: {e}")
        raise

def calculate_mastery_level(user):
    """Calculate user's overall mastery level."""
    # Implement your mastery calculation logic
    pass

def identify_weak_areas(user):
    """Identify topics where user needs improvement."""
    # Implement weak area identification
    pass

def get_recommendations(user):
    """Get personalized learning recommendations."""
    # Implement recommendation logic
    pass


def generate_audio(self, item_id, text, language='kab'):
    """
    Generate TTS audio for a learning item.
    """
    try:
        from learning.models import Item
        from learning.tts.utils_improved import generate_speech
        
        item = Item.objects.get(id=item_id)
        
        # Generate audio
        audio_bytes = generate_speech(text, language=language)
        
        if audio_bytes:
            # Save audio file
            filename = f"item_{item_id}_audio.wav"
            item.audio.save(filename, ContentFile(audio_bytes), save=True)
            
            logger.info(f"Generated audio for item {item_id}")
            return {'status': 'success', 'item_id': str(item_id)}
        else:
            logger.error(f"Failed to generate audio for item {item_id}")
            return {'status': 'failed', 'item_id': str(item_id)}
            
    except Exception as exc:
        logger.error(f"Error generating audio for item {item_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(name='learning.tasks.cleanup_old_temp_files')
def cleanup_old_temp_files():
    """
    Clean up temporary files older than 24 hours.
    """
    from django.conf import settings
    from datetime import datetime, timedelta
    
    temp_dir = Path(settings.MEDIA_ROOT) / 'temp'
    if not temp_dir.exists():
        return {'status': 'no_temp_dir', 'deleted': 0}
    
    cutoff_time = datetime.now() - timedelta(hours=24)
    deleted_count = 0
    
    for file_path in temp_dir.rglob('*'):
        if file_path.is_file():
            file_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
            if file_mtime < cutoff_time:
                try:
                    file_path.unlink()
                    deleted_count += 1
                except Exception as e:
                    logger.error(f"Error deleting {file_path}: {e}")
    
    logger.info(f"Cleaned up {deleted_count} temporary files")
    return {'status': 'success', 'deleted': deleted_count}


@shared_task(name='learning.tasks.generate_daily_analytics_report')
def generate_daily_analytics_report():
    """
    Generate daily analytics report.
    """
    from learning.models import UserProgress, Item
    from django.db.models import Count, Avg
    from datetime import datetime, timedelta
    
    yesterday = datetime.now() - timedelta(days=1)
    
    stats = {
        'date': yesterday.date().isoformat(),
        'total_completions': UserProgress.objects.filter(
            completed_at__date=yesterday.date()
        ).count(),
        'active_users': UserProgress.objects.filter(
            last_activity__date=yesterday.date()
        ).values('user').distinct().count(),
        'avg_progress': UserProgress.objects.aggregate(
            Avg('progress_percentage')
        )['progress_percentage__avg'],
    }
    
    logger.info(f"Generated daily analytics: {stats}")
    return stats


@shared_task(name='learning.tasks.check_ml_models_health')
def check_ml_models_health():
    """
    Check health of ML models (TTS, ASR).
    """
    health_status = {
        'tts': 'unknown',
        'asr': 'unknown',
        'timestamp': timezone.now().isoformat()
    }
    
    # Check TTS
    try:
        from learning.tts.model_manager import TTSModelManager
        tts_manager = TTSModelManager()
        if tts_manager.model is not None:
            health_status['tts'] = 'healthy'
        else:
            health_status['tts'] = 'unhealthy'
    except Exception as e:
        health_status['tts'] = f'error: {str(e)}'
        logger.error(f"TTS health check failed: {e}")
    
    # Check ASR
    try:
        from learning.asr.model_manager import ASRModelManager
        asr_manager = ASRModelManager()
        if asr_manager.model is not None:
            health_status['asr'] = 'healthy'
        else:
            health_status['asr'] = 'unhealthy'
    except Exception as e:
        health_status['asr'] = f'error: {str(e)}'
        logger.error(f"ASR health check failed: {e}")
    
    logger.info(f"ML models health check: {health_status}")
    return health_status


@shared_task(name='learning.tasks.generate_weekly_report')
def generate_weekly_report():
    """
    Generate weekly learning report.
    """
    from learning.models import UserProgress
    from datetime import datetime, timedelta
    
    week_ago = datetime.now() - timedelta(days=7)
    
    report = {
        'week_start': week_ago.date().isoformat(),
        'week_end': datetime.now().date().isoformat(),
        'total_completions': UserProgress.objects.filter(
            completed_at__gte=week_ago
        ).count(),
        'active_users': UserProgress.objects.filter(
            last_activity__gte=week_ago
        ).values('user').distinct().count(),
    }
    
    logger.info(f"Generated weekly report: {report}")
    return report
