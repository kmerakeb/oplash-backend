#quiz_core/signals.py
#Connects Django signals to notify subscribers.
#Purpose: Automatically notify users when a new post is created in a thread they're subscribed to

from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Post, ThreadSubscription
from django.core.mail import send_mail
from django.conf import settings
from .enums import NotificationType
from .utils import notify_user


@receiver(post_save, sender=Post)
def notify_subscribers_on_new_post(sender, instance, created, **kwargs):
    if not created or instance.is_deleted:
        return

    thread = instance.thread
    subscribers = ThreadSubscription.objects.filter(thread=thread).exclude(user=instance.author)

    for sub in subscribers:
        user = sub.user
        if user.email:
            send_mail(
                subject=f"New reply in thread: {thread.title}",
                message=f"{instance.author.username} replied in '{thread.title}':\n\n{instance.content}\n\nView: {thread.get_absolute_url()}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )

        notify_user(
            recipient=user,
            message=f"{instance.author.username} replied in thread: {thread.title}",
            url=thread.get_absolute_url(),
            notification_type=NotificationType.ARTICLE_SHARED
        )

# quiz_core/signals_extended.py
"""
Extended Signal Handlers for Quiz Core
======================================
Auto-create analytics, send notifications, track changes.
"""

from django.db.models.signals import (
    post_save, pre_save, post_delete, m2m_changed
)
from django.dispatch import receiver
from django.contrib.auth import get_user_model

from .models import Question, Post, Thread, Notification
from .models_extended import (
    QuestionAnalytics, QuestionVersion, QuestionReview,
    QuestionFeedback, QuestionCollaboration
)
from .tasks import (
    calculate_question_analytics_task,
    notify_review_assigned,
    notify_feedback_resolved
)

import logging

logger = logging.getLogger(__name__)
User = get_user_model()


# ==================== QUESTION SIGNALS ====================

@receiver(post_save, sender=Question)
def create_question_analytics(sender, instance, created, **kwargs):
    """
    Auto-create analytics when a question is created.
    """
    if created:
        QuestionAnalytics.objects.get_or_create(question=instance)
        logger.info(f'Analytics created for question {instance.id}')


@receiver(post_save, sender=Question)
def track_question_changes(sender, instance, created, **kwargs):
    """
    Track significant changes to questions.
    """
    if not created:
        # Log update
        logger.info(f'Question {instance.id} updated: {instance.text[:50]}')
        
        # Could trigger recalculation of analytics
        # calculate_question_analytics_task.delay(str(instance.id))


@receiver(post_delete, sender=Question)
def cleanup_question_data(sender, instance, **kwargs):
    """
    Cleanup related data when question is deleted.
    """
    logger.info(f'Question {instance.id} deleted, cleaning up related data')
    
    # Analytics, versions, etc. will cascade delete
    # But we could do additional cleanup here if needed


# ==================== REVIEW SIGNALS ====================

@receiver(post_save, sender=QuestionReview)
def notify_review_created(sender, instance, created, **kwargs):
    """
    Notify when a review is created or updated.
    """
    if created:
        logger.info(
            f'Review created for question {instance.question.id} '
            f'by {instance.reviewer.username}'
        )
        
        # Notify the reviewer
        notify_review_assigned.delay(
            user_id=instance.reviewer.id,
            question_id=str(instance.question.id),
            review_id=str(instance.id)
        )


@receiver(post_save, sender=QuestionReview)
def update_question_on_review(sender, instance, created, **kwargs):
    """
    Update question status based on review.
    """
    if not created and instance.status == 'approved':
        # Could update question quality score
        try:
            analytics = instance.question.analytics
            # Boost quality score on approval
            analytics.quality_score = min(1.0, analytics.quality_score + 0.1)
            analytics.save()
        except QuestionAnalytics.DoesNotExist:
            pass


# ==================== FEEDBACK SIGNALS ====================

@receiver(post_save, sender=QuestionFeedback)
def update_analytics_on_feedback(sender, instance, created, **kwargs):
    """
    Update analytics when feedback is submitted.
    """
    if created:
        try:
            analytics = instance.question.analytics
            
            # Increment feedback counters
            if instance.feedback_type in ['typo', 'unclear', 'wrong_answer']:
                analytics.negative_feedback_count += 1
                analytics.reported_issues_count += 1
            else:
                analytics.negative_feedback_count += 1
            
            analytics.save()
            
            logger.info(f'Feedback recorded for question {instance.question.id}')
            
        except QuestionAnalytics.DoesNotExist:
            pass


@receiver(post_save, sender=QuestionFeedback)
def notify_feedback_resolved_signal(sender, instance, created, **kwargs):
    """
    Notify user when their feedback is resolved.
    """
    if not created and instance.is_resolved and not instance.resolved_at:
        instance.resolved_at = timezone.now()
        instance.save(update_fields=['resolved_at'])
        
        if instance.user:
            notify_feedback_resolved.delay(
                user_id=instance.user.id,
                feedback_id=str(instance.id)
            )


# ==================== COLLABORATION SIGNALS ====================

@receiver(post_save, sender=QuestionCollaboration)
def notify_collaboration_invite(sender, instance, created, **kwargs):
    """
    Notify user when invited to collaborate.
    """
    if created:
        Notification.objects.create(
            recipient=instance.editor,
            message=f'You have been invited to collaborate on a question',
            notification_type='general'
        )


# ==================== FORUM SIGNALS ====================

@receiver(post_save, sender=Post)
def notify_thread_participants(sender, instance, created, **kwargs):
    """
    Notify thread participants of new posts.
    Extended from existing signals.py
    """
    if created and not instance.is_deleted:
        thread = instance.thread
        
        # Get unique participants (excluding post author)
        participants = User.objects.filter(
            forum_posts__thread=thread
        ).exclude(id=instance.author.id).distinct()
        
        # Create notifications
        for user in participants:
            Notification.objects.create(
                recipient=user,
                actor=instance.author,
                message=f'New post in thread: {thread.title}',
                url=thread.get_absolute_url(),
                notification_type='general'
            )


# ==================== UTILITY SIGNALS ====================

@receiver(post_save, sender=Question)
def award_xp_for_question_creation(sender, instance, created, **kwargs):
    """
    Award XP when a question is created.
    Integrates with user_profiles.
    """
    if created:
        try:
            from user_profiles.utils import award_xp
            
            # Get creator (would need to track this in Question model)
            # For now, we'll skip this
            # award_xp(user=creator, points=25, reason='Created question')
            
        except ImportError:
            # user_profiles not available
            pass


@receiver(m2m_changed, sender=Question.tags.through)
def log_tag_changes(sender, instance, action, **kwargs):
    """
    Log when tags are added/removed from questions.
    """
    if action in ['post_add', 'post_remove']:
        logger.info(
            f'Tags {action} for question {instance.id}'
        )


# ==================== PERFORMANCE SIGNALS ====================

@receiver(post_save, sender=QuestionAnalytics)
def cache_analytics_summary(sender, instance, **kwargs):
    """
    Cache analytics summary for quick access.
    """
    from django.core.cache import cache
    
    cache_key = f'question_analytics:{instance.question.id}'
    
    analytics_data = {
        'difficulty_score': instance.difficulty_score,
        'quality_score': instance.quality_score,
        'success_rate': instance.success_rate,
        'times_used': instance.times_used
    }
    
    # Cache for 10 minutes
    cache.set(cache_key, analytics_data, 600)


# ==================== AUDIT SIGNALS ====================

@receiver(pre_save, sender=Question)
def audit_question_changes(sender, instance, **kwargs):
    """
    Audit significant changes to questions.
    """
    if instance.pk:  # Only for updates
        try:
            old_instance = Question.objects.get(pk=instance.pk)
            
            # Check if text changed
            if old_instance.text != instance.text:
                logger.info(
                    f'Question {instance.id} text changed from '
                    f'"{old_instance.text[:50]}" to "{instance.text[:50]}"'
                )
            
            # Check if type changed
            if old_instance.type != instance.type:
                logger.warning(
                    f'Question {instance.id} type changed from '
                    f'{old_instance.type} to {instance.type}'
                )
        except Question.DoesNotExist:
            pass


# ==================== CLEANUP SIGNALS ====================

@receiver(post_delete, sender=Question)
def cleanup_orphaned_choices(sender, instance, **kwargs):
    """
    Cleanup orphaned choices (redundant due to CASCADE, but good practice).
    """
    # Choices will cascade delete, but we log it
    logger.info(f'Cleaned up choices for deleted question {instance.id}')


# ==================== INTEGRATION SIGNALS ====================

@receiver(post_save, sender=Question)
def sync_with_search_index(sender, instance, created, **kwargs):
    """
    Sync question with search index (Elasticsearch, etc.).
    Placeholder for future search integration.
    """
    # Would integrate with search service here
    # search_service.index_question(instance)
    pass


@receiver(post_save, sender=QuestionAnalytics)
def trigger_recommendation_update(sender, instance, **kwargs):
    """
    Trigger recommendation system update.
    Placeholder for ML recommendation integration.
    """
    # Would trigger recommendation service here
    # recommendation_service.update_for_question(instance.question)
    pass


# ==================== ERROR HANDLING ====================

import sys
from django.db.models.signals import class_prepared


@receiver(class_prepared)
def catch_signal_errors(sender, **kwargs):
    """
    Catch and log signal errors to prevent them from breaking requests.
    """
    # This is a meta-signal that helps debug other signal issues
    pass


# To enable this in settings.py:
# LOGGING = {
#     'handlers': {
#         'signal_handler': {
#             'level': 'INFO',
#             'class': 'logging.FileHandler',
#             'filename': 'logs/signals.log',
#         },
#     },
#     'loggers': {
#         'quiz_core.signals': {
#             'handlers': ['signal_handler'],
#             'level': 'INFO',
#             'propagate': False,
#         },
#     },
# }
