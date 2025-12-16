from quiz_core.signals import notify
from django.contrib.auth import get_user_model

User = get_user_model()

def send_notification(
    recipient: User,
    actor: User,
    verb: str,
    target=None,
    action_object=None,
    description: str = None
):
    """
    Wrapper to send a notification.

    :param recipient: User receiving the notification
    :param actor: User triggering the notification
    :param verb: Action verb (e.g., "shared a quiz with you")
    :param target: The object being affected (e.g., quiz, article)
    :param action_object: Optional secondary object
    :param description: Optional message or detail
    """
    notify.send(
        actor,
        recipient=recipient,
        verb=verb,
        target=target,
        action_object=action_object,
        description=description
    )
