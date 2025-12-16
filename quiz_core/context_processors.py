#quiz_core/context_processors.py

from django.contrib.auth import get_user_model
from django.db.models import Count, Q
User = get_user_model()
from .models import Thread

def sidebar_context(request):
    recent_threads = Thread.objects.order_by('-created_at')[:5]
    most_active_threads = Thread.objects.annotate(
        post_count=Count('posts', filter=Q(posts__is_deleted=False))
    ).order_by('-post_count')[:5]
    top_contributors = User.objects.annotate(
        post_count=Count('forum_posts', filter=Q(forum_posts__is_deleted=False))
    ).order_by('-post_count')[:5]

    return {
        'recent_threads': recent_threads,
        'most_active_threads': most_active_threads,
        'top_contributors': top_contributors,
    }


from .models import Notification
from django.contrib.auth import get_user_model
User = get_user_model()

def unread_notifications(request):
    if request.user.is_authenticated:
        qs = Notification.objects.filter(recipient=request.user).order_by('-created_at')
        notifications = qs[:5]  # This is fine as a separate assignment
        count = qs.filter(is_read=False).count()  # This is also valid
    else:
        notifications = []
        count = 0
    return {
        'unread_notifications_count': count,
        'latest_notifications': notifications,
    }

