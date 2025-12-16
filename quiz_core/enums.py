#quiz_app/quiz_core/enums.py
from enum import Enum

class NotificationType(Enum):
    THREAD_REPLY = ("thread_reply", "Thread Reply")
    ARTICLE_SHARED = ("article_shared", "Article Shared")
    EXAM_SHARED = ("exam_shared", "Exam Shared")
    MENTION = ("mention", "Mention")
    SYSTEM = ("system", "System")
    BADGE_EARNED = ("badge_earned", "Badge Earned")
    COMMENT_REPLY = ("comment_reply", "Comment Reply")
    FOLLOWED = ("followed", "Followed")
    GENERAL = ("general", "General")

    def __init__(self, value, label):
        self._value_ = value  # real enum value
        self.label = label    # human-friendly label

    @classmethod
    def choices(cls):
        return [(item.value, item.label) for item in cls]
