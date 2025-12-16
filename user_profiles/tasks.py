# user_profiles/tasks.py
"""
Celery Tasks for User Profiles
===============================
Asynchronous tasks for background processing
"""
# ============================================================
# user_profiles/tasks.py
# ============================================================
from celery import shared_task
from celery.utils.log import get_task_logger

logger = get_task_logger(__name__)
from celery import shared_task
from django.core.mail import send_mail, EmailMultiAlternatives
from django.conf import settings
from django.utils import timezone
from django.template.loader import render_to_string

from datetime import timedelta
import logging
import json
import os

# Import all metrics
from .metrics import (
    track_celery_task,
    emails_sent_total,
    celery_tasks_total,
    badges_awarded_total,
    user_activities_total,
    total_users,
    verified_users,
    active_users_total,
    update_active_users_metrics,
    update_user_count_metrics,
    collect_all_metrics
)

logger = logging.getLogger(__name__)



# ==================== EMAIL TASKS ====================

@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(Exception,),
    retry_backoff=True
)
@track_celery_task  # Metrics decorator
def send_verification_email(self, user_id, token):
    """Send email verification link with metrics."""
    
    try:
        user = User.objects.get(id=user_id)
        
        verification_link = f"{settings.FRONTEND_URL}/verify-email/{token}"
        
        context = {
            'user': user,
            'verification_link': verification_link,
            'site_name': getattr(settings, 'SITE_NAME', 'Quiz App'),
        }
        
        html_content = render_to_string(
            'user_profiles/emails/verify_email.html',
            context
        )
        text_content = render_to_string(
            'user_profiles/emails/verify_email.txt',
            context
        )
        
        email = EmailMultiAlternatives(
            subject=f'Verify your {settings.SITE_NAME} account',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        # Track successful email
        emails_sent_total.labels(
            email_type='verification',
            status='success'
        ).inc()
        
        logger.info(f"Verification email sent to {user.email}")
        
        # Track activity
        from .models import Activity
        Activity.objects.create(
            user=user,
            activity_type='profile',
            description='Verification email sent'
        )
        
        return {'success': True, 'email': user.email}
        
    except User.DoesNotExist:
        emails_sent_total.labels(
            email_type='verification',
            status='failure'
        ).inc()
        
        logger.error(f"User {user_id} not found for verification email")
        raise
    
    except Exception as e:
        emails_sent_total.labels(
            email_type='verification',
            status='failure'
        ).inc()
        
        logger.error(f"Failed to send verification email: {e}")
        raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))


@shared_task(bind=True, max_retries=3)
@track_celery_task  # Metrics decorator
def send_welcome_email(self, user_id):
    """Send welcome email with metrics."""
    
    try:
        user = User.objects.get(id=user_id)
        
        context = {
            'user': user,
            'dashboard_url': f"{settings.FRONTEND_URL}/dashboard",
            'site_name': getattr(settings, 'SITE_NAME', 'Quiz App'),
        }
        
        html_content = render_to_string(
            'user_profiles/emails/welcome.html',
            context
        )
        text_content = render_to_string(
            'user_profiles/emails/welcome.txt',
            context
        )
        
        email = EmailMultiAlternatives(
            subject=f'Welcome to {settings.SITE_NAME}!',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        # Track successful email
        emails_sent_total.labels(
            email_type='welcome',
            status='success'
        ).inc()
        
        logger.info(f"Welcome email sent to {user.email}")
        
    except Exception as e:
        emails_sent_total.labels(
            email_type='welcome',
            status='failure'
        ).inc()
        
        logger.error(f"Failed to send welcome email: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3)
@track_celery_task  # Metrics decorator
def send_password_changed_notification(self, user_id, ip_address):
    """Notify user when password is changed."""
    
    try:
        user = User.objects.get(id=user_id)
        
        context = {
            'user': user,
            'ip_address': ip_address,
            'timestamp': timezone.now(),
            'security_url': f"{settings.FRONTEND_URL}/security",
        }
        
        html_content = render_to_string(
            'user_profiles/emails/password_changed.html',
            context
        )
        text_content = render_to_string(
            'user_profiles/emails/password_changed.txt',
            context
        )
        
        email = EmailMultiAlternatives(
            subject='Your password was changed',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        # Track successful email
        emails_sent_total.labels(
            email_type='password_change',
            status='success'
        ).inc()
        
        logger.info(f"Password change notification sent to {user.email}")
        
    except Exception as e:
        emails_sent_total.labels(
            email_type='password_change',
            status='failure'
        ).inc()
        
        logger.error(f"Failed to send password change notification: {e}")
        raise self.retry(exc=e)


@shared_task(bind=True, max_retries=3)
@track_celery_task  # Metrics decorator
def send_suspicious_activity_alert(self, user_id, activity_details):
    """Alert user about suspicious activity."""
    
    try:
        user = User.objects.get(id=user_id)
        
        context = {
            'user': user,
            'activity': activity_details,
            'timestamp': timezone.now(),
            'security_url': f"{settings.FRONTEND_URL}/security",
        }
        
        html_content = render_to_string(
            'user_profiles/emails/suspicious_activity.html',
            context
        )
        text_content = render_to_string(
            'user_profiles/emails/suspicious_activity.txt',
            context
        )
        
        email = EmailMultiAlternatives(
            subject='⚠️ Suspicious activity detected on your account',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        # Track successful email
        emails_sent_total.labels(
            email_type='security_alert',
            status='success'
        ).inc()
        
        logger.warning(f"Suspicious activity alert sent to {user.email}")
        
    except Exception as e:
        emails_sent_total.labels(
            email_type='security_alert',
            status='failure'
        ).inc()
        
        logger.error(f"Failed to send suspicious activity alert: {e}")
        raise self.retry(exc=e)


@shared_task
@track_celery_task  # Metrics decorator
def send_badge_notification(user_id, badge_ids):
    """Notify user about new badges."""
    
    try:
        from .models import Badge, Notification
        
        user = User.objects.get(id=user_id)
        badges = Badge.objects.filter(id__in=badge_ids)
        
        for badge in badges:
            # Create in-app notification
            Notification.objects.create(
                user=user,
                type=Notification.Type.BADGE,
                title='🏆 New Badge Earned!',
                message=f'You earned the "{badge.name}" badge!',
                action_url='/badges',
                action_text='View Badges'
            )
            
            # Track badge award
            badges_awarded_total.labels(
                badge_type=badge.badge_type
            ).inc()
        
        # Send email notification
        if user.userprofile.email_notifications:
            context = {
                'user': user,
                'badges': badges,
                'badges_url': f"{settings.FRONTEND_URL}/badges",
            }
            
            html_content = render_to_string(
                'user_profiles/emails/badge_earned.html',
                context
            )
            
            email = EmailMultiAlternatives(
                subject=f'🏆 You earned {len(badges)} new badge(s)!',
                body=f'Congratulations! Visit {settings.FRONTEND_URL}/badges to see your badges.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[user.email]
            )
            email.attach_alternative(html_content, "text/html")
            email.send()
            
            emails_sent_total.labels(
                email_type='badge_earned',
                status='success'
            ).inc()
        
        logger.info(f"Badge notification sent to {user.email}")
        
    except Exception as e:
        emails_sent_total.labels(
            email_type='badge_earned',
            status='failure'
        ).inc()
        
        logger.error(f"Failed to send badge notification: {e}")
        raise


# ==================== MAINTENANCE TASKS ====================

@shared_task
@track_celery_task  # Metrics decorator
def cleanup_expired_sessions():
    """Clean up expired sessions daily."""
    
    try:
        from .models import UserSession
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        expired = UserSession.objects.filter(
            expires_at__lt=timezone.now()
        )
        count = expired.count()
        expired.delete()
        
        logger.info(f"Cleaned up {count} expired sessions")
        return {'deleted': count}
        
    except Exception as e:
        logger.error(f"Session cleanup failed: {e}")
        raise


@shared_task
@track_celery_task  # Metrics decorator
def cleanup_old_login_attempts():
    """Clean up old login attempts (keep last 30 days)."""
    
    try:
        from .models import LoginAttempt
        
        cutoff_date = timezone.now() - timedelta(days=30)
        old_attempts = LoginAttempt.objects.filter(
            timestamp__lt=cutoff_date
        )
        count = old_attempts.count()
        old_attempts.delete()
        
        logger.info(f"Cleaned up {count} old login attempts")
        return {'deleted': count}
        
    except Exception as e:
        logger.error(f"Login attempt cleanup failed: {e}")
        raise


@shared_task
@track_celery_task  # Metrics decorator
def cleanup_old_activities():
    """Clean up old activities (keep last 90 days)."""
    
    try:
        from .models import Activity
        
        cutoff_date = timezone.now() - timedelta(days=90)
        old_activities = Activity.objects.filter(
            created_at__lt=cutoff_date
        )
        count = old_activities.count()
        old_activities.delete()
        
        logger.info(f"Cleaned up {count} old activities")
        return {'deleted': count}
        
    except Exception as e:
        logger.error(f"Activity cleanup failed: {e}")
        raise


@shared_task
@track_celery_task  # Metrics decorator
def cleanup_expired_verification_tokens():
    """Clean up expired verification tokens."""
    
    try:
        from .models import UserVerification
        
        expired = UserVerification.objects.filter(
            expires_at__lt=timezone.now(),
            is_verified=False
        )
        count = expired.count()
        expired.delete()
        
        logger.info(f"Cleaned up {count} expired verification tokens")
        return {'deleted': count}
        
    except Exception as e:
        logger.error(f"Verification token cleanup failed: {e}")
        raise


# ==================== GAMIFICATION TASKS ====================

@shared_task
@track_celery_task  # Metrics decorator
def calculate_user_streaks():
    """Update user streaks daily at midnight."""
    
    try:
        from .models import UserLevel
        
        levels = UserLevel.objects.all()
        updated = 0
        
        for level in levels:
            level.update_streak()
            updated += 1
        
        logger.info(f"Updated {updated} user streaks")
        return {'updated': updated}
        
    except Exception as e:
        logger.error(f"Streak calculation failed: {e}")
        raise


@shared_task
@track_celery_task  # Metrics decorator
def award_automatic_badges():
    """Check and award badges hourly."""
    
    try:
        from .utils import check_and_award_badges
        
        users = User.objects.filter(is_active=True)
        
        total_awarded = 0
        for user in users:
            badges = check_and_award_badges(user)
            total_awarded += len(badges)
            
            # Send notification for new badges
            if badges:
                send_badge_notification.delay(user.id, [b.id for b in badges])
                
                # Track each badge award
                for badge in badges:
                    badges_awarded_total.labels(
                        badge_type=badge.badge_type
                    ).inc()
                    
                    user_activities_total.labels(
                        activity_type='badge_earned'
                    ).inc()
        
        logger.info(f"Awarded {total_awarded} badges")
        return {'awarded': total_awarded}
        
    except Exception as e:
        logger.error(f"Badge awarding failed: {e}")
        raise


# ==================== DATA EXPORT TASKS ====================

@shared_task(bind=True)
@track_celery_task  # Metrics decorator
def process_data_export(self, export_request_id):
    """Process GDPR data export requests."""
    
    try:
        from .models import DataExportRequest
        from .utils import export_user_data_extended, create_data_export_file
        
        export_request = DataExportRequest.objects.get(id=export_request_id)
        
        # Update status
        export_request.status = DataExportRequest.Status.PROCESSING
        export_request.save()
        
        # Export data
        logger.info(f"Exporting data for user {export_request.user.username}")
        data = export_user_data_extended(export_request.user)
        
        # Create file
        filepath = create_data_export_file(export_request.user, data)
        
        # Update request
        export_request.status = DataExportRequest.Status.COMPLETED
        export_request.file_path = filepath
        export_request.file_size = os.path.getsize(filepath)
        export_request.completed_at = timezone.now()
        export_request.expires_at = timezone.now() + timedelta(days=7)
        export_request.save()
        
        # Notify user
        send_data_export_ready_notification.delay(export_request.user.id, export_request.id)
        
        # Track activity
        user_activities_total.labels(
            activity_type='data_export'
        ).inc()
        
        logger.info(f"Data export completed for user {export_request.user.username}")
        
        return {'success': True, 'file_size': export_request.file_size}
        
    except Exception as e:
        logger.error(f"Data export failed: {e}")
        
        export_request.status = DataExportRequest.Status.FAILED
        export_request.save()
        
        raise


@shared_task
@track_celery_task  # Metrics decorator
def send_data_export_ready_notification(user_id, export_request_id):
    """Notify user when data export is ready."""
    
    try:
        user = User.objects.get(id=user_id)
        
        download_url = f"{settings.FRONTEND_URL}/privacy/download/{export_request_id}"
        
        context = {
            'user': user,
            'download_url': download_url,
            'expires_in_days': 7,
        }
        
        html_content = render_to_string(
            'user_profiles/emails/data_export_ready.html',
            context
        )
        text_content = render_to_string(
            'user_profiles/emails/data_export_ready.txt',
            context
        )
        
        email = EmailMultiAlternatives(
            subject='Your data export is ready',
            body=text_content,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email]
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        emails_sent_total.labels(
            email_type='data_export',
            status='success'
        ).inc()
        
        logger.info(f"Data export notification sent to {user.email}")
        
    except Exception as e:
        emails_sent_total.labels(
            email_type='data_export',
            status='failure'
        ).inc()
        
        logger.error(f"Failed to send data export notification: {e}")
        raise


@shared_task
@track_celery_task  # Metrics decorator
def cleanup_expired_data_exports():
    """Delete expired data export files."""
    
    try:
        from .models import DataExportRequest
        
        expired = DataExportRequest.objects.filter(
            status=DataExportRequest.Status.COMPLETED,
            expires_at__lt=timezone.now()
        )
        
        count = 0
        for export_request in expired:
            # Delete file
            if export_request.file_path and os.path.exists(export_request.file_path):
                os.remove(export_request.file_path)
                count += 1
            
            # Delete record
            export_request.delete()
        
        logger.info(f"Cleaned up {count} expired data exports")
        return {'deleted': count}
        
    except Exception as e:
        logger.error(f"Data export cleanup failed: {e}")
        raise


# ==================== ANALYTICS TASKS ====================

@shared_task
@track_celery_task  # Metrics decorator
def generate_daily_user_stats():
    """Generate daily user statistics."""
    
    try:
        from .models import UserProfile, Activity
        
        today = timezone.now().date()
        
        stats = {
            'date': today.isoformat(),
            'total_users': User.objects.count(),
            'active_users': User.objects.filter(is_active=True).count(),
            'new_users_today': User.objects.filter(
                date_joined__date=today
            ).count(),
            'verified_emails': UserProfile.objects.filter(
                email_verified=True
            ).count(),
            'total_activities_today': Activity.objects.filter(
                created_at__date=today
            ).count(),
        }
        
        # Update metrics
        total_users.set(stats['total_users'])
        verified_users.set(stats['verified_emails'])
        
        logger.info(f"Daily stats: {json.dumps(stats)}")
        
        return stats
        
    except Exception as e:
        logger.error(f"Daily stats generation failed: {e}")
        raise


@shared_task
@track_celery_task  # Metrics decorator
def collect_metrics_task():
    """Periodic metrics collection task."""
    
    try:
        # Collect all metrics
        collect_all_metrics()
        
        # Also update specific metrics
        update_active_users_metrics()
        update_user_count_metrics()
        
        logger.info("Metrics collected successfully")
        
    except Exception as e:
        logger.error(f"Metrics collection failed: {e}")
        raise


@shared_task
@track_celery_task  # Metrics decorator
def send_admin_digest():
    """Send daily digest to admins."""
    
    try:
        stats = generate_daily_user_stats()
        
        admins = User.objects.filter(is_staff=True, is_active=True)
        admin_emails = [admin.email for admin in admins]
        
        if not admin_emails:
            return
        
        context = {
            'stats': stats,
            'date': timezone.now().date(),
        }
        
        html_content = render_to_string(
            'user_profiles/emails/admin_digest.html',
            context
        )
        
        email = EmailMultiAlternatives(
            subject=f'Daily Admin Digest - {timezone.now().date()}',
            body=json.dumps(stats, indent=2),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=admin_emails
        )
        email.attach_alternative(html_content, "text/html")
        email.send()
        
        emails_sent_total.labels(
            email_type='admin_digest',
            status='success'
        ).inc()
        
        logger.info(f"Admin digest sent to {len(admin_emails)} admins")
        
    except Exception as e:
        emails_sent_total.labels(
            email_type='admin_digest',
            status='failure'
        ).inc()
        
        logger.error(f"Admin digest failed: {e}")
        raise


# ==================== MONITORING TASKS ====================

@shared_task
@track_celery_task  # Metrics decorator
def check_system_health():
    """Check system health and alert if issues."""
    
    try:
        from django.db import connection
        from django.core.cache import cache
        
        health_status = {
            'timestamp': timezone.now().isoformat(),
            'database': False,
            'cache': False,
            'celery': True,  # If this runs, Celery is working
        }
        
        # Check database
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            health_status['database'] = True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
        
        # Check cache
        try:
            cache.set('health_check', 'ok', 60)
            if cache.get('health_check') == 'ok':
                health_status['cache'] = True
        except Exception as e:
            logger.error(f"Cache health check failed: {e}")
        
        # Alert if any component is down
        if not all(health_status.values()):
            logger.critical(f"System health check failed: {json.dumps(health_status)}")
        
        return health_status
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise






@shared_task(name='user_profiles.tasks.update_user_statistics')
def update_user_statistics():
    """
    Update user statistics hourly.
    """
    from user_profiles.models import CustomUser
    from learning.models import UserProgress
    from django.db.models import Count, Avg
    
    updated_count = 0
    
    for user in CustomUser.objects.filter(is_active=True):
        try:
            progress = UserProgress.objects.filter(user=user).aggregate(
                total=Count('id'),
                avg_progress=Avg('progress_percentage'),
                completed=Count('id', filter=models.Q(progress_percentage=100))
            )
            
            # Update user stats (if you have these fields)
            # user.total_items = progress['total']
            # user.avg_progress = progress['avg_progress']
            # user.save()
            
            updated_count += 1
        except Exception as e:
            logger.error(f"Error updating stats for user {user.id}: {e}")
    
    logger.info(f"Updated statistics for {updated_count} users")
    return {'updated': updated_count}


@shared_task(name='user_profiles.tasks.cleanup_expired_sessions')
def cleanup_expired_sessions():
    """
    Clean up expired sessions daily.
    """
    from django.contrib.sessions.models import Session
    from django.utils import timezone
    
    expired = Session.objects.filter(expire_date__lt=timezone.now())
    count = expired.count()
    expired.delete()
    
    logger.info(f"Cleaned up {count} expired sessions")
    return {'deleted': count}


@shared_task(
    bind=True,
    name='user_profiles.tasks.send_email_notification',
    max_retries=3
)
def send_email_notification(self, user_id, subject, message, email_type='general'):
    """
    Send email notification to user.
    """
    try:
        from django.core.mail import send_mail
        from django.conf import settings
        from user_profiles.models import CustomUser
        
        user = CustomUser.objects.get(id=user_id)
        
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=False,
        )
        
        logger.info(f"Sent {email_type} email to user {user_id}")
        return {'status': 'sent', 'user_id': str(user_id)}
        
    except Exception as exc:
        logger.error(f"Error sending email to user {user_id}: {exc}")
        raise self.retry(exc=exc)


@shared_task(name='user_profiles.tasks.process_email_queue')
def process_email_queue():
    """
    Process queued emails (if you have an email queue).
    """
    # Implement your email queue processing logic here
    logger.info("Processing email queue")
    return {'processed': 0}


@shared_task(name='user_profiles.tasks.backup_user_data')
def backup_user_data():
    """
    Weekly backup of user data.
    """
    # Implement your backup logic here
    logger.info("Starting user data backup")
    return {'status': 'completed'}
