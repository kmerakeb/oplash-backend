#ai_tutor/utils.py
from django.utils.timezone import now
from .models import UserLearningHistory
from datetime import timedelta
from django.utils.timezone import now
from .models import TutorSession, TutorQuiz
#from ai_recommender.semantic_recommender import find_related_topics  # Optional


def save_user_recent_topic(user, topic):
    from .models import TutorSession
    session = TutorSession.objects.filter(user=user, topic=topic).last()
    if session:
        # Add logic to persist this topic for recommendations
        from .models import UserLearningHistory
        UserLearningHistory.objects.update_or_create(
            user=user,
            defaults={'last_topic': topic, 'updated_at': now()}
        )


from django.urls import reverse
from django.utils.timezone import now

from .models import NudgeInteraction

def get_nudges_for_user(user):
    nudges = []
    sessions = TutorSession.objects.filter(user=user).order_by('-updated_at')[:7]

    for session in sessions:
        days_ago = (now() - session.updated_at).days

        # Resume Nudge
        if days_ago >= 3:
            nudges.append({
                "type": "resume",
                "priority": 2,
                "topic": session.topic,
                "icon": "🕒",
                "message": f"🕒 You haven’t reviewed <strong>{session.topic}</strong> in <strong>{days_ago}</strong> days. Last updated: {session.updated_at.strftime('%Y-%m-%d')}",
                "action_url": reverse("ai_tutor:tutor_chat", args=[session.uuid]),
                "action_label": "Resume Session"
            })

        # Quiz Prompt
        if hasattr(session, "summary") and not session.quizzes.exists():
            nudges.append({
                "type": "quiz_prompt",
                "priority": 3,
                "topic": session.topic,
                "icon": "🧠",
                "message": f"🧠 You’ve summarized <strong>{session.topic}</strong> — ready to test your knowledge?",
                "action_url": reverse("ai_tutor:generate_quiz", args=[session.uuid]),
                "action_label": "Generate Quiz"
            })

        # Low Score
        for quiz in session.quizzes.all():
            score = quiz.get_average_score()
            if score is not None and score < 70:
                nudges.append({
                    "type": "review_low_score",
                    "priority": 1,
                    "topic": session.topic,
                    "icon": "⚠️",
                    "message": f"⚠️ You scored <strong>{int(score)}%</strong> on <strong>{session.topic}</strong>. Last updated: {session.updated_at.strftime('%Y-%m-%d')}. Let's review!",
                    "action_url": reverse("ai_tutor:tutor_chat", args=[session.uuid]),
                    "action_label": "Review Session"
                })

    # Enrich with interaction count & sort
    for n in nudges:
        interaction = NudgeInteraction.objects.filter(
            user=user, topic=n['topic'], nudge_type=n['type']
        ).first()

        if interaction:
            n["clicked_count"] = interaction.clicked_count
            n["last_clicked"] = interaction.last_clicked
            n["icon"] += " ✅" if interaction.clicked_count > 0 else ""
        else:
            n["clicked_count"] = 0
            n["last_clicked"] = None

    # Sort by priority (1=highest), then clicked count ascending
    nudges.sort(key=lambda n: (n['priority'], n['clicked_count']))
    return nudges




from .models import TutorSession

def get_recent_tutor_topics(user, limit=5):
    sessions = TutorSession.objects.filter(user=user).order_by('-updated_at')[:limit]
    return [session.topic for session in sessions]


def get_user_recent_topics(user, limit=5):
    from exam_management.models import ExamAttempt
    attempts = ExamAttempt.objects.filter(user=user).order_by('-completed_at')[:limit]
    return [attempt.exam.name for attempt in attempts]



def normalize_correct_answers(item):
    raw = item.get("correct_answers") or item.get("correct_answer") or ""

    if isinstance(raw, list):
        return [ans.strip().upper() for ans in raw if ans and ans.strip().upper() in {"A", "B", "C", "D"}]

    if isinstance(raw, str):
        # Handle cases like: "C, D", "['A', 'B']", "Correct answers: B and D"
        raw = raw.replace("[", "").replace("]", "").replace("'", "").replace('"', '')
        raw = raw.replace("Correct answers:", "").replace("Correct Answers:", "")
        parts = [p.strip().upper() for p in raw.split(",") + raw.split("and") if p.strip()]
        return [ans for ans in parts if ans in {"A", "B", "C", "D"}]

    return []
