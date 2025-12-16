# ai_tutor/api_views.py

from rest_framework import viewsets, views, status, filters
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django_filters.rest_framework import DjangoFilterBackend

from django.shortcuts import get_object_or_404
from django.db.models import Count, Avg, Q, Prefetch
from django.utils import timezone
from django.http import StreamingHttpResponse, JsonResponse, HttpResponse
from django.conf import settings

from ai_tutor.models import (
    TutorSession, TutorMessage, TutorSummary, TutorQuiz,
    TutorQuizQuestion, TutorQuizAttempt, NudgeInteraction, 
    UserLearningHistory
)

from ai_tutor.serializers import (
    TutorSessionListSerializer, TutorSessionDetailSerializer, 
    TutorSessionCreateSerializer,
    TutorMessageSerializer, TutorMessageCreateSerializer,
    TutorSummarySerializer, TutorQuizSerializer,
    TutorQuizMinimalSerializer, TutorQuizQuestionSerializer, 
    TutorQuizAttemptSerializer, TutorQuizCreateSerializer,
    NudgeInteractionSerializer, UserLearningHistorySerializer,
    ChatMessageRequestSerializer, SummaryGenerateRequestSerializer,
    QuizGenerateRequestSerializer, QuizSaveRequestSerializer,
    SessionStatisticsSerializer, UserStatisticsSerializer,
    AudioTranscriptionRequestSerializer, AudioTranscriptionResponseSerializer,
    TTSRequestSerializer, RecommendationsResponseSerializer
)

from ai_tutor.permissions import IsOwnerOrReadOnly, IsSessionOwner
from ai_tutor.chroma_setup import get_chroma_client, get_or_create_collection
from exam_management.models import Exam, ExamQuestion
from quiz_core.models import Question, Choice, Category, SubCategory
from resources.models import Article

import logging
import json
import tempfile
import os

logger = logging.getLogger(__name__)


# ==================== OLLAMA CLIENT ====================

def get_ollama_client():
    """Get Ollama client instance."""
    from ollama import Client
    return Client(host='http://localhost:11434')


def try_models_with_fallback(prompt, model_list=['llama3', 'mistral', 'gemma']):
    """
    Try multiple Ollama models in order until one succeeds.
    Returns parsed JSON response.
    """
    client = get_ollama_client()
    
    for model in model_list:
        try:
            logger.info(f"Trying model: {model}")
            response = client.chat(
                model=model,
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            content = response['message']['content'].strip()
            
            # Try to extract JSON from markdown code blocks
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0].strip()
            elif '```' in content:
                content = content.split('```')[1].split('```')[0].strip()
            
            return json.loads(content)
            
        except Exception as e:
            logger.warning(f"Model {model} failed: {e}")
            continue
    
    raise Exception("All models failed to generate response")


# ==================== UTILITY FUNCTIONS ====================

def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response format."""
    response_data = {
        'success': True,
        'message': message
    }
    if data is not None:
        response_data['data'] = data
    
    return Response(response_data, status=status_code)


def error_response(message="Error occurred", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response format."""
    response_data = {
        'success': False,
        'message': message
    }
    if errors:
        response_data['errors'] = errors
    
    return Response(response_data, status=status_code)


# ==================== SESSION MANAGEMENT ====================

class TutorSessionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing tutor sessions.
    
    Provides CRUD operations and custom actions.
    """
    permission_classes = [IsAuthenticated, IsSessionOwner]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['topic', 'created_at']
    search_fields = ['topic', 'messages__content']
    ordering_fields = ['created_at', 'updated_at']
    ordering = ['-updated_at']

    def get_queryset(self):
        """Filter sessions by current user with optimized queries."""
        return TutorSession.objects.filter(
            user=self.request.user
        ).select_related('user').prefetch_related(
            Prefetch('messages', queryset=TutorMessage.objects.order_by('created_at')),
            Prefetch('quizzes', queryset=TutorQuiz.objects.prefetch_related('questions')),
            'summary'
        )

    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        if self.action == 'list':
            return TutorSessionListSerializer
        elif self.action == 'create':
            return TutorSessionCreateSerializer
        return TutorSessionDetailSerializer

    def perform_create(self, serializer):
        """Assign current user to session."""
        serializer.save(user=self.request.user)
        
        # Update learning history
        UserLearningHistory.objects.update_or_create(
            user=self.request.user,
            defaults={
                'last_topic': serializer.validated_data['topic'],
                'last_tutor_time': timezone.now()
            }
        )

    @action(detail=True, methods=['get'])
    def statistics(self, request, pk=None):
        """Get session statistics."""
        session = self.get_object()
        
        stats = {
            'total_messages': session.messages.count(),
            'user_messages': session.messages.filter(role='user').count(),
            'ai_messages': session.messages.filter(role='ai').count(),
            'has_summary': hasattr(session, 'summary'),
            'total_quizzes': session.quizzes.count(),
            'total_quiz_attempts': TutorQuizAttempt.objects.filter(
                quiz__session=session
            ).count(),
            'average_quiz_score': TutorQuizAttempt.objects.filter(
                quiz__session=session
            ).aggregate(avg_score=Avg('score'))['avg_score'] or 0,
            'session_duration_minutes': (
                timezone.now() - session.created_at
            ).total_seconds() / 60,
        }
        
        serializer = SessionStatisticsSerializer(stats)
        return success_response(serializer.data)

    @action(detail=False, methods=['get'])
    def my_statistics(self, request):
        """Get overall statistics for the current user."""
        user = request.user
        sessions = TutorSession.objects.filter(user=user)
        
        stats = {
            'total_sessions': sessions.count(),
            'total_messages': TutorMessage.objects.filter(session__user=user).count(),
            'total_quizzes': TutorQuiz.objects.filter(session__user=user).count(),
            'total_quiz_attempts': TutorQuizAttempt.objects.filter(user=user).count(),
            'average_quiz_score': TutorQuizAttempt.objects.filter(
                user=user
            ).aggregate(avg_score=Avg('score'))['avg_score'] or 0,
            'topics_studied': sessions.values('topic').distinct().count(),
            'sessions_with_summary': sessions.filter(summary__isnull=False).count(),
            'sessions_with_quiz': sessions.filter(quizzes__isnull=False).distinct().count(),
            'total_questions_generated': TutorQuizQuestion.objects.filter(
                quiz__session__user=user
            ).count(),
        }
        
        serializer = UserStatisticsSerializer(stats)
        return success_response(serializer.data)


class StartSessionAPIView(views.APIView):
    """
    POST /api/v1/ai-tutor/sessions/start/
    
    Start a new tutoring session.
    This replaces start_session() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Create new session."""
        
        topic = request.data.get('topic')
        
        if not topic or not topic.strip():
            return error_response("Topic is required")
        
        # Create session
        session = TutorSession.objects.create(
            user=request.user,
            topic=topic.strip()
        )
        
        # Update learning history
        UserLearningHistory.objects.update_or_create(
            user=request.user,
            defaults={
                'last_topic': topic.strip(),
                'last_tutor_time': timezone.now()
            }
        )
        
        serializer = TutorSessionDetailSerializer(session, context={'request': request})
        
        return success_response(
            serializer.data,
            "Session started successfully",
            status_code=status.HTTP_201_CREATED
        )


class DeleteSessionAPIView(views.APIView):
    """
    DELETE /api/v1/ai-tutor/sessions/<uuid>/
    
    Delete a tutoring session.
    This replaces delete_session() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, uuid):
        """Delete session."""
        
        session = get_object_or_404(
            TutorSession,
            uuid=uuid,
            user=request.user
        )
        
        session.delete()
        
        return success_response(
            None,
            "Session deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )


# ==================== AI CHAT WITH STREAMING ====================

class AIRespondStreamingAPIView(views.APIView):
    """
    POST /api/v1/ai-tutor/respond/stream/
    
    Stream AI responses using Server-Sent Events (SSE).
    This replaces ai_respond_api() template view with streaming support.
    
    Uses Ollama with fallback models: llama3 → mistral → gemma
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Stream AI response."""
        
        # Validate request
        serializer = ChatMessageRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "Invalid request",
                errors=serializer.errors
            )
        
        session_uuid = serializer.validated_data['session_uuid']
        message_text = serializer.validated_data['message']
        
        # Get session
        session = get_object_or_404(
            TutorSession,
            uuid=session_uuid,
            user=request.user
        )
        
        # Save user message
        TutorMessage.objects.create(
            session=session,
            role='user',
            content=message_text
        )
        
        # Get conversation history
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in session.messages.all()
        ]
        
        # Try to get context from ChromaDB
        try:
            context = self._get_context_from_chromadb(message_text, session.topic)
            if context:
                # Add context to system message
                system_msg = {
                    "role": "system",
                    "content": f"You are a helpful Tamazight language tutor. Here is some relevant context:\n\n{context}"
                }
                history = [system_msg] + history
        except Exception as e:
            logger.warning(f"ChromaDB context retrieval failed: {e}")
        
        # Define SSE event generator
        def event_stream():
            client = get_ollama_client()
            models = ['llama3', 'mistral', 'gemma']
            
            for model in models:
                try:
                    logger.info(f"Trying model: {model}")
                    
                    response = client.chat(
                        model=model,
                        messages=history,
                        stream=True
                    )
                    
                    full_response = ""
                    
                    for chunk in response:
                        content = chunk['message']['content']
                        full_response += content
                        
                        # Send token event
                        yield f"data: {json.dumps({'type': 'token', 'content': content})}\n\n"
                    
                    # Save AI message
                    TutorMessage.objects.create(
                        session=session,
                        role='ai',
                        content=full_response
                    )
                    
                    # Update session timestamp
                    session.updated_at = timezone.now()
                    session.save()
                    
                    # Send done event
                    yield f"data: {json.dumps({'type': 'done', 'full_response': full_response})}\n\n"
                    
                    return  # Success, exit
                    
                except Exception as e:
                    logger.error(f"Model {model} failed: {e}")
                    if model == models[-1]:  # Last model
                        # Send error event
                        yield f"data: {json.dumps({'type': 'error', 'error': 'All models failed'})}\n\n"
                    else:
                        continue  # Try next model
        
        # Return streaming response
        response = StreamingHttpResponse(
            event_stream(),
            content_type='text/event-stream'
        )
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        
        return response
    
    def _get_context_from_chromadb(self, query, topic, max_results=3):
        """Get relevant context from ChromaDB."""
        try:
            from ai_tutor.chroma_setup import embedding_fn
            
            client = get_chroma_client()
            collection = get_or_create_collection(client, "learning_content")
            
            # Search for relevant documents
            results = collection.query(
                query_texts=[query],
                n_results=max_results
            )
            
            if results and results['documents']:
                # Combine documents into context
                context_parts = []
                for doc_list in results['documents']:
                    for doc in doc_list:
                        context_parts.append(doc)
                
                return "\n\n".join(context_parts)
            
            return None
            
        except Exception as e:
            logger.error(f"ChromaDB query failed: {e}")
            return None


class AIRespondAPIView(views.APIView):
    """
    POST /api/v1/ai-tutor/respond/
    
    Non-streaming AI response (for simple requests).
    This is the original ai_respond_api() without streaming.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Get AI response."""
        
        # Validate request
        serializer = ChatMessageRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return error_response(
                "Invalid request",
                errors=serializer.errors
            )
        
        session_uuid = serializer.validated_data['session_uuid']
        message_text = serializer.validated_data['message']
        
        # Get session
        session = get_object_or_404(
            TutorSession,
            uuid=session_uuid,
            user=request.user
        )
        
        # Save user message
        TutorMessage.objects.create(
            session=session,
            role='user',
            content=message_text
        )
        
        # Get conversation history
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in session.messages.all()
        ]
        
        # Try models with fallback
        try:
            client = get_ollama_client()
            models = ['llama3', 'mistral', 'gemma']
            
            for model in models:
                try:
                    response = client.chat(model=model, messages=history)
                    ai_reply = response['message']['content']
                    break
                except Exception as e:
                    logger.warning(f"Model {model} failed: {e}")
                    if model == models[-1]:
                        raise
                    continue
            
            # Save AI message
            TutorMessage.objects.create(
                session=session,
                role='ai',
                content=ai_reply
            )
            
            # Update session
            session.updated_at = timezone.now()
            session.save()
            
            return success_response({
                'reply': ai_reply,
                'session_uuid': str(session.uuid)
            })
            
        except Exception as e:
            logger.error(f"AI generation failed: {e}")
            return error_response(
                "AI failed to respond. Please try again.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# ==================== SUMMARY GENERATION ====================

class GenerateSummaryAPIView(views.APIView):
    """
    POST /api/v1/ai-tutor/sessions/<uuid>/summary/
    
    Generate AI summary of tutoring session using Ollama.
    This replaces generate_summary() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, uuid):
        """Generate session summary."""
        
        # Get session
        session = get_object_or_404(
            TutorSession,
            uuid=uuid,
            user=request.user
        )
        
        # Check if summary already exists
        if hasattr(session, 'summary'):
            return error_response(
                "Summary already exists for this session",
                status_code=status.HTTP_400_BAD_REQUEST
            )
        
        # Get messages
        messages = session.messages.order_by('created_at')
        
        if not messages.exists():
            return error_response("No messages to summarize")
        
        # Build conversation text
        conversation = "\n".join([
            f"{msg.role}: {msg.content}"
            for msg in messages
        ])
        
        # Create summary prompt
        prompt = f"""Summarize the following tutoring conversation in a concise, structured way. Include:
1. Main topics discussed
2. Key concepts explained
3. Questions asked by the student
4. Important points to remember

Conversation:
{conversation}

Summary:"""
        
        # Generate summary using Ollama
        try:
            client = get_ollama_client()
            models = ['llama3', 'mistral', 'gemma']
            
            for model in models:
                try:
                    response = client.chat(
                        model=model,
                        messages=[{'role': 'user', 'content': prompt}]
                    )
                    summary_content = response['message']['content']
                    break
                except Exception as e:
                    logger.warning(f"Model {model} failed: {e}")
                    if model == models[-1]:
                        raise
                    continue
            
            # Save summary
            summary = TutorSummary.objects.create(
                session=session,
                content=summary_content
            )
            
            serializer = TutorSummarySerializer(summary)
            
            return success_response(
                serializer.data,
                "Summary generated successfully",
                status_code=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            logger.error(f"Summary generation failed: {e}")
            return error_response(
                "Failed to generate summary. Please try again.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        


# ai_tutor/api_views_complete.py - PART 2
"""
Quiz Generation, Quiz Management, Audio Features
"""

from rest_framework import views, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser

from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from django.conf import settings

from ai_tutor.models import (
    TutorSession, TutorMessage, TutorQuiz,
    TutorQuizQuestion, TutorQuizAttempt, UserLearningHistory
)

from ai_tutor.serializers import (
    TutorQuizSerializer, TutorQuizQuestionSerializer,
    QuizGenerateRequestSerializer, QuizSaveRequestSerializer,
    AudioTranscriptionRequestSerializer, AudioTranscriptionResponseSerializer,
    TTSRequestSerializer
)

from exam_management.models import Exam, ExamQuestion
from quiz_core.models import Question, Choice, Category, SubCategory

import logging
import json
import tempfile
import os

logger = logging.getLogger(__name__)


# ==================== HELPER FUNCTIONS ====================

def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response."""
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response."""
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)


def get_ollama_client():
    """Get Ollama client."""
    from ollama import Client
    return Client(host='http://localhost:11434')


def try_models_with_fallback(prompt, model_list=['llama3', 'mistral', 'gemma']):
    """Try multiple models until one succeeds."""
    client = get_ollama_client()
    
    for model in model_list:
        try:
            logger.info(f"Trying model: {model}")
            response = client.chat(
                model=model,
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            content = response['message']['content'].strip()
            
            # Extract JSON
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0].strip()
            elif '```' in content:
                content = content.split('```')[1].split('```')[0].strip()
            
            return json.loads(content)
            
        except Exception as e:
            logger.warning(f"Model {model} failed: {e}")
            continue
    
    raise Exception("All models failed")


def select_model_and_prompt(quiz_type, conversation, num_questions=5):
    """
    Select appropriate model and generate prompt for quiz generation.
    This is the same logic from views.py but cleaned up.
    """
    
    base_conversation = f"\nSession:\n{conversation}"
    
    if quiz_type == "true_false":
        prompt = f"""
Based on the tutoring session below, generate {num_questions} true/false questions.

Return ONLY a JSON object with this structure:
{{
  "questions": [
    {{
      "question_text": "The question",
      "option_a": "True",
      "option_b": "False",
      "option_c": "",
      "option_d": "",
      "correct_answer": "A or B",
      "is_multi_answer": false,
      "explanation": "Why this answer is correct"
    }}
  ]
}}

{base_conversation}
"""
        model_list = ['llama3', 'mistral']
    
    elif quiz_type == "multiple_choice":
        prompt = f"""
Based on the tutoring session below, generate {num_questions} multiple choice questions with 4 options each.

Return ONLY a JSON object with this structure:
{{
  "questions": [
    {{
      "question_text": "The question",
      "option_a": "Option A",
      "option_b": "Option B",
      "option_c": "Option C",
      "option_d": "Option D",
      "correct_answer": "A or B or C or D",
      "is_multi_answer": false,
      "explanation": "Why this answer is correct"
    }}
  ]
}}

{base_conversation}
"""
        model_list = ['llama3', 'mistral', 'gemma']
    
    else:  # mixed
        prompt = f"""
Based on the tutoring session below, generate {num_questions} quiz questions. Mix of multiple choice and true/false.

Return ONLY a JSON object with this structure:
{{
  "questions": [
    {{
      "question_text": "The question",
      "option_a": "Option A",
      "option_b": "Option B",
      "option_c": "Option C (or empty for T/F)",
      "option_d": "Option D (or empty for T/F)",
      "correct_answer": "A or B or C or D",
      "is_multi_answer": false,
      "explanation": "Why this answer is correct"
    }}
  ]
}}

{base_conversation}
"""
        model_list = ['llama3', 'mistral']
    
    return prompt, model_list


# ==================== QUIZ GENERATION ====================

class GenerateQuizAPIView(views.APIView):
    """
    POST /api/v1/ai-tutor/sessions/<uuid>/generate-quiz/
    
    Generate quiz from session using Ollama AI.
    This replaces generate_quiz() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, uuid):
        """Generate quiz for session."""
        
        # Get session
        session = get_object_or_404(
            TutorSession,
            uuid=uuid,
            user=request.user
        )
        
        # Get parameters
        quiz_type = request.data.get('quiz_type', 'multiple_choice')
        num_questions = int(request.data.get('num_questions', 5))
        
        # Validate quiz type
        if quiz_type not in ['multiple_choice', 'true_false', 'mixed']:
            return error_response("Invalid quiz_type. Must be 'multiple_choice', 'true_false', or 'mixed'")
        
        # Validate num_questions
        if num_questions < 1 or num_questions > 10:
            return error_response("num_questions must be between 1 and 10")
        
        # Get conversation
        messages = session.messages.order_by('created_at')
        
        if not messages.exists():
            return error_response("No conversation to generate quiz from")
        
        conversation = "\n".join([
            f"{msg.role}: {msg.content}"
            for msg in messages
        ])
        
        # Select prompt and models
        prompt, model_list = select_model_and_prompt(
            quiz_type, 
            conversation,
            num_questions
        )
        
        # Generate quiz using Ollama
        try:
            logger.info(f"Generating {quiz_type} quiz with {num_questions} questions")
            
            quiz_data = try_models_with_fallback(prompt, model_list)
            
            # Create quiz
            quiz = TutorQuiz.objects.create(
                session=session,
                content=f"{quiz_type} quiz with {num_questions} questions"
            )
            
            # Create questions
            questions_created = 0
            if 'questions' in quiz_data:
                for q_data in quiz_data['questions']:
                    try:
                        # Normalize correct answer
                        correct_answer = q_data.get('correct_answer', 'A').strip().upper()
                        
                        # Check if multi-answer
                        is_multi = ',' in correct_answer
                        
                        # Create question
                        TutorQuizQuestion.objects.create(
                            quiz=quiz,
                            question_text=q_data.get('question_text', ''),
                            option_a=q_data.get('option_a', ''),
                            option_b=q_data.get('option_b', ''),
                            option_c=q_data.get('option_c', ''),
                            option_d=q_data.get('option_d', ''),
                            correct_answer=correct_answer,
                            is_multi_answer=is_multi,
                            explanation=q_data.get('explanation', '')
                        )
                        questions_created += 1
                        
                    except Exception as e:
                        logger.error(f"Error creating question: {e}")
                        continue
            
            if questions_created == 0:
                quiz.delete()
                return error_response("Failed to create quiz questions")
            
            # Update learning history
            UserLearningHistory.objects.update_or_create(
                user=request.user,
                defaults={
                    'last_topic': session.topic,
                    'last_quiz_time': timezone.now()
                }
            )
            
            # Return created quiz
            serializer = TutorQuizSerializer(quiz)
            
            return success_response(
                serializer.data,
                f"Quiz generated successfully with {questions_created} questions",
                status_code=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            logger.error(f"Quiz generation failed: {e}")
            return error_response(
                "Failed to generate quiz. Please try again.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# ==================== QUIZ MANAGEMENT ====================

class SaveQuizToLibraryAPIView(views.APIView):
    """
    POST /api/v1/ai-tutor/quizzes/<uuid>/save-to-library/
    
    Save tutor quiz to main quiz library (convert to Exam).
    This replaces save_quiz_to_library() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request, uuid):
        """Save quiz to library."""
        
        # Get quiz
        quiz = get_object_or_404(
            TutorQuiz,
            uuid=uuid,
            session__user=request.user
        )
        
        # Get parameters
        title = request.data.get('title', f"Quiz: {quiz.session.topic}")
        category_id = request.data.get('category_id')
        subcategory_id = request.data.get('subcategory_id')
        
        # Validate category
        category = None
        if category_id:
            try:
                category = Category.objects.get(id=category_id)
            except Category.DoesNotExist:
                return error_response("Category not found")
        
        # Validate subcategory
        subcategory = None
        if subcategory_id:
            try:
                subcategory = SubCategory.objects.get(id=subcategory_id)
            except SubCategory.DoesNotExist:
                return error_response("SubCategory not found")
        
        # Generate unique slug
        base_slug = slugify(title)
        slug = base_slug
        counter = 1
        while Exam.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        
        # Create Exam
        try:
            exam = Exam.objects.create(
                title=title,
                slug=slug,
                description=f"Generated from AI Tutor session: {quiz.session.topic}",
                category=category,
                subcategory=subcategory,
                created_by=request.user,
                time_limit_minutes=len(quiz.questions.all()) * 2,  # 2 min per question
                passing_score=70,
                is_published=False  # Draft by default
            )
            
            # Copy questions
            for tutor_q in quiz.questions.all():
                exam_q = ExamQuestion.objects.create(
                    exam=exam,
                    question_text=tutor_q.question_text,
                    question_type='multiple_choice'
                )
                
                # Create choices
                if tutor_q.option_a:
                    Choice.objects.create(
                        question=exam_q,
                        text=tutor_q.option_a,
                        is_correct=('A' in tutor_q.correct_answer)
                    )
                if tutor_q.option_b:
                    Choice.objects.create(
                        question=exam_q,
                        text=tutor_q.option_b,
                        is_correct=('B' in tutor_q.correct_answer)
                    )
                if tutor_q.option_c:
                    Choice.objects.create(
                        question=exam_q,
                        text=tutor_q.option_c,
                        is_correct=('C' in tutor_q.correct_answer)
                    )
                if tutor_q.option_d:
                    Choice.objects.create(
                        question=exam_q,
                        text=tutor_q.option_d,
                        is_correct=('D' in tutor_q.correct_answer)
                    )
            
            return success_response(
                {
                    'exam_id': exam.id,
                    'exam_slug': exam.slug,
                    'title': exam.title,
                    'questions_copied': quiz.questions.count()
                },
                "Quiz saved to library successfully",
                status_code=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            logger.error(f"Failed to save quiz to library: {e}")
            return error_response(
                "Failed to save quiz to library",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class DeleteQuizAPIView(views.APIView):
    """
    DELETE /api/v1/ai-tutor/quizzes/<uuid>/
    
    Delete a tutor quiz.
    This replaces delete_quiz() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, uuid):
        """Delete quiz."""
        
        quiz = get_object_or_404(
            TutorQuiz,
            uuid=uuid,
            session__user=request.user
        )
        
        quiz.delete()
        
        return success_response(
            None,
            "Quiz deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )


# ==================== AUDIO FEATURES ====================

class TranscribeAudioAPIView(views.APIView):
    """
    POST /api/v1/ai-tutor/transcribe/
    
    Transcribe uploaded audio using Whisper.
    This replaces transcribe_audio() template view.
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    
    def post(self, request):
        """Transcribe audio file."""
        
        audio_file = request.FILES.get('audio_file')
        language = request.data.get('language', 'en')
        
        if not audio_file:
            return error_response("audio_file is required")
        
        try:
            # Save to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
                for chunk in audio_file.chunks():
                    temp_file.write(chunk)
                temp_path = temp_file.name
            
            # Transcribe using Whisper
            from ai_tutor.whisper_service import transcribe_audio_file
            
            transcription = transcribe_audio_file(temp_path, language=language)
            
            # Clean up
            os.unlink(temp_path)
            
            return success_response({
                'transcription': transcription,
                'language': language
            })
            
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            
            # Clean up
            if 'temp_path' in locals():
                try:
                    os.unlink(temp_path)
                except:
                    pass
            
            return error_response(
                "Transcription failed. Please try again.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SpeakTextAPIView(views.APIView):
    """
    POST /api/v1/ai-tutor/speak/
    
    Convert text to speech (TTS).
    This replaces speak_text() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Generate speech from text."""
        
        text = request.data.get('text')
        language = request.data.get('language', 'en')
        
        if not text:
            return error_response("text is required")
        
        if not text.strip():
            return error_response("text cannot be empty")
        
        try:
            from ai_tutor.tts_service import synthesize_speech
            
            audio_content = synthesize_speech(text, language=language)
            
            # Return audio file
            response = HttpResponse(audio_content, content_type='audio/wav')
            response['Content-Disposition'] = 'attachment; filename="speech.wav"'
            
            return response
            
        except Exception as e:
            logger.error(f"TTS failed: {e}")
            return error_response(
                "Text-to-speech failed. Please try again.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


# ==================== QUIZ FOLLOWUP ====================

class QuizFollowupAPIView(views.APIView):
    """
    POST /api/v1/ai-tutor/quiz-followup/
    
    Handle quiz followup actions.
    This replaces quiz_followup() template view.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Handle quiz followup."""
        
        topic = request.data.get('topic')
        action = request.data.get('action')  # 'create_session' or 'view_drafts'
        
        if not topic:
            return error_response("topic is required")
        
        if action == 'create_session':
            # Create new session
            session = TutorSession.objects.create(
                user=request.user,
                topic=topic
            )
            
            return success_response({
                'session_uuid': str(session.uuid),
                'topic': session.topic
            }, "New session created")
        
        elif action == 'view_drafts':
            # Get draft quizzes for this topic
            draft_quizzes = TutorQuiz.objects.filter(
                session__user=request.user,
                session__topic=topic
            ).select_related('session').prefetch_related('questions')
            
            from ai_tutor.serializers import TutorQuizMinimalSerializer
            serializer = TutorQuizMinimalSerializer(draft_quizzes, many=True)
            
            return success_response({
                'topic': topic,
                'draft_quizzes': serializer.data
            })
        
        else:
            return error_response("Invalid action. Must be 'create_session' or 'view_drafts'")
        

# ai_tutor/api_views_complete.py - PART 3
"""
ChromaDB Recommendations, Nudges, ViewSets
"""

from rest_framework import viewsets, views, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend

from django.shortcuts import get_object_or_404
from django.db.models import Count, Avg
from django.utils import timezone

from ai_tutor.models import (
    TutorQuiz, TutorQuizQuestion, TutorQuizAttempt,
    NudgeInteraction, UserLearningHistory, TutorMessage
)

from ai_tutor.serializers import (
    TutorQuizSerializer, TutorQuizQuestionSerializer,
    TutorQuizAttemptSerializer, NudgeInteractionSerializer,
    UserLearningHistorySerializer, RecommendationsResponseSerializer
)

from ai_tutor.permissions import IsOwnerOrReadOnly
from resources.models import Article
from exam_management.models import Exam

import logging
import json

logger = logging.getLogger(__name__)


# ==================== HELPER FUNCTIONS ====================

def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response."""
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response."""
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)


def get_ollama_client():
    """Get Ollama client."""
    from ollama import Client
    return Client(host='http://localhost:11434')


# ==================== CHROMADB RECOMMENDATION FUNCTIONS ====================

def explain_article_recommendation(user, article):
    """
    Generate AI explanation for why an article was recommended.
    Uses Ollama to create personalized explanation.
    """
    try:
        # Get user's recent topics
        recent_topics = list(
            TutorMessage.objects.filter(
                session__user=user,
                role='user'
            ).order_by('-created_at')[:10].values_list('content', flat=True)
        )
        
        # Create prompt
        prompt = f"""Given that a user has been studying these topics:
{', '.join(recent_topics)}

Explain in 1-2 sentences why the article "{article.title}" would be relevant to them.
Article preview: {article.content_preview[:200]}

Keep it concise and helpful."""
        
        # Get explanation from Ollama
        client = get_ollama_client()
        models = ['llama3', 'mistral']
        
        for model in models:
            try:
                response = client.chat(
                    model=model,
                    messages=[{'role': 'user', 'content': prompt}]
                )
                return response['message']['content'].strip()
            except Exception as e:
                logger.warning(f"Model {model} failed: {e}")
                if model == models[-1]:
                    return "This article covers topics related to your recent study sessions."
                continue
        
        return "This article covers topics related to your recent study sessions."
        
    except Exception as e:
        logger.error(f"Failed to generate article explanation: {e}")
        return "Recommended based on your learning history."


def explain_exam_recommendation(user, exam):
    """
    Generate AI explanation for why an exam was recommended.
    Uses Ollama to create personalized explanation.
    """
    try:
        # Get user's recent topics
        recent_topics = list(
            TutorMessage.objects.filter(
                session__user=user,
                role='user'
            ).order_by('-created_at')[:10].values_list('content', flat=True)
        )
        
        # Create prompt
        prompt = f"""Given that a user has been studying these topics:
{', '.join(recent_topics)}

Explain in 1-2 sentences why the exam "{exam.title}" would be good practice for them.
Exam description: {exam.description[:200]}

Keep it concise and encouraging."""
        
        # Get explanation from Ollama
        client = get_ollama_client()
        models = ['llama3', 'mistral']
        
        for model in models:
            try:
                response = client.chat(
                    model=model,
                    messages=[{'role': 'user', 'content': prompt}]
                )
                return response['message']['content'].strip()
            except Exception as e:
                logger.warning(f"Model {model} failed: {e}")
                if model == models[-1]:
                    return "This exam tests concepts from your recent study topics."
                continue
        
        return "This exam tests concepts from your recent study topics."
        
    except Exception as e:
        logger.error(f"Failed to generate exam explanation: {e}")
        return "Recommended based on your learning progress."


# ==================== RECOMMENDATIONS API ====================

class RecommendationsAPIView(views.APIView):
    """
    GET /api/v1/ai-tutor/recommendations/
    
    Get personalized AI recommendations using ChromaDB semantic search.
    This replaces recommendations_view() template view.
    
    Returns:
    - Recommended articles (semantic search via ChromaDB)
    - Recommended exams (semantic search via ChromaDB)
    - Recent topics studied
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get personalized recommendations."""
        
        user = request.user
        
        # Get user's recent topics
        recent_topics = list(
            TutorMessage.objects.filter(
                session__user=user,
                role='user'
            ).order_by('-created_at')[:20].values_list('content', flat=True)
        )
        
        if not recent_topics:
            return success_response({
                'articles': [],
                'exams': [],
                'recent_topics': [],
                'message': 'Start chatting with the AI tutor to get personalized recommendations!'
            })
        
        # Combine recent topics into query
        query = " ".join(recent_topics[:5])  # Use last 5 topics
        
        # Get article recommendations using ChromaDB
        recommended_articles = self._get_article_recommendations(user, query)
        
        # Get exam recommendations using ChromaDB
        recommended_exams = self._get_exam_recommendations(user, query)
        
        # Get unique recent topics
        unique_topics = list(dict.fromkeys([
            topic[:50] + '...' if len(topic) > 50 else topic
            for topic in recent_topics[:10]
        ]))
        
        return success_response({
            'articles': recommended_articles,
            'exams': recommended_exams,
            'recent_topics': unique_topics
        })
    
    def _get_article_recommendations(self, user, query, max_results=5):
        """Get article recommendations using ChromaDB."""
        try:
            from ai_tutor.semantic_recommender import recommend_articles_by_query
            
            # Get recommendations from ChromaDB
            results = recommend_articles_by_query(query, top_k=max_results)
            
            recommendations = []
            for result in results:
                try:
                    article = Article.objects.get(id=result['id'])
                    
                    # Generate AI explanation
                    explanation = explain_article_recommendation(user, article)
                    
                    recommendations.append({
                        'id': article.id,
                        'title': article.title,
                        'slug': article.slug,
                        'content_preview': article.content_preview[:200],
                        'created_at': article.created_at,
                        'explanation': explanation,
                        'similarity_score': result.get('score', 0.0)
                    })
                except Article.DoesNotExist:
                    continue
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Article recommendation failed: {e}")
            
            # Fallback: Return recent articles
            articles = Article.objects.filter(
                is_published=True
            ).order_by('-created_at')[:max_results]
            
            return [{
                'id': a.id,
                'title': a.title,
                'slug': a.slug,
                'content_preview': a.content_preview[:200],
                'created_at': a.created_at,
                'explanation': 'Recent article',
                'similarity_score': 0.0
            } for a in articles]
    
    def _get_exam_recommendations(self, user, query, max_results=5):
        """Get exam recommendations using ChromaDB."""
        try:
            from ai_tutor.semantic_recommender import recommend_exams_by_query
            
            # Get recommendations from ChromaDB
            results = recommend_exams_by_query(query, top_k=max_results)
            
            recommendations = []
            for result in results:
                try:
                    exam = Exam.objects.get(id=result['id'])
                    
                    # Generate AI explanation
                    explanation = explain_exam_recommendation(user, exam)
                    
                    recommendations.append({
                        'exam_id': exam.id,
                        'exam_title': exam.title,
                        'exam_slug': exam.slug,
                        'explanation': explanation,
                        'similarity_score': result.get('score', 0.0),
                        'questions_count': exam.questions.count()
                    })
                except Exam.DoesNotExist:
                    continue
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Exam recommendation failed: {e}")
            
            # Fallback: Return recent exams
            exams = Exam.objects.filter(
                is_published=True
            ).order_by('-created_at')[:max_results]
            
            return [{
                'exam_id': e.id,
                'exam_title': e.title,
                'exam_slug': e.slug,
                'explanation': 'Recent exam',
                'similarity_score': 0.0,
                'questions_count': e.questions.count()
            } for e in exams]


# ==================== VIEWSETS ====================

class TutorQuizViewSet(viewsets.ModelViewSet):
    """ViewSet for managing quizzes."""
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['session', 'generated_at']
    ordering = ['-generated_at']

    def get_queryset(self):
        """Filter quizzes by user's sessions."""
        return TutorQuiz.objects.filter(
            session__user=self.request.user
        ).select_related('session').prefetch_related('questions', 'attempts')

    def get_serializer_class(self):
        """Return appropriate serializer based on action."""
        return TutorQuizSerializer

    @action(detail=True, methods=['post'])
    def submit_attempt(self, request, pk=None):
        """Submit a quiz attempt."""
        quiz = self.get_object()
        score = request.data.get('score')
        
        if score is None:
            return error_response('Score is required')
        
        try:
            score = float(score)
            if score < 0 or score > 100:
                raise ValueError()
        except (ValueError, TypeError):
            return error_response('Score must be a number between 0 and 100')
        
        # Create attempt
        attempt = TutorQuizAttempt.objects.create(
            quiz=quiz,
            user=request.user,
            score=score
        )
        
        # Update user learning history
        UserLearningHistory.objects.update_or_create(
            user=request.user,
            defaults={
                'last_topic': quiz.session.topic,
                'last_quiz_time': timezone.now()
            }
        )
        
        serializer = TutorQuizAttemptSerializer(attempt)
        return success_response(
            serializer.data,
            "Quiz attempt submitted",
            status_code=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['get'])
    def leaderboard(self, request, pk=None):
        """Get leaderboard for a quiz."""
        quiz = self.get_object()
        attempts = TutorQuizAttempt.objects.filter(
            quiz=quiz
        ).select_related('user').order_by('-score')[:10]
        
        serializer = TutorQuizAttemptSerializer(attempts, many=True)
        return success_response(serializer.data)


class TutorQuizQuestionViewSet(viewsets.ModelViewSet):
    """ViewSet for managing quiz questions."""
    serializer_class = TutorQuizQuestionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['quiz', 'is_multi_answer']

    def get_queryset(self):
        """Filter questions by user's quizzes."""
        return TutorQuizQuestion.objects.filter(
            quiz__session__user=self.request.user
        ).select_related('quiz')


class TutorQuizAttemptViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing quiz attempts (read-only)."""
    serializer_class = TutorQuizAttemptSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['quiz', 'user']
    ordering = ['-uuid']

    def get_queryset(self):
        """Filter attempts by current user."""
        return TutorQuizAttempt.objects.filter(
            user=self.request.user
        ).select_related('quiz', 'user')


class NudgeInteractionViewSet(viewsets.ModelViewSet):
    """ViewSet for managing nudge interactions."""
    serializer_class = NudgeInteractionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['topic', 'nudge_type']
    ordering = ['-last_clicked']

    def get_queryset(self):
        """Filter nudges by current user."""
        return NudgeInteraction.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        """Assign current user to nudge interaction."""
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def record_click(self, request, pk=None):
        """Record a click on a nudge."""
        nudge = self.get_object()
        nudge.clicked_count += 1
        nudge.last_clicked = timezone.now()
        nudge.save()
        
        serializer = self.get_serializer(nudge)
        return success_response(serializer.data, "Click recorded")

    @action(detail=True, methods=['post'])
    def record_impression(self, request, pk=None):
        """Record an impression of a nudge."""
        nudge = self.get_object()
        nudge.impressions += 1
        nudge.save()
        
        serializer = self.get_serializer(nudge)
        return success_response(serializer.data, "Impression recorded")


class UserLearningHistoryViewSet(viewsets.ModelViewSet):
    """ViewSet for managing user learning history."""
    serializer_class = UserLearningHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Return only current user's history."""
        return UserLearningHistory.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        """Assign current user to learning history."""
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get current user's learning history."""
        history, created = UserLearningHistory.objects.get_or_create(
            user=request.user,
            defaults={'last_topic': 'No topic yet'}
        )
        serializer = self.get_serializer(history)
        return success_response(serializer.data)


# ==================== NUDGE TRACKING ====================

class TrackNudgeClickAPIView(views.APIView):
    """
    POST /api/v1/ai-tutor/nudges/track-click/
    
    Track nudge click interaction.
    This replaces track_nudge_click() utility function.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Track nudge click."""
        
        topic = request.data.get('topic')
        nudge_type = request.data.get('nudge_type')
        
        if not topic or not nudge_type:
            return error_response("Both topic and nudge_type are required")
        
        # Get or create nudge interaction
        obj, created = NudgeInteraction.objects.get_or_create(
            user=request.user,
            topic=topic,
            nudge_type=nudge_type,
            defaults={'clicked_count': 0, 'impressions': 0}
        )
        
        # Increment click count
        obj.clicked_count += 1
        obj.last_clicked = timezone.now()
        obj.save()
        
        serializer = NudgeInteractionSerializer(obj)
        return success_response(serializer.data, "Nudge click tracked")


# ==================== RECENT SESSIONS ====================

class RecentSessionsAPIView(views.APIView):
    """
    GET /api/v1/ai-tutor/sessions/recent/
    
    Get user's recent tutor sessions.
    This replaces get_recent_sessions() utility function.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Get recent sessions."""
        
        limit = int(request.query_params.get('limit', 3))
        
        if limit < 1 or limit > 20:
            return error_response("limit must be between 1 and 20")
        
        sessions = TutorSession.objects.filter(
            user=request.user
        ).order_by('-updated_at')[:limit]
        
        from ai_tutor.serializers import TutorSessionListSerializer
        serializer = TutorSessionListSerializer(sessions, many=True)
        
        return success_response(serializer.data)