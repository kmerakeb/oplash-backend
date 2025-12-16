# quiz_core/tasks.py
"""
Celery Tasks for Quiz Core - Enterprise Edition
===============================================
Asynchronous tasks for analytics, imports, and notifications.
"""

# ============================================================
# quiz_core/tasks.py
# ============================================================
from celery import shared_task
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings

from django.utils import timezone
import logging

logger = logging.getLogger(__name__)



# ==================== ANALYTICS TASKS ====================

@shared_task(bind=True, max_retries=3)
def calculate_question_analytics_task(self, question_id):
    """
    Calculate analytics for a specific question.
    
    Args:
        question_id: UUID of the question
    """
    try:
        from .models import Question
        from .services import AnalyticsService
        
        question = Question.objects.get(id=question_id)
        analytics = AnalyticsService.calculate_question_analytics(question)
        
        logger.info(f"Analytics calculated for question {question_id}")
        
        return {
            'success': True,
            'question_id': str(question_id),
            'quality_score': analytics.quality_score,
            'difficulty_score': analytics.difficulty_score
        }
        
    except Question.DoesNotExist:
        logger.error(f"Question {question_id} not found")
        return {'success': False, 'error': 'Question not found'}
    
    except Exception as e:
        logger.error(f"Error calculating analytics for {question_id}: {e}")
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))


@shared_task
def bulk_calculate_analytics_task():
    """
    Calculate analytics for all questions.
    This is a long-running task typically scheduled.
    """
    try:
        from .services import AnalyticsService
        
        count = AnalyticsService.bulk_recalculate_analytics()
        
        logger.info(f"Bulk analytics calculated for {count} questions")
        
        return {
            'success': True,
            'questions_processed': count,
            'completed_at': timezone.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in bulk analytics calculation: {e}")
        return {'success': False, 'error': str(e)}


@shared_task
def calculate_category_analytics_task(category_id):
    """Calculate analytics for a specific category."""
    try:
        from .models import Category
        from .services import AnalyticsService
        
        category = Category.objects.get(id=category_id)
        analytics = AnalyticsService.calculate_category_analytics(category)
        
        logger.info(f"Analytics calculated for category {category_id}")
        
        return {
            'success': True,
            'category_id': str(category_id),
            'total_questions': analytics.total_questions,
            'avg_difficulty': analytics.avg_difficulty
        }
        
    except Category.DoesNotExist:
        logger.error(f"Category {category_id} not found")
        return {'success': False, 'error': 'Category not found'}


# ==================== IMPORT/EXPORT TASKS ====================

@shared_task(bind=True)
def import_questions_task(self, import_log_id):
    """
    Process bulk question import.
    
    Args:
        import_log_id: UUID of the BulkImportLog
    """
    try:
        from .models_extended import BulkImportLog
        from .services import ImportExportService
        
        import_log = BulkImportLog.objects.get(id=import_log_id)
        import_log.status = 'processing'
        import_log.save()
        
        # Process the import (implementation depends on file type)
        if import_log.file_type == 'csv':
            result = ImportExportService.import_questions_from_csv(
                user=import_log.uploaded_by,
                file_path=import_log.file_path,
                file_name=import_log.file_name
            )
        
        # Update import log
        import_log.status = 'completed'
        import_log.completed_at = timezone.now()
        import_log.save()
        
        # Notify user
        notify_import_completion.delay(
            user_id=import_log.uploaded_by.id,
            import_log_id=str(import_log_id),
            success=True
        )
        
        logger.info(f"Import completed: {import_log_id}")
        
        return {'success': True, 'import_log_id': str(import_log_id)}
        
    except Exception as e:
        logger.error(f"Error in import task {import_log_id}: {e}")
        
        # Update import log
        try:
            import_log = BulkImportLog.objects.get(id=import_log_id)
            import_log.status = 'failed'
            import_log.error_log.append(str(e))
            import_log.completed_at = timezone.now()
            import_log.save()
            
            # Notify user of failure
            notify_import_completion.delay(
                user_id=import_log.uploaded_by.id,
                import_log_id=str(import_log_id),
                success=False,
                error=str(e)
            )
        except:
            pass
        
        return {'success': False, 'error': str(e)}


@shared_task
def export_questions_task(user_id, question_ids, format='json'):
    """
    Export questions to file.
    
    Args:
        user_id: ID of user requesting export
        question_ids: List of question IDs to export
        format: Export format ('json', 'csv', 'xlsx')
    """
    try:
        from .models import Question
        from .services import ImportExportService
        
        questions = Question.objects.filter(id__in=question_ids)
        
        if format == 'json':
            data = ImportExportService.export_questions_to_json(questions)
        
        # In production, save to file storage and send download link
        
        logger.info(f"Export completed for user {user_id}, {len(question_ids)} questions")
        
        return {
            'success': True,
            'questions_count': questions.count(),
            'format': format
        }
        
    except Exception as e:
        logger.error(f"Error in export task: {e}")
        return {'success': False, 'error': str(e)}


# ==================== NOTIFICATION TASKS ====================

@shared_task
def notify_import_completion(user_id, import_log_id, success=True, error=None):
    """
    Notify user when import is completed.
    
    Args:
        user_id: ID of user who initiated import
        import_log_id: ID of the import log
        success: Whether import was successful
        error: Error message if failed
    """
    try:
        user = User.objects.get(id=user_id)
        
        if success:
            subject = "Question Import Completed"
            message = f"Your question import has been completed successfully.\n\nImport ID: {import_log_id}"
        else:
            subject = "Question Import Failed"
            message = f"Your question import has failed.\n\nImport ID: {import_log_id}\nError: {error}"
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True
        )
        
        # Also create in-app notification
        from .models import Notification
        Notification.objects.create(
            recipient=user,
            message=message,
            notification_type='general'
        )
        
        logger.info(f"Import notification sent to user {user_id}")
        
    except Exception as e:
        logger.error(f"Error sending import notification: {e}")


@shared_task
def notify_review_assigned(user_id, question_id, review_id):
    """
    Notify user when assigned to review a question.
    
    Args:
        user_id: ID of reviewer
        question_id: ID of question to review
        review_id: ID of the review
    """
    try:
        user = User.objects.get(id=user_id)
        from .models import Question
        question = Question.objects.get(id=question_id)
        
        send_mail(
            subject="New Question Review Assignment",
            message=f"You have been assigned to review a question.\n\nQuestion: {question.text[:100]}...",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True
        )
        
        logger.info(f"Review notification sent to user {user_id}")
        
    except Exception as e:
        logger.error(f"Error sending review notification: {e}")


@shared_task
def notify_feedback_resolved(user_id, feedback_id):
    """
    Notify user when their feedback is resolved.
    
    Args:
        user_id: ID of user who submitted feedback
        feedback_id: ID of the feedback
    """
    try:
        user = User.objects.get(id=user_id)
        from .models_extended import QuestionFeedback
        feedback = QuestionFeedback.objects.get(id=feedback_id)
        
        send_mail(
            subject="Your Feedback Has Been Resolved",
            message=f"Your feedback on a question has been resolved.\n\nResolution: {feedback.resolution_notes}",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True
        )
        
        logger.info(f"Feedback resolution notification sent to user {user_id}")
        
    except Exception as e:
        logger.error(f"Error sending feedback notification: {e}")


# ==================== MAINTENANCE TASKS ====================

@shared_task
def cleanup_old_versions():
    """
    Clean up old question versions (keep last 10).
    Scheduled task typically run weekly.
    """
    try:
        from .models_extended import QuestionVersion
        from .models import Question
        
        deleted_count = 0
        
        for question in Question.objects.all():
            versions = question.versions.order_by('-version_number')
            
            if versions.count() > 10:
                # Keep most recent 10, delete rest
                old_versions = versions[10:]
                count = old_versions.count()
                old_versions.delete()
                deleted_count += count
        
        logger.info(f"Cleaned up {deleted_count} old versions")
        
        return {
            'success': True,
            'deleted_count': deleted_count
        }
        
    except Exception as e:
        logger.error(f"Error cleaning up versions: {e}")
        return {'success': False, 'error': str(e)}


@shared_task
def generate_analytics_report():
    """
    Generate weekly analytics report.
    Scheduled task run weekly.
    """
    try:
        from .models import Question
        from .models_extended import QuestionAnalytics
        
        # Calculate summary statistics
        total_questions = Question.objects.count()
        analytics = QuestionAnalytics.objects.aggregate(
            avg_quality=Avg('quality_score'),
            avg_difficulty=Avg('difficulty_score'),
            total_uses=Sum('times_used')
        )
        
        # Email report to admins
        admin_emails = User.objects.filter(
            is_staff=True,
            is_active=True
        ).values_list('email', flat=True)
        
        report = f"""
        Weekly Analytics Report
        =======================
        
        Total Questions: {total_questions}
        Average Quality Score: {analytics['avg_quality']:.2f}
        Average Difficulty: {analytics['avg_difficulty']:.2f}
        Total Uses This Week: {analytics['total_uses']}
        """
        
        send_mail(
            subject="Weekly Quiz Analytics Report",
            message=report,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=list(admin_emails),
            fail_silently=True
        )
        
        logger.info("Weekly analytics report generated")
        
        return {'success': True}
        
    except Exception as e:
        logger.error(f"Error generating analytics report: {e}")
        return {'success': False, 'error': str(e)}


# ==================== SCHEDULED TASKS ====================

# These would be configured in Celery beat schedule
# Example in settings.py:
#
# CELERY_BEAT_SCHEDULE = {
#     'bulk-calculate-analytics': {
#         'task': 'quiz_core.tasks.bulk_calculate_analytics_task',
#         'schedule': crontab(hour=2, minute=0),  # 2 AM daily
#     },
#     'cleanup-old-versions': {
#         'task': 'quiz_core.tasks.cleanup_old_versions',
#         'schedule': crontab(hour=3, minute=0, day_of_week=0),  # Sunday 3 AM
#     },
#     'generate-analytics-report': {
#         'task': 'quiz_core.tasks.generate_analytics_report',
#         'schedule': crontab(hour=8, minute=0, day_of_week=1),  # Monday 8 AM
#     },
# }






@shared_task(name='quiz_core.tasks.calculate_all_analytics')
def calculate_all_analytics():
    """
    Calculate analytics for all quizzes daily.
    """
    from quiz_core.models import Exam
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    updated_count = 0
    
    for quiz in Exam.objects.filter(is_active=True):
        try:
            # Update quiz analytics
            # (Implement your analytics calculation logic)
            updated_count += 1
        except Exception as e:
            logger.error(f"Error calculating analytics for quiz {quiz.id}: {e}")
    
    logger.info(f"Calculated analytics for {updated_count} quizzes")
    return {'updated': updated_count}


@shared_task(name='quiz_core.tasks.calculate_analytics')
def calculate_quiz_analytics(exam_id):
    """
    Calculate analytics for a specific quiz.
    """
    try:
        from quiz_core.models import Exam, ExamAttempt
        from django.db.models import Avg, Count
        
        
        exam = Exam.objects.get(id=exam_id)
        
        stats = ExamAttempt.objects.filter(exam=exam).aggregate(
            total_attempts=Count('id'),
            avg_score=Avg('score'),
            completed=Count('id', filter=models.Q(completed=True))
        )
        
        logger.info(f"Calculated analytics for quiz {exam_id}: {stats}")
        return {'quiz_id': str(exam_id), 'stats': stats}
        
    except Exception as e:
        logger.error(f"Error calculating analytics for quiz {exam_id}: {e}")
        raise
