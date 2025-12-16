# ai_tutor/serializers.py - COMPLETE VERSION
"""
Complete AI Tutor Serializers
Includes all necessary serializers with ChromaDB and Ollama support
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    TutorSession, TutorMessage, TutorSummary, TutorQuiz,
    TutorQuizQuestion, TutorQuizAttempt, NudgeInteraction, UserLearningHistory
)
from resources.models import Article
from exam_management.models import Exam

User = get_user_model()


# ==================== MESSAGES ====================

class TutorMessageSerializer(serializers.ModelSerializer):
    """Serializer for individual tutor messages."""
    
    class Meta:
        model = TutorMessage
        fields = ['id', 'session', 'role', 'content', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate_role(self, value):
        """Ensure role is valid."""
        if value not in ['user', 'ai']:
            raise serializers.ValidationError("Role must be either 'user' or 'ai'")
        return value


class TutorMessageCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating messages (simplified)."""
    
    class Meta:
        model = TutorMessage
        fields = ['role', 'content']
    
    def validate_content(self, value):
        """Ensure content is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("Message content cannot be empty.")
        return value.strip()


# ==================== SUMMARIES ====================

class TutorSummarySerializer(serializers.ModelSerializer):
    """Serializer for session summaries."""
    session_topic = serializers.CharField(source='session.topic', read_only=True)
    
    class Meta:
        model = TutorSummary
        fields = ['uuid', 'session', 'session_topic', 'content', 'generated_at']
        read_only_fields = ['uuid', 'generated_at']


# ==================== QUIZZES ====================

class TutorQuizQuestionSerializer(serializers.ModelSerializer):
    """Serializer for quiz questions with validation."""
    
    class Meta:
        model = TutorQuizQuestion
        fields = [
            'uuid', 'quiz', 'question_text', 'option_a', 'option_b',
            'option_c', 'option_d', 'correct_answer', 'is_multi_answer', 'explanation'
        ]
        read_only_fields = ['uuid']

    def validate_correct_answer(self, value):
        """Validate correct answer format."""
        valid_options = {'A', 'B', 'C', 'D'}
        answers = [a.strip() for a in value.split(',')]
        
        for ans in answers:
            if ans not in valid_options:
                raise serializers.ValidationError(
                    f"Invalid answer option: {ans}. Must be A, B, C, or D."
                )
        return value

    def validate(self, data):
        """Cross-field validation."""
        if data.get('is_multi_answer') and ',' not in data.get('correct_answer', ''):
            raise serializers.ValidationError({
                'correct_answer': 'Multi-answer questions must have comma-separated answers.'
            })
        return data


class TutorQuizAttemptSerializer(serializers.ModelSerializer):
    """Serializer for quiz attempts."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    quiz_topic = serializers.CharField(source='quiz.session.topic', read_only=True)
    quiz_uuid = serializers.UUIDField(source='quiz.uuid', read_only=True)
    
    class Meta:
        model = TutorQuizAttempt
        fields = [
            'uuid', 'quiz', 'quiz_uuid', 'user', 'user_name', 
            'quiz_topic', 'score'
        ]
        read_only_fields = ['uuid', 'user_name', 'quiz_topic', 'quiz_uuid']


class TutorQuizSerializer(serializers.ModelSerializer):
    """Serializer for quizzes with nested questions and statistics."""
    questions = TutorQuizQuestionSerializer(many=True, read_only=True)
    attempts = TutorQuizAttemptSerializer(many=True, read_only=True)
    average_score = serializers.SerializerMethodField()
    total_attempts = serializers.SerializerMethodField()
    session_topic = serializers.CharField(source='session.topic', read_only=True)
    session_uuid = serializers.UUIDField(source='session.uuid', read_only=True)
    questions_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TutorQuiz
        fields = [
            'uuid', 'session', 'session_uuid', 'session_topic', 
            'generated_at', 'content', 'created_at',
            'questions', 'questions_count', 'attempts', 
            'average_score', 'total_attempts'
        ]
        read_only_fields = ['uuid', 'generated_at', 'created_at']

    def get_average_score(self, obj):
        """Calculate average score from attempts."""
        return obj.get_average_score()

    def get_total_attempts(self, obj):
        """Get total number of attempts."""
        return obj.attempts.count()
    
    def get_questions_count(self, obj):
        """Get number of questions."""
        return obj.questions.count()


class TutorQuizMinimalSerializer(serializers.ModelSerializer):
    """Minimal quiz serializer for lists."""
    session_topic = serializers.CharField(source='session.topic', read_only=True)
    questions_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TutorQuiz
        fields = [
            'uuid', 'session_topic', 'generated_at', 'questions_count'
        ]
    
    def get_questions_count(self, obj):
        return obj.questions.count()


class TutorQuizCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating quizzes with nested questions."""
    questions = TutorQuizQuestionSerializer(many=True, required=False)
    
    class Meta:
        model = TutorQuiz
        fields = ['session', 'content', 'questions']

    def create(self, validated_data):
        """Create quiz with nested questions."""
        questions_data = validated_data.pop('questions', [])
        quiz = TutorQuiz.objects.create(**validated_data)
        
        for question_data in questions_data:
            TutorQuizQuestion.objects.create(quiz=quiz, **question_data)
        
        return quiz


# ==================== SESSIONS ====================

class TutorSessionListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for session lists."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    message_count = serializers.SerializerMethodField()
    has_summary = serializers.SerializerMethodField()
    has_quiz = serializers.SerializerMethodField()
    quizzes_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    
    class Meta:
        model = TutorSession
        fields = [
            'uuid', 'user', 'user_name', 'topic', 
            'created_at', 'updated_at',
            'message_count', 'has_summary', 'has_quiz',
            'quizzes_count', 'last_message'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_message_count(self, obj):
        """Count messages in session."""
        return obj.messages.count()

    def get_has_summary(self, obj):
        """Check if session has a summary."""
        return hasattr(obj, 'summary')

    def get_has_quiz(self, obj):
        """Check if session has quizzes."""
        return obj.quizzes.exists()
    
    def get_quizzes_count(self, obj):
        """Count quizzes in session."""
        return obj.quizzes.count()
    
    def get_last_message(self, obj):
        """Get last message preview."""
        last_msg = obj.messages.last()
        if last_msg:
            return {
                'role': last_msg.role,
                'content': last_msg.content[:100] + '...' if len(last_msg.content) > 100 else last_msg.content,
                'created_at': last_msg.created_at
            }
        return None


class TutorSessionDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for individual sessions with all relationships."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    messages = TutorMessageSerializer(many=True, read_only=True)
    summary = TutorSummarySerializer(read_only=True)
    quizzes = TutorQuizMinimalSerializer(many=True, read_only=True)
    message_count = serializers.SerializerMethodField()
    
    class Meta:
        model = TutorSession
        fields = [
            'uuid', 'user', 'user_name', 'topic', 
            'created_at', 'updated_at',
            'messages', 'summary', 'quizzes', 'message_count'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_message_count(self, obj):
        """Count messages in session."""
        return obj.messages.count()


class TutorSessionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new tutor sessions."""
    
    class Meta:
        model = TutorSession
        fields = ['topic', 'user']

    def validate_topic(self, value):
        """Ensure topic is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("Topic cannot be empty.")
        return value.strip()

    def create(self, validated_data):
        """Create session with proper user assignment."""
        return super().create(validated_data)


# ==================== NUDGES & HISTORY ====================

class NudgeInteractionSerializer(serializers.ModelSerializer):
    """Serializer for tracking nudge interactions."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    click_through_rate = serializers.SerializerMethodField()
    
    class Meta:
        model = NudgeInteraction
        fields = [
            'uuid', 'user', 'user_name', 'topic', 'nudge_type',
            'clicked_count', 'last_clicked', 'impressions', 'click_through_rate'
        ]
        read_only_fields = ['uuid', 'user_name']

    def get_click_through_rate(self, obj):
        """Calculate click-through rate."""
        if obj.impressions == 0:
            return 0.0
        return round((obj.clicked_count / obj.impressions) * 100, 2)


class UserLearningHistorySerializer(serializers.ModelSerializer):
    """Serializer for user learning history tracking."""
    user_name = serializers.CharField(source='user.username', read_only=True)
    days_since_quiz = serializers.SerializerMethodField()
    days_since_tutor = serializers.SerializerMethodField()
    
    class Meta:
        model = UserLearningHistory
        fields = [
            'user', 'user_name', 'last_topic', 'updated_at',
            'last_quiz_time', 'last_tutor_time', 
            'days_since_quiz', 'days_since_tutor'
        ]
        read_only_fields = ['user_name', 'updated_at']

    def get_days_since_quiz(self, obj):
        """Calculate days since last quiz."""
        if not obj.last_quiz_time:
            return None
        from django.utils import timezone
        delta = timezone.now() - obj.last_quiz_time
        return delta.days

    def get_days_since_tutor(self, obj):
        """Calculate days since last tutor session."""
        if not obj.last_tutor_time:
            return None
        from django.utils import timezone
        delta = timezone.now() - obj.last_tutor_time
        return delta.days


# ==================== RECOMMENDATIONS ====================

class ArticleRecommendationSerializer(serializers.ModelSerializer):
    """Serializer for article recommendations."""
    explanation = serializers.CharField(read_only=True)
    similarity_score = serializers.FloatField(read_only=True)
    
    class Meta:
        model = Article
        fields = [
            'id', 'title', 'slug', 'content_preview', 
            'created_at', 'explanation', 'similarity_score'
        ]


class ExamRecommendationSerializer(serializers.Serializer):
    """Serializer for exam recommendations."""
    exam_id = serializers.IntegerField()
    exam_title = serializers.CharField()
    exam_slug = serializers.CharField()
    explanation = serializers.CharField()
    similarity_score = serializers.FloatField()
    questions_count = serializers.IntegerField()


class RecommendationsResponseSerializer(serializers.Serializer):
    """Combined recommendations response."""
    articles = ArticleRecommendationSerializer(many=True)
    exams = ExamRecommendationSerializer(many=True)
    recent_topics = serializers.ListField(child=serializers.CharField())


# ==================== STREAMING RESPONSE ====================

class ChatStreamEventSerializer(serializers.Serializer):
    """Serializer for SSE streaming events."""
    type = serializers.ChoiceField(choices=['token', 'done', 'error'])
    content = serializers.CharField(required=False, allow_blank=True)
    full_response = serializers.CharField(required=False)
    error = serializers.CharField(required=False)


# ==================== AI GENERATION REQUESTS ====================

class ChatMessageRequestSerializer(serializers.Serializer):
    """Request serializer for chat messages."""
    session_uuid = serializers.UUIDField()
    message = serializers.CharField(min_length=1, max_length=5000)
    
    def validate_message(self, value):
        """Ensure message is not just whitespace."""
        if not value.strip():
            raise serializers.ValidationError("Message cannot be empty or just whitespace.")
        return value.strip()


class SummaryGenerateRequestSerializer(serializers.Serializer):
    """Request serializer for summary generation."""
    session_uuid = serializers.UUIDField()


class QuizGenerateRequestSerializer(serializers.Serializer):
    """Request serializer for quiz generation."""
    session_uuid = serializers.UUIDField()
    quiz_type = serializers.ChoiceField(
        choices=['multiple_choice', 'true_false', 'mixed'],
        default='multiple_choice'
    )
    num_questions = serializers.IntegerField(min_value=1, max_value=10, default=5)


class QuizSaveRequestSerializer(serializers.Serializer):
    """Request serializer for saving quiz to library."""
    quiz_uuid = serializers.UUIDField()
    title = serializers.CharField(max_length=255, required=False)
    category_id = serializers.IntegerField(required=False)
    subcategory_id = serializers.IntegerField(required=False)


# ==================== STATISTICS ====================

class SessionStatisticsSerializer(serializers.Serializer):
    """Session-level statistics."""
    total_messages = serializers.IntegerField()
    user_messages = serializers.IntegerField()
    ai_messages = serializers.IntegerField()
    has_summary = serializers.BooleanField()
    total_quizzes = serializers.IntegerField()
    total_quiz_attempts = serializers.IntegerField()
    average_quiz_score = serializers.FloatField()
    session_duration_minutes = serializers.FloatField()


class UserStatisticsSerializer(serializers.Serializer):
    """User-level statistics."""
    total_sessions = serializers.IntegerField()
    total_messages = serializers.IntegerField()
    total_quizzes = serializers.IntegerField()
    total_quiz_attempts = serializers.IntegerField()
    average_quiz_score = serializers.FloatField()
    topics_studied = serializers.IntegerField()
    sessions_with_summary = serializers.IntegerField()
    sessions_with_quiz = serializers.IntegerField()
    total_questions_generated = serializers.IntegerField()


# ==================== AUDIO ====================

class AudioTranscriptionRequestSerializer(serializers.Serializer):
    """Request serializer for audio transcription."""
    audio_file = serializers.FileField()
    language = serializers.ChoiceField(
        choices=['en', 'fr', 'ar'],
        default='en'
    )


class AudioTranscriptionResponseSerializer(serializers.Serializer):
    """Response serializer for audio transcription."""
    transcription = serializers.CharField()
    language = serializers.CharField()


class TTSRequestSerializer(serializers.Serializer):
    """Request serializer for text-to-speech."""
    text = serializers.CharField(min_length=1, max_length=1000)
    language = serializers.ChoiceField(
        choices=['en', 'fr'],
        default='en'
    )
    
    def validate_text(self, value):
        """Ensure text is not just whitespace."""
        if not value.strip():
            raise serializers.ValidationError("Text cannot be empty.")
        return value.strip()