# ============================================================
# exam_management/tasks.py
# ============================================================
from celery import shared_task
from celery.utils.log import get_task_logger
from django.utils import timezone
from django.db import transaction
import secrets

logger = get_task_logger(__name__)


@shared_task(
    bind=True,
    name='exam_management.tasks.calculate_score',
    max_retries=3,
    default_retry_delay=60
)
def calculate_exam_score(self, attempt_id):
    """
    Calculate score for a completed exam attempt.
    """
    try:
        from exam_management.models import ExamAttempt
        
        attempt = ExamAttempt.objects.get(id=attempt_id)
        attempt.calculate_score()
        
        logger.info(f"Calculated score for attempt {attempt_id}: {attempt.score_percentage}%")
        
        return {
            'attempt_id': str(attempt_id),
            'score': float(attempt.score_percentage),
            'passed': attempt.passed
        }
    except Exception as exc:
        logger.error(f"Error calculating score for attempt {attempt_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(
    bind=True,
    name='exam_management.tasks.generate_certificate',
    max_retries=2
)
def generate_certificate(self, attempt_id):
    """
    Generate certificate for a passed exam attempt.
    """
    try:
        from exam_management.models import ExamAttempt, ExamCertificate
        
        attempt = ExamAttempt.objects.get(id=attempt_id)
        
        if not attempt.passed:
            logger.warning(f"Attempt {attempt_id} did not pass. No certificate generated.")
            return {'status': 'not_passed'}
        
        # Check if certificate already exists
        if hasattr(attempt, 'certificate'):
            logger.info(f"Certificate already exists for attempt {attempt_id}")
            return {'status': 'exists', 'certificate_id': str(attempt.certificate.id)}
        
        # Create certificate
        certificate = ExamCertificate.objects.create(
            attempt=attempt,
            student=attempt.student,
            exam=attempt.exam,
            certificate_number=f"CERT-{secrets.token_hex(5).upper()}",
            verification_code=secrets.token_hex(4).upper()
        )
        
        logger.info(f"Generated certificate {certificate.certificate_number} for attempt {attempt_id}")
        
        return {
            'status': 'created',
            'certificate_id': str(certificate.id),
            'certificate_number': certificate.certificate_number
        }
        
    except Exception as exc:
        logger.error(f"Error generating certificate for attempt {attempt_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(name='exam_management.tasks.generate_pending_certificates')
def generate_pending_certificates():
    """
    Batch generate certificates for all passed attempts without certificates.
    """
    from exam_management.models import ExamAttempt
    
    pending_attempts = ExamAttempt.objects.filter(
        passed=True,
        certificate__isnull=True,
        exam__issue_certificate=True
    ).values_list('id', flat=True)
    
    count = 0
    for attempt_id in pending_attempts:
        generate_certificate.delay(attempt_id)
        count += 1
    
    logger.info(f"Queued {count} certificates for generation")
    return {'queued': count}


@shared_task(name='exam_management.tasks.update_exam_analytics')
def update_exam_analytics(exam_id):
    """
    Update analytics for a specific exam.
    """
    try:
        from exam_management.models import Exam, ExamAnalytics
        
        exam = Exam.objects.get(id=exam_id)
        analytics, _ = ExamAnalytics.objects.get_or_create(exam=exam)
        
        # Update analytics (implement the logic from your ExamViewSet)
        completed_attempts = exam.attempts.filter(status='completed')
        
        analytics.total_attempts = completed_attempts.count()
        if analytics.total_attempts > 0:
            scores = list(completed_attempts.values_list('score_percentage', flat=True))
            scores.sort()
            
            analytics.avg_score = sum(scores) / len(scores)
            analytics.median_score = scores[len(scores) // 2]
            analytics.highest_score = max(scores)
            analytics.lowest_score = min(scores)
        
        analytics.save()
        
        logger.info(f"Updated analytics for exam {exam_id}")
        return {'status': 'success', 'exam_id': str(exam_id)}
        
    except Exception as exc:
        logger.error(f"Error updating analytics for exam {exam_id}: {exc}")
        raise



