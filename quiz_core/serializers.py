# quiz_core/serializers_complete.py
"""
Complete Quiz Core Serializers - Enterprise Edition
Comprehensive serializers for all models with validation and relationships
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone

from quiz_core.models import (
    Tag, Category, SubCategory, Question, Choice,
    MultipleChoiceQuestion, TrueFalseQuestion, EssayQuestion,
    ImageSelectQuestion, OrderingQuestion, ImageLabelQuestion,
    MatchingQuestion, ForumCategory, Thread, Post,
    ThreadSubscription, PostEditHistory, Notification
)

from quiz_core.models import (
    QuestionAnalytics, CategoryAnalytics, AnswerPattern,
    QuestionVersion, QuestionCollaboration, QuestionReview,
    ReviewComment, QuestionFeedback, QuestionDifficulty,
    QuestionPool, QuestionPoolMembership, QuestionAccessLog,
    BulkImportLog
)


User = get_user_model()


# ==================== TAGS & CATEGORIES ====================

class TagSerializer(serializers.ModelSerializer):
    """Serializer for tags."""
    
    class Meta:
        model = Tag
        fields = ['id', 'name']


class SubCategorySerializer(serializers.ModelSerializer):
    """Serializer for subcategories."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    
    class Meta:
        model = SubCategory
        fields = ['id', 'name', 'category', 'category_name', 'order']
        read_only_fields = ['id']
        ref_name = "QuizCoreSubCategory"


class CategorySerializer(serializers.ModelSerializer):
    """Serializer for categories with subcategories."""
    subcategories = SubCategorySerializer(many=True, read_only=True)
    questions_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'subcategories', 'questions_count']
        read_only_fields = ['id']
        ref_name = "QuizCoreCategory"
    
    def get_questions_count(self, obj):
        """Count questions in category."""
        return Question.objects.filter(category=obj).count()


class CategoryMinimalSerializer(serializers.ModelSerializer):
    """Minimal category serializer for lists."""
    
    class Meta:
        model = Category
        fields = ['id', 'name']


# ==================== CHOICES ====================

class ChoiceSerializer(serializers.ModelSerializer):
    """Serializer for question choices."""
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Choice
        fields = [
            'id', 'question', 'text', 'image', 'image_url',
            'is_correct', 'order'
        ]
        read_only_fields = ['id']
        extra_kwargs = {
            'is_correct': {'write_only': True}  # Don't expose correct answers
        }
    
    def get_image_url(self, obj):
        """Get full URL for choice image."""
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None


class ChoiceWithAnswerSerializer(ChoiceSerializer):
    """Choice serializer that includes correct answer (for reviews)."""
    
    class Meta(ChoiceSerializer.Meta):
        extra_kwargs = {}  # Remove write_only from is_correct


# ==================== QUESTIONS ====================

class QuestionListSerializer(serializers.ModelSerializer):
    """Lightweight question serializer for lists."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    subcategory_name = serializers.CharField(source='subcategory.name', read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Question
        fields = [
            'id', 'text', 'type', 'type_display',
            'category', 'category_name', 'subcategory', 'subcategory_name',
            'tags', 'image', 'image_url', 'created_at'
        ]
    
    def get_image_url(self, obj):
        """Get full URL for question image."""
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None


class QuestionDetailSerializer(serializers.ModelSerializer):
    """Detailed question serializer with all relationships."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    subcategory_name = serializers.CharField(source='subcategory.name', read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    choices = ChoiceSerializer(many=True, read_only=True)
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    is_multi_select = serializers.SerializerMethodField()
    analytics = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Question
        fields = [
            'id', 'text', 'type', 'type_display', 'explanation',
            'image', 'image_url', 'category', 'category_name',
            'subcategory', 'subcategory_name', 'tags', 'choices',
            'is_multi_select', 'analytics', 'created_at'
        ]
    
    def get_is_multi_select(self, obj):
        """Check if question has multiple correct answers."""
        return obj.is_multi_select()
    
    def get_analytics(self, obj):
        """Get basic analytics."""
        try:
            analytics = obj.analytics
            return {
                'times_used': analytics.times_used,
                'success_rate': analytics.success_rate,
                'difficulty_score': analytics.difficulty_score,
                'quality_score': analytics.quality_score
            }
        except QuestionAnalytics.DoesNotExist:
            return None
    
    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None


class QuestionCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating questions with choices."""
    choices = ChoiceWithAnswerSerializer(many=True, required=False)
    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        write_only=True
    )
    
    class Meta:
        model = Question
        fields = [
            'text', 'type', 'explanation', 'image',
            'category', 'subcategory', 'choices', 'tag_ids'
        ]
    
    def validate(self, data):
        """Validate question data."""
        question_type = data.get('type')
        choices = data.get('choices', [])
        
        # Validate choices based on question type
        if question_type == 'MC':  # Multiple Choice
            if len(choices) < 2:
                raise serializers.ValidationError({
                    'choices': 'Multiple choice questions need at least 2 choices.'
                })
            
            correct_choices = [c for c in choices if c.get('is_correct')]
            if not correct_choices:
                raise serializers.ValidationError({
                    'choices': 'At least one choice must be marked as correct.'
                })
        
        elif question_type == 'TF':  # True/False
            if len(choices) != 2:
                raise serializers.ValidationError({
                    'choices': 'True/False questions must have exactly 2 choices.'
                })
        
        return data
    
    def create(self, validated_data):
        """Create question with choices."""
        choices_data = validated_data.pop('choices', [])
        tag_ids = validated_data.pop('tag_ids', [])
        
        # Create question
        question = Question.objects.create(**validated_data)
        
        # Add tags
        if tag_ids:
            question.tags.set(Tag.objects.filter(id__in=tag_ids))
        
        # Create choices
        for choice_data in choices_data:
            Choice.objects.create(question=question, **choice_data)
        
        # Create analytics
        QuestionAnalytics.objects.create(question=question)
        
        return question


class QuestionUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating questions."""
    tag_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        write_only=True
    )
    
    class Meta:
        model = Question
        fields = [
            'text', 'type', 'explanation', 'image',
            'category', 'subcategory', 'tag_ids'
        ]
    
    def update(self, instance, validated_data):
        """Update question and track version."""
        tag_ids = validated_data.pop('tag_ids', None)
        
        # Create version before update
        QuestionVersion.objects.create(
            question=instance,
            version_number=instance.versions.count() + 1,
            question_data={
                'text': instance.text,
                'type': instance.type,
                'explanation': instance.explanation
            },
            choices_data=[{
                'text': c.text,
                'is_correct': c.is_correct,
                'order': c.order
            } for c in instance.choices.all()],
            changed_by=self.context.get('request').user if self.context.get('request') else None,
            change_type='updated'
        )
        
        # Update question
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update tags
        if tag_ids is not None:
            instance.tags.set(Tag.objects.filter(id__in=tag_ids))
        
        return instance


# ==================== ANALYTICS ====================

class QuestionAnalyticsSerializer(serializers.ModelSerializer):
    """Serializer for question analytics."""
    question_text = serializers.CharField(source='question.text', read_only=True)
    success_rate = serializers.FloatField(read_only=True)
    skip_rate = serializers.FloatField(read_only=True)
    
    class Meta:
        model = QuestionAnalytics
        fields = [
            'id', 'question', 'question_text',
            'times_used', 'times_answered', 'times_correct', 'times_skipped',
            'success_rate', 'skip_rate', 'difficulty_score', 'discrimination_index',
            'avg_time_seconds', 'median_time_seconds',
            'quality_score', 'clarity_score',
            'positive_feedback_count', 'negative_feedback_count',
            'reported_issues_count', 'last_calculated'
        ]
        read_only_fields = ['id', 'last_calculated']


class CategoryAnalyticsSerializer(serializers.ModelSerializer):
    """Serializer for category analytics."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    
    class Meta:
        model = CategoryAnalytics
        fields = [
            'id', 'category', 'category_name',
            'total_questions', 'total_attempts', 'avg_success_rate',
            'avg_difficulty', 'views_count', 'unique_users',
            'avg_quality_score', 'questions_need_review',
            'last_calculated'
        ]
        read_only_fields = ['id', 'last_calculated']


class AnswerPatternSerializer(serializers.ModelSerializer):
    """Serializer for answer patterns."""
    choice_text = serializers.CharField(source='choice.text', read_only=True)
    
    class Meta:
        model = AnswerPattern
        fields = [
            'id', 'question', 'choice', 'choice_text',
            'selection_count', 'percentage', 'is_distractor_effective',
            'pattern_notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


# ==================== VERSIONING ====================

class QuestionVersionSerializer(serializers.ModelSerializer):
    """Serializer for question versions."""
    changed_by_username = serializers.CharField(
        source='changed_by.username',
        read_only=True,
        allow_null=True
    )
    
    class Meta:
        model = QuestionVersion
        fields = [
            'id', 'question', 'version_number', 'question_data',
            'choices_data', 'changed_by', 'changed_by_username',
            'change_reason', 'change_type', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


# ==================== COLLABORATION ====================

class ReviewCommentSerializer(serializers.ModelSerializer):
    """Serializer for review comments."""
    commenter_username = serializers.CharField(
        source='commenter.username',
        read_only=True
    )
    
    class Meta:
        model = ReviewComment
        fields = [
            'id', 'review', 'commenter', 'commenter_username',
            'comment_text', 'is_resolved', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class QuestionReviewSerializer(serializers.ModelSerializer):
    """Serializer for question reviews."""
    reviewer_username = serializers.CharField(
        source='reviewer.username',
        read_only=True
    )
    comments = ReviewCommentSerializer(many=True, read_only=True)
    
    class Meta:
        model = QuestionReview
        fields = [
            'id', 'question', 'reviewer', 'reviewer_username',
            'review_status', 'review_notes', 'quality_rating',
            'clarity_rating', 'difficulty_rating', 'comments',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class QuestionCollaborationSerializer(serializers.ModelSerializer):
    """Serializer for question collaboration."""
    editor_username = serializers.CharField(
        source='editor.username',
        read_only=True
    )
    
    class Meta:
        model = QuestionCollaboration
        fields = [
            'id', 'question', 'editor', 'editor_username',
            'permission_level', 'can_edit', 'can_review', 'can_delete',
            'invited_at', 'accepted_at', 'is_active'
        ]
        read_only_fields = ['id', 'invited_at', 'accepted_at']


# ==================== FEEDBACK ====================

class QuestionFeedbackSerializer(serializers.ModelSerializer):
    """Serializer for question feedback."""
    user_username = serializers.CharField(
        source='user.username',
        read_only=True
    )
    resolved_by_username = serializers.CharField(
        source='resolved_by.username',
        read_only=True,
        allow_null=True
    )
    
    class Meta:
        model = QuestionFeedback
        fields = [
            'id', 'question', 'user', 'user_username',
            'feedback_type', 'feedback_text', 'is_resolved',
            'resolved_by', 'resolved_by_username', 'resolution_notes',
            'created_at', 'resolved_at'
        ]
        read_only_fields = ['id', 'created_at', 'resolved_at']


class QuestionDifficultySerializer(serializers.ModelSerializer):
    """Serializer for question difficulty."""
    calculated_level_display = serializers.CharField(
        source='get_calculated_level_display',
        read_only=True
    )
    
    class Meta:
        model = QuestionDifficulty
        fields = [
            'id', 'question', 'calculated_level', 'calculated_level_display',
            'confidence_score', 'complexity_score', 'cognitive_load',
            'prerequisite_knowledge', 'ai_analysis', 'analyzed_at',
            'created_at'
        ]
        read_only_fields = ['id', 'analyzed_at', 'created_at']

# ==================== QUESTION POOLS ====================

class QuestionPoolMembershipSerializer(serializers.ModelSerializer):
    """Serializer for pool membership."""
    question_text = serializers.CharField(source='question.text', read_only=True)
    added_by_username = serializers.CharField(
        source='added_by.username',
        read_only=True,
        allow_null=True
    )
    
    class Meta:
        model = QuestionPoolMembership
        fields = [
            'id', 'pool', 'question', 'question_text',
            'order', 'added_by', 'added_by_username', 'added_at'
        ]
        read_only_fields = ['id', 'added_at']


class QuestionPoolSerializer(serializers.ModelSerializer):
    """Serializer for question pools."""
    created_by_username = serializers.CharField(
        source='created_by.username',
        read_only=True
    )
    questions_count = serializers.SerializerMethodField()
    
    class Meta:
        model = QuestionPool
        fields = [
            'id', 'name', 'description', 'created_by', 'created_by_username',
            'is_public', 'is_active', 'total_questions', 'avg_difficulty',
            'questions_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'total_questions', 'avg_difficulty', 'created_at', 'updated_at']
    
    def get_questions_count(self, obj):
        """Get actual question count."""
        return obj.questions.count()


class QuestionPoolDetailSerializer(QuestionPoolSerializer):
    """Detailed pool serializer with questions."""
    memberships = QuestionPoolMembershipSerializer(
        source='questionpoolmembership_set',
        many=True,
        read_only=True
    )
    
    class Meta(QuestionPoolSerializer.Meta):
        fields = QuestionPoolSerializer.Meta.fields + ['memberships']


class AddQuestionsToPoolSerializer(serializers.Serializer):
    """Serializer for adding questions to pool."""
    question_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False
    )


class ReorderPoolQuestionsSerializer(serializers.Serializer):
    """Serializer for reordering pool questions."""
    question_order = serializers.ListField(
        child=serializers.DictField(
            child=serializers.CharField()
        ),
        allow_empty=False
    )

# ==================== ACCESS LOGS ====================

class QuestionAccessLogSerializer(serializers.ModelSerializer):
    """Serializer for access logs."""
    user_username = serializers.CharField(
        source='user.username',
        read_only=True,
        allow_null=True
    )
    action_display = serializers.CharField(
        source='get_action_display',
        read_only=True
    )
    
    class Meta:
        model = QuestionAccessLog
        fields = [
            'id', 'question', 'user', 'user_username',
            'action', 'action_display', 'ip_address',
            'user_agent', 'details', 'timestamp'
        ]
        read_only_fields = ['id', 'timestamp']

# ==================== IMPORT/EXPORT ====================

class BulkImportLogSerializer(serializers.ModelSerializer):
    """Serializer for bulk import logs."""
    uploaded_by_username = serializers.CharField(
        source='uploaded_by.username',
        read_only=True
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True
    )
    success_rate = serializers.SerializerMethodField()
    
    class Meta:
        model = BulkImportLog
        fields = [
            'id', 'uploaded_by', 'uploaded_by_username',
            'file_name', 'file_path', 'file_type',
            'status', 'status_display', 'total_rows',
            'successful_imports', 'failed_imports', 'success_rate',
            'error_log', 'import_summary',
            'started_at', 'completed_at'
        ]
        read_only_fields = [
            'id', 'status', 'total_rows', 'successful_imports',
            'failed_imports', 'error_log', 'import_summary',
            'started_at', 'completed_at'
        ]
    
    def get_success_rate(self, obj):
        """Calculate import success rate."""
        if obj.total_rows == 0:
            return 0.0
        return (obj.successful_imports / obj.total_rows) * 100

class BulkImportCreateSerializer(serializers.Serializer):
    """Serializer for creating bulk import."""
    file = serializers.FileField(required=True)
    file_type = serializers.ChoiceField(
        choices=['csv', 'json', 'xlsx', 'xml'],
        required=True
    )

class ExportQuestionsSerializer(serializers.Serializer):
    """Serializer for exporting questions."""
    question_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=True,
        required=False
    )
    category_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=True,
        required=False
    )
    format = serializers.ChoiceField(
        choices=['csv', 'json', 'xlsx', 'xml'],
        default='json'
    )
    include_analytics = serializers.BooleanField(default=False)
    include_choices = serializers.BooleanField(default=True)

# ==================== FORUM ====================

class ForumCategorySerializer(serializers.ModelSerializer):
    """Serializer for forum categories."""
    threads_count = serializers.SerializerMethodField()
    
    class Meta:
        model = ForumCategory
        fields = ['id', 'name', 'slug', 'description', 'threads_count']
        read_only_fields = ['id', 'slug']
    
    def get_threads_count(self, obj):
        """Count threads in category."""
        return obj.threads.count()

class PostEditHistorySerializer(serializers.ModelSerializer):
    """Serializer for post edit history."""
    edited_by_username = serializers.CharField(
        source='edited_by.username',
        read_only=True,
        allow_null=True
    )
    
    class Meta:
        model = PostEditHistory
        fields = [
            'id', 'post', 'content_before',
            'edited_at', 'edited_by', 'edited_by_username'
        ]
        read_only_fields = ['id', 'edited_at']

class PostSerializer(serializers.ModelSerializer):
    """Serializer for forum posts."""
    author_username = serializers.CharField(source='author.username', read_only=True)
    likes_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    edit_history = PostEditHistorySerializer(many=True, read_only=True)
    
    class Meta:
        model = Post
        fields = [
            'id', 'thread', 'author', 'author_username',
            'content', 'created_at', 'edited_at', 'is_deleted',
            'likes_count', 'is_liked', 'edit_history'
        ]
        read_only_fields = ['id', 'created_at', 'edited_at', 'is_deleted']
    
    def get_likes_count(self, obj):
        """Count likes."""
        return obj.likes.count()
    
    def get_is_liked(self, obj):
        """Check if current user liked."""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.likes.filter(id=request.user.id).exists()
        return False

class ThreadListSerializer(serializers.ModelSerializer):
    """Lightweight thread serializer for lists."""
    creator_username = serializers.CharField(source='creator.username', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    posts_count = serializers.SerializerMethodField()
    is_subscribed = serializers.SerializerMethodField()
    
    class Meta:
        model = Thread
        fields = [
            'id', 'title', 'slug', 'creator', 'creator_username',
            'category', 'category_name', 'status', 'is_pinned',
            'posts_count', 'is_subscribed',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at']
    
    def get_posts_count(self, obj):
        """Count posts."""
        return obj.posts.count()
    
    def get_is_subscribed(self, obj):
        """Check if user is subscribed."""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.subscriptions.filter(user=request.user).exists()
        return False

class ThreadDetailSerializer(serializers.ModelSerializer):
    """Detailed thread serializer with posts."""
    creator_username = serializers.CharField(source='creator.username', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    posts = PostSerializer(many=True, read_only=True)
    is_subscribed = serializers.SerializerMethodField()
    subscribers_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Thread
        fields = [
            'id', 'title', 'slug', 'creator', 'creator_username',
            'category', 'category_name', 'status', 'is_pinned',
            'posts', 'is_subscribed', 'subscribers_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at']
    
    def get_is_subscribed(self, obj):
        """Check if user is subscribed."""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.subscriptions.filter(user=request.user).exists()
        return False
    
    def get_subscribers_count(self, obj):
        """Count subscribers."""
        return obj.subscriptions.count()

class ThreadCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating threads."""
    
    class Meta:
        model = Thread
        fields = ['title', 'category', 'status']
    
    def validate_title(self, value):
        """Ensure title is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("Title cannot be empty.")
        return value.strip()


class PostCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating posts."""
    
    class Meta:
        model = Post
        fields = ['thread', 'content']
    
    def validate_content(self, value):
        """Ensure content is not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("Content cannot be empty.")
        return value

class ThreadSubscriptionSerializer(serializers.ModelSerializer):
    """Serializer for thread subscriptions."""
    user_username = serializers.CharField(source='user.username', read_only=True)
    thread_title = serializers.CharField(source='thread.title', read_only=True)
    
    class Meta:
        model = ThreadSubscription
        fields = [
            'id', 'user', 'user_username',
            'thread', 'thread_title', 'subscribed_at'
        ]
        read_only_fields = ['id', 'subscribed_at']

# =================== NOTIFICATIONS ====================

class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for notifications."""
    recipient_username = serializers.CharField(
        source='recipient.username',
        read_only=True
    )
    actor_username = serializers.CharField(
        source='actor.username',
        read_only=True,
        allow_null=True
    )
    type_display = serializers.CharField(
        source='get_type_display',
        read_only=True
    )
    
    class Meta:
        model = Notification
        fields = [
            'id', 'notification_type', 'type', 'type_display',
            'recipient', 'recipient_username',
            'actor', 'actor_username',
            'message', 'url', 'is_read', 'delivered_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'delivered_at', 'created_at', 'updated_at'
        ]

class NotificationListSerializer(serializers.ModelSerializer):
    """Minimal notification serializer for lists."""
    actor_username = serializers.CharField(
        source='actor.username',
        read_only=True,
        allow_null=True
    )
    
    class Meta:
        model = Notification
        fields = [
            'id', 'type', 'actor_username',
            'message', 'is_read', 'created_at'
        ]

class MarkNotificationsReadSerializer(serializers.Serializer):
    """Serializer for marking notifications as read."""
    notification_ids = serializers.ListField(
        child=serializers.IntegerField(),
        allow_empty=True,
        required=False
    )
    mark_all = serializers.BooleanField(default=False)


# ==================== STATISTICS & REPORTS ====================

class QuestionStatsSerializer(serializers.Serializer):
    """Serializer for question statistics."""
    total_questions = serializers.IntegerField()
    by_type = serializers.DictField()
    by_category = serializers.DictField()
    by_difficulty = serializers.DictField()
    avg_quality_score = serializers.FloatField()
    needs_review = serializers.IntegerField()


class AnalyticsSummarySerializer(serializers.Serializer):
    """Serializer for analytics summary."""
    total_questions = serializers.IntegerField()
    total_attempts = serializers.IntegerField()
    avg_success_rate = serializers.FloatField()
    popular_categories = serializers.ListField()
    difficult_questions = serializers.ListField()
    high_quality_questions = serializers.ListField()


class PerformanceTrendSerializer(serializers.Serializer):
    """Serializer for performance trends."""
    date = serializers.DateField()
    attempts = serializers.IntegerField()
    success_rate = serializers.FloatField()
    avg_time = serializers.FloatField()


class QualityReportSerializer(serializers.Serializer):
    """Serializer for quality reports."""
    high_quality = serializers.IntegerField()
    medium_quality = serializers.IntegerField()
    low_quality = serializers.IntegerField()
    needs_review = serializers.IntegerField()
    with_feedback = serializers.IntegerField()
    avg_quality_score = serializers.FloatField()


class DifficultyReportSerializer(serializers.Serializer):
    """Serializer for difficulty reports."""
    beginner = serializers.IntegerField()
    intermediate = serializers.IntegerField()
    advanced = serializers.IntegerField()
    expert = serializers.IntegerField()
    avg_difficulty = serializers.FloatField()

class QuestionCollaborationSerializer(serializers.ModelSerializer):
    """Serializer for question collaboration."""
    editor_username = serializers.CharField(
        source='editor.username',
        read_only=True
    )
    
    class Meta:
        model = QuestionCollaboration
        fields = [
            'id', 'question', 'editor', 'editor_username',
            'permission_level', 'can_edit', 'can_review', 'can_delete',
            'invited_at', 'accepted_at', 'is_active'
        ]
        read_only_fields = ['id', 'invited_at', 'accepted_at']