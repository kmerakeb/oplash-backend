#quiz_app/user_profiles/badges.py

import logging
from django.db.models import Count
from user_profiles.models import Badge, UserProfile
from quiz_core.websocket import send_ws_notification
from learning.models import LearningProgress, Topic, TopicLearningItem
from exam_management.models import ExamAttempt
from quiz_core.models import SubCategory, Category
from learning.utils import is_topic_completed
from django.contrib.auth import get_user_model
User = get_user_model()
# Configure logger

logger = logging.getLogger(__name__)



def _try_award_badge(profile, badge_name):
    """
    Helper to add a badge to the profile if not already present, and send notification.
    """
    badge = Badge.objects.filter(name=badge_name).first()
    if badge and badge not in profile.badges.all():
        profile.badges.add(badge)
        logger.info(f"🏅 Badge '{badge.name}' awarded to {profile.user.username}")
        send_ws_notification(
            user_id=profile.user.id,
            message=f"You earned the badge: {badge.name}",
            url=f"/badges/{badge.id}/",
            notification_type="badge",
            badge_name=badge.name,
            badge_image_url=badge.icon.url if badge.icon else "/static/images/default-badge.png"
        )

def award_badges(user, completed_topics=None):
    profile = user.userprofile
   
    earned_badges = profile.badges.all()
    all_badges = Badge.objects.exclude(id__in=earned_badges)

    if completed_topics is None:
        completed_topics = {t.id for t in Topic.objects.all() if is_topic_completed(user, t)}

    # Precompute completed subcategories once
    completed_subcategories = {
        sc for sc in SubCategory.objects.all()
        if all(is_topic_completed(user, t) for t in sc.topics.all())
    }

    for badge in all_badges:
        # 🎯 Specific topics badge
        if badge.specific_topics.exists():
            required_topic_ids = set(badge.specific_topics.values_list('id', flat=True))
            if required_topic_ids.issubset(completed_topics):
                _try_award_badge(profile, badge.name)
            continue  # Skip other rules

        # 🧩 Topic milestone badge
        if badge.min_topics_completed:
            if len(completed_topics) >= badge.min_topics_completed:
                _try_award_badge(profile, badge.name)

        # 📚 Subcategory milestone badge
        elif badge.min_subcategories_completed:
            if len(completed_subcategories) >= badge.min_subcategories_completed:
                _try_award_badge(profile, badge.name)

        # 🏁 Full category completion badge
        elif badge.category:
            all_category_topics = Topic.objects.filter(subcategory__category=badge.category)
            if all(is_topic_completed(user, t) for t in all_category_topics):
                _try_award_badge(profile, badge.name)

        # 📝 General exam badge
        elif badge.min_score_percent and badge.min_exams_required and not badge.specific_exam:
            high_score_count = ExamAttempt.objects.filter(
                user=user,
                score__gte=badge.min_score_percent
            ).count()
            if high_score_count >= badge.min_exams_required:
                _try_award_badge(profile, badge.name)

        # 🧪 Specific exam badge
        elif badge.specific_exam and badge.min_score_percent:
            passed = ExamAttempt.objects.filter(
                user=user,
                exam=badge.specific_exam,
                score__gte=badge.min_score_percent
            ).exists()
            if passed:
                _try_award_badge(profile, badge.name)

    profile.save()




def award_learning_badges(user):
    """
    Award badges related to learning progress, like first step, drag & drop mastery,
    and full topic completion.
    """
    profile = user.userprofile

    completed_items = LearningProgress.objects.filter(user=user, is_completed=True)
    total_completed = completed_items.count()

    # First learning item badge
    if total_completed >= 1:
        _try_award_badge(profile, "First Step!")

    # Drag & Drop Pro badge
    dragdrop_completed = completed_items.filter(learning_item__content_type='dragdrop').count()
    if dragdrop_completed >= 5:
        _try_award_badge(profile, "Drag & Drop Pro")

    # Topic Champion badge - all items in a topic completed
    for topic in Topic.objects.all():
        active_items_qs = topic.topiclearningitem_set.filter(learning_item__is_active=True)
        item_ids = active_items_qs.values_list('learning_item_id', flat=True)

        total_in_topic = item_ids.count()
        completed_in_topic = completed_items.filter(learning_item_id__in=item_ids).count()

        if total_in_topic and completed_in_topic == total_in_topic:
            _try_award_badge(profile, f"Topic Champion: {topic.name}")

    profile.save()






def award_badge_if_eligible(user, topic):
    """
    Award a badge for completing a specific topic if not already awarded.
    Creates the badge if it does not exist.
    Returns True if a badge was awarded, False otherwise.
    """
    badge_name = f"Completed: {topic.name}"
    profile = user.userprofile

    badge, created = Badge.objects.get_or_create(
        name=badge_name,
        defaults={'description': f"You completed the topic '{topic.name}'!"}
    )

    if badge not in profile.badges.all():
        profile.badges.add(badge)
        profile.save()
        logger.info(f"Awarded topic completion badge '{badge.name}' to {profile.user.username}")
        return True

    return False


from quiz_core.utils import notify_user
from quiz_core.websocket import send_ws_notification

def send_badge_popup(user, badge):
    notify_user(
        recipient=user,
        message=f"🎉 Congrats! You earned the badge: {badge.name}",
        url=f"/badges/{badge.id}/",
        notification_type="badge"
    )

    # Include badge image and name in WebSocket
    send_ws_notification(
        user_id=user.id,
        message=f"You earned the badge: {badge.name}",
        url=f"/badges/{badge.id}/",
        notification_type="badge",
        badge_name=badge.name,
        badge_image_url=badge.icon.url if badge.icon else "/static/images/default-badge.png"
    )
