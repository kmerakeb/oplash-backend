#ai_tutor/models.py
import uuid
from django.db import models
from django.conf import settings


class TutorSession(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tutor_sessions')
    topic = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Session on {self.topic} by {self.user.username}"



class TutorMessage(models.Model):
    ROLE_CHOICES = (
        ('user', 'User'),
        ('ai', 'AI'),
    )
    session = models.ForeignKey(TutorSession, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.role.upper()} - {self.created_at.strftime('%Y-%m-%d %H:%M:%S')}"


class TutorSummary(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    session = models.OneToOneField(TutorSession, on_delete=models.CASCADE, related_name='summary')
    content = models.TextField()
    generated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Summary for {self.session}"

class TutorQuiz(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    session = models.ForeignKey(TutorSession, on_delete=models.CASCADE, related_name="quizzes")
    generated_at = models.DateTimeField(auto_now_add=True)
    content = models.TextField(blank=True) 
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        
        return f"Quiz for {self.session.topic} on {self.generated_at.date()}"
    
    def get_average_score(self):
        attempts = self.attempts.all()
        if not attempts:
            return 0  # 🛠 Safe fallback
        total = sum(a.score for a in attempts if a.score is not None)
        return total / len(attempts) if attempts else 0  


class TutorQuizQuestion(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    quiz = models.ForeignKey(TutorQuiz, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    #correct_answer = models.CharField(max_length=20, choices=[(ch, ch) for ch in 'ABCD'])
    correct_answer = models.CharField(max_length=20)  # supports "A", "A,B", etc.
    is_multi_answer = models.BooleanField(default=False)
    explanation = models.TextField(blank=True)

    def __str__(self):
        return f"Q: {self.question_text[:150]}..."

class TutorQuizAttempt(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    quiz = models.ForeignKey(TutorQuiz, on_delete=models.CASCADE, related_name='attempts')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    score = models.FloatField(null=True, blank=True)
    # etc...


from django.db import models
from django.conf import settings

class NudgeInteraction(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    topic = models.CharField(max_length=255)
    nudge_type = models.CharField(max_length=50)
    clicked_count = models.PositiveIntegerField(default=0)
    last_clicked = models.DateTimeField(null=True, blank=True)
    impressions = models.PositiveIntegerField(default=0)
    class Meta:
        unique_together = ('user', 'topic', 'nudge_type')

    def __str__(self):
        return f"{self.user.username} - {self.nudge_type} on {self.topic} ({self.clicked_count} clicks)"
    



class UserLearningHistory(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    last_topic = models.CharField(max_length=255)
    #last_updated = models.DateTimeField(auto_now=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_quiz_time = models.DateTimeField(blank=True, null=True)
    last_tutor_time = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.last_topic}"