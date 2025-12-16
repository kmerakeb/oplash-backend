#learning/utils.py

from quiz_core.models import SubCategory
from.models import LearningProgress, Topic, LearningItem, TopicLearningItem

import logging
from quiz_core.models import SubCategory
from .models import LearningProgress, Topic, LearningItem, TopicLearningItem

logger = logging.getLogger(__name__)

def is_subcategory_unlocked(user, subcategory):
    # First subcategory in the category is always unlocked
    first_subcategory = subcategory.category.subcategories.order_by('order').first()
    if subcategory == first_subcategory:
        return True

    # Find previous subcategory
    previous_subcategories = subcategory.category.subcategories.filter(order__lt=subcategory.order).order_by('-order')
    if not previous_subcategories.exists():
        return True

    previous_subcategory = previous_subcategories.first()

    # Check if all topics in the previous subcategory are completed
    topics = previous_subcategory.topics.all()

    for topic in topics:
        all_items_count = topic.topiclearningitem_set.filter(
            learning_item__is_active=True
        ).count()

        completed_items_count = LearningProgress.objects.filter(
            user=user,
            learning_item__topiclearningitem__topic=topic,
            is_completed=True
        ).count()

        if all_items_count == 0 or completed_items_count < all_items_count:
            # Topic not fully completed -> subcategory locked
            return False

    return True



def is_learning_item_unlocked(user, item):
    # get the topic(s) for this item (assuming one)
    # or just pick the first one if multiple (should be one)
    topic_learning_item = TopicLearningItem.objects.filter(learning_item=item).first()
    if not topic_learning_item:
        return True  # no topic, unlock by default

    topic = topic_learning_item.topic

    # get all TopicLearningItems for that topic ordered by order
    items_in_topic = TopicLearningItem.objects.filter(topic=topic).order_by('order')

    # find this item's position
    item_order = topic_learning_item.order
    first_item = items_in_topic.first()
    if item == first_item.learning_item:
        return True

    prev_items = items_in_topic.filter(order__lt=item_order).order_by('-order')
    if not prev_items.exists():
        return True

    prev_item = prev_items.first().learning_item

    return LearningProgress.objects.filter(
        user=user,
        learning_item=prev_item,
        is_completed=True
    ).exists()


def is_topic_unlocked(user, topic):
    first_topic = topic.subcategory.topics.order_by('order').first()
    if topic == first_topic:
        print(f"Topic {topic} is the first topic, unlocked by default.")
        return True

    previous_topics = topic.subcategory.topics.filter(order__lt=topic.order).order_by('-order')
    if not previous_topics.exists():
        print(f"No previous topic for {topic}, unlocked by default.")
        return True

    previous_topic = previous_topics.first()

    all_items_count = previous_topic.topiclearningitem_set.filter(
        learning_item__is_active=True
    ).count()
    completed_items_count = LearningProgress.objects.filter(
        user=user,
        learning_item__topiclearningitem__topic=previous_topic,
        is_completed=True
    ).count()

    print(f"Checking topic unlock: {topic}")
    print(f"Previous topic: {previous_topic}, all items: {all_items_count}, completed: {completed_items_count}")

    unlocked = all_items_count > 0 and completed_items_count == all_items_count
    print(f"Unlocked? {unlocked}")
    return unlocked



def is_topic_completed(user, topic):
    total = topic.topiclearningitem_set.filter(learning_item__is_active=True).count()
    completed = LearningProgress.objects.filter(
        user=user,
        learning_item__topiclearningitem__topic=topic,
        is_completed=True
    ).count()
    return total > 0 and total == completed




def is_subcategory_unlocked(user, subcategory):
    """
    Return True if the subcategory should be unlocked for the user.
    """
    first_subcategory = subcategory.category.subcategories.order_by('order').first()
    if subcategory == first_subcategory:
        logger.debug("User %s: First subcategory '%s' unlocked by default.", user.username, subcategory)
        return True

    previous_subcategories = subcategory.category.subcategories.filter(order__lt=subcategory.order).order_by('-order')
    if not previous_subcategories.exists():
        return True

    previous_subcategory = previous_subcategories.first()
    topics = previous_subcategory.topics.all()

    for topic in topics:
        all_items_count = topic.topiclearningitem_set.filter(learning_item__is_active=True).count()
        completed_items_count = LearningProgress.objects.filter(
            user=user,
            learning_item__topiclearningitem__topic=topic,
            is_completed=True
        ).count()

        if all_items_count == 0 or completed_items_count < all_items_count:
            logger.debug("User %s: Subcategory '%s' is locked. Incomplete topic: '%s'.",
                         user.username, subcategory.name, topic.name)
            return False

    logger.debug("User %s: Subcategory '%s' is unlocked.", user.username, subcategory.name)
    return True


def is_learning_item_unlocked(user, item):
    """
    Return True if the learning item is unlocked for the user.
    """
    tli = TopicLearningItem.objects.filter(learning_item=item).first()
    if not tli:
        #logger.warning("Learning item '%s' has no associated topic.", item.name)
        return True

    topic = tli.topic
    items_in_topic = TopicLearningItem.objects.filter(topic=topic).order_by('order')
    item_order = tli.order

    if tli == items_in_topic.first():
        return True

    prev_items = items_in_topic.filter(order__lt=item_order).order_by('-order')
    if not prev_items.exists():
        return True

    prev_item = prev_items.first().learning_item
    completed = LearningProgress.objects.filter(user=user, learning_item=prev_item, is_completed=True).exists()

    # logger.debug("User %s: Learning item '%s' is %s.",
    #              user.username, item.name, "unlocked" if completed else "locked")

    return completed


def is_topic_unlocked(user, topic):
    """
    Return True if the topic should be unlocked for the user.
    """
    first_topic = topic.subcategory.topics.order_by('order').first()
    if topic == first_topic:
        logger.debug("User %s: First topic '%s' unlocked by default.", user.username, topic.name)
        return True

    previous_topics = topic.subcategory.topics.filter(order__lt=topic.order).order_by('-order')
    if not previous_topics.exists():
        return True

    previous_topic = previous_topics.first()
    all_items_count = previous_topic.topiclearningitem_set.filter(learning_item__is_active=True).count()
    completed_items_count = LearningProgress.objects.filter(
        user=user,
        learning_item__topiclearningitem__topic=previous_topic,
        is_completed=True
    ).count()

    unlocked = all_items_count > 0 and completed_items_count == all_items_count

    logger.debug("User %s: Topic '%s' is %s (previous topic: '%s', completed: %d/%d).",
                 user.username, topic.name, "unlocked" if unlocked else "locked",
                 previous_topic.name, completed_items_count, all_items_count)

    return unlocked


def is_topic_completed(user, topic):
    """
    Return True if the topic is completed (all learning items completed).
    """
    total = topic.topiclearningitem_set.filter(learning_item__is_active=True).count()
    completed = LearningProgress.objects.filter(
        user=user,
        learning_item__topiclearningitem__topic=topic,
        is_completed=True
    ).count()

    logger.debug("User %s: Topic '%s' completion: %d/%d items.",
                 user.username, topic.name, completed, total)

    return total > 0 and total == completed


# learning/utils.py
from django.utils.text import slugify
from .models import Topic, LearningItem

def generate_unique_slug(model_class, title):
    """Generate unique slug."""
    base_slug = slugify(title)
    slug = base_slug
    counter = 1
    
    while model_class.objects.filter(slug=slug).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1
    
    return slug

def is_topic_unlocked(user, topic):
    """Check if topic is unlocked for user."""
    # Implement unlock logic
    return topic.is_active and topic.is_published

def is_learning_item_unlocked(user, item):
    """Check if learning item is unlocked for user."""
    # Implement unlock logic
    return item.is_active and item.is_published


def get_script_expected_text(item, script_preference):
    if script_preference == 'tifinagh':
        return (item.tifinagh_text or '').strip().lower()
    elif script_preference == 'kabyle':
        return (item.kabyle_text or '').strip().lower()
    return (item.kabyle_text or item.tifinagh_text or '').strip().lower()