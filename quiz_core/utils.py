#quiz_app/quiz_core/utils.py

from ollama import Client
import json

client = Client(host='http://localhost:11434')

def generate_question_with_ollama(topic: str = "AWS") -> dict:
    prompt = f"""
    Generate ONE multiple-choice question about {topic}.
    Include options and mark the correct answer.
    Use the following JSON structure:
    {{
      "question_text": "...",
      "options": {{
        "A": "...",
        "B": "...",
        "C": "...",
        "D": "..."
      }},
      "correct_answer": "C",
      "explanation": "..."
    }}
    Only return valid JSON. Do NOT add comments or explanation outside the JSON.
    """
    response = client.chat(model='mistral', messages=[{'role': 'user', 'content': prompt}])
    data = response['message']['content'].strip()

    try:
        return json.loads(data)
    except json.JSONDecodeError:
        raise ValueError(f"Failed to parse JSON: {data}")


#notifications/utils.py

# notifications/utils.py
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
import re
from django.contrib.auth import get_user_model

User = get_user_model()

def notify_user(recipient, message, url=None):
    from .models import Notification

    notification = Notification.objects.create(
        recipient=recipient,
        message=message,
        url=url
    )

    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        f"user_{recipient.id}",
        {
            "type": "send_notification",
            "message": message,
            "url": url,
        }
    )

    return notification



def notify_mentions(post):
    pattern = r'@(\w+)'  # matches @username
    mentioned_usernames = re.findall(pattern, post.content)

    for username in set(mentioned_usernames):
        try:
            user = User.objects.get(username=username)
            if user != post.author:
                notify_user(
                    recipient=user,
                    message=f"You were mentioned in a post by {post.author.username}.",
                    url=post.thread.get_absolute_url()
                )
        except User.DoesNotExist:
            continue

# quiz_core/utils.py
"""
Quiz Core Utilities
==================
Helper functions for quiz_core (integrated app with forum and notifications)
"""


def get_default_category():
    """
    Get or create a default forum category for threads without a category.
    
    Since forum is now integrated into quiz_core, ForumCategory is in .models
    
    Returns:
        ForumCategory: The default "General Discussion" category
    """
    # Import here to avoid circular import issues
    from .models import ForumCategory
    
    category, created = ForumCategory.objects.get_or_create(
        slug='general-discussion',
        defaults={
            'name': 'General Discussion',
            'description': 'General topics and discussions'
        }
    )
    
    if created:
        print(f"✅ Created default forum category: {category.name}")
    
    return category


def get_or_create_forum_category(name, description=''):
    """
    Get or create a forum category by name.
    
    Args:
        name: Name of the category
        description: Optional description
        
    Returns:
        tuple: (ForumCategory, created)
    """
    from .models import ForumCategory
    from django.utils.text import slugify
    
    slug = slugify(name)
    category, created = ForumCategory.objects.get_or_create(
        slug=slug,
        defaults={
            'name': name,
            'description': description
        }
    )
    
    return category, created


def create_notification(recipient, message, **kwargs):
    """
    Helper to create a notification.
    
    Args:
        recipient: User to receive notification
        message: Notification message
        **kwargs: Additional fields (type, url, actor, etc.)
    
    Returns:
        Notification instance
    """
    from .models import Notification
    
    return Notification.objects.create(
        recipient=recipient,
        message=message,
        **kwargs
    )


def get_user_thread_count(user):
    """
    Get the number of threads created by a user.
    
    Args:
        user: User instance
        
    Returns:
        int: Number of threads created
    """
    from .models import Thread
    return Thread.objects.filter(creator=user).count()


def get_user_post_count(user):
    """
    Get the number of posts made by a user.
    
    Args:
        user: User instance
        
    Returns:
        int: Number of posts made
    """
    from .models import Post
    return Post.objects.filter(author=user, is_deleted=False).count()


def can_user_edit_post(user, post):
    """
    Check if a user can edit a post.
    
    Args:
        user: User instance
        post: Post instance
        
    Returns:
        bool: True if user can edit the post
    """
    return post.author == user or user.is_staff


def can_user_delete_post(user, post):
    """
    Check if a user can delete a post.
    
    Args:
        user: User instance
        post: Post instance
        
    Returns:
        bool: True if user can delete the post
    """
    return (
        post.author == user or 
        post.thread.creator == user or 
        user.is_staff
    )


def can_user_close_thread(user, thread):
    """
    Check if a user can close a thread.
    
    Args:
        user: User instance
        thread: Thread instance
        
    Returns:
        bool: True if user can close the thread
    """
    return thread.creator == user or user.is_staff


def notify_thread_subscribers(thread, new_post):
    """
    Notify all thread subscribers about a new post.
    
    Args:
        thread: Thread instance
        new_post: Post instance that was just created
    """
    from .models import ThreadSubscription, Notification
    
    # Get all subscribers except the post author
    subscriptions = ThreadSubscription.objects.filter(
        thread=thread
    ).exclude(user=new_post.author).select_related('user')
    
    # Create notifications
    for subscription in subscriptions:
        Notification.objects.create(
            recipient=subscription.user,
            actor=new_post.author,
            message=f"New post in '{thread.title}' by {new_post.author.username}",
            url=thread.get_absolute_url(),
            type='new_post'
        )


def get_unread_notification_count(user):
    """
    Get count of unread notifications for a user.
    
    Args:
        user: User instance
        
    Returns:
        int: Count of unread notifications
    """
    from .models import Notification
    return Notification.objects.filter(
        recipient=user,
        is_read=False
    ).count()


def mark_all_notifications_read(user):
    """
    Mark all notifications as read for a user.
    
    Args:
        user: User instance
        
    Returns:
        int: Number of notifications marked as read
    """
    from .models import Notification
    return Notification.objects.filter(
        recipient=user,
        is_read=False
    ).update(is_read=True)