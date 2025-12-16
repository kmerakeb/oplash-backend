# ai_tutor/api_urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import api_views
router = DefaultRouter()
router.register(r'sessions', api_views.TutorSessionViewSet, basename='session')
router.register(r'quizzes', api_views.TutorQuizViewSet, basename='quiz')


app_name = 'ai_tutor_api'

# Create router for ViewSets
router = DefaultRouter()
router.register(r'sessions', 'TutorSessionViewSet', basename='session')
router.register(r'quizzes', 'TutorQuizViewSet', basename='quiz')
router.register(r'quiz-questions', 'TutorQuizQuestionViewSet', basename='quiz-question')
router.register(r'quiz-attempts', 'TutorQuizAttemptViewSet', basename='quiz-attempt')
router.register(r'nudges', 'NudgeInteractionViewSet', basename='nudge')
router.register(r'learning-history', 'UserLearningHistoryViewSet', basename='learning-history')

urlpatterns = [
    #path('', include(router.urls)),
    # ==================== TUTOR SESSIONS ====================
   #  path('sessions/', api_views.SessionListView.as_view(), name='session-list'),
   #  path('sessions/create/', api_views.CreateSessionView.as_view(), name='session-create'),
   #  path('sessions/<uuid:pk>/', api_views.SessionDetailView.as_view(), name='session-detail'),
   #  path('sessions/<uuid:session_id>/messages/', api_views.SessionMessagesView.as_view(), name='session-messages'),
   #  path('sessions/<uuid:session_id>/summary/', api_views.GenerateSummaryView.as_view(), name='generate-summary'),
   #  path('sessions/<uuid:session_id>/quiz/', api_views.GenerateQuizView.as_view(), name='generate-quiz'),
   #  path('sessions/<uuid:session_id>/end/', api_views.EndSessionView.as_view(), name='end-session'),
    
   #  # Active session management
   #  path('sessions/active/', api_views.ActiveSessionView.as_view(), name='active-session'),
   #  path('sessions/recent/', api_views.RecentSessionsView.as_view(), name='recent-sessions'),
    
   #  # Session analytics
   #  path('sessions/<uuid:session_id>/analytics/', api_views.SessionAnalyticsView.as_view(), name='session-analytics'),
   #  path('sessions/<uuid:session_id>/export/', api_views.ExportSessionView.as_view(), name='export-session'),
    
    # ==================== CHAT ====================
   #  path('chat/send/', api_views.SendMessageView.as_view(), name='send-message'),
   #  path('chat/typing/', api_views.TypingIndicatorView.as_view(), name='typing-indicator'),
   #  # WebSocket endpoint: ws/chat/<session_id>/ (handled in routing.py)
    
   #  # Message operations
   #  path('messages/<uuid:message_id>/', api_views.MessageDetailView.as_view(), name='message-detail'),
   #  path('messages/<uuid:message_id>/regenerate/', api_views.RegenerateResponseView.as_view(), name='regenerate-response'),
   #  path('messages/<uuid:message_id>/feedback/', api_views.MessageFeedbackView.as_view(), name='message-feedback'),
    
   #  # ==================== QUIZZES ====================
   #  path('quizzes/', api_views.QuizListView.as_view(), name='quiz-list'),
   #  path('quizzes/<uuid:pk>/', api_views.QuizDetailView.as_view(), name='quiz-detail'),
   #  path('quizzes/<uuid:quiz_id>/start/', api_views.StartQuizView.as_view(), name='start-quiz'),
   #  path('quizzes/<uuid:quiz_id>/submit/', api_views.SubmitQuizAttemptView.as_view(), name='quiz-submit'),
   #  path('quizzes/<uuid:quiz_id>/results/', api_views.QuizResultsView.as_view(), name='quiz-results'),
   #  path('quizzes/<uuid:quiz_id>/review/', api_views.ReviewQuizView.as_view(), name='quiz-review'),
    
   #  # Quiz attempts
   #  path('attempts/', api_views.QuizAttemptsView.as_view(), name='quiz-attempts'),
   #  path('attempts/<uuid:attempt_id>/', api_views.AttemptDetailView.as_view(), name='attempt-detail'),
    
   #  # ==================== SUMMARIES ====================
   #  path('summaries/', api_views.SummariesView.as_view(), name='summaries-list'),
   #  path('summaries/<uuid:summary_id>/', api_views.SummaryDetailView.as_view(), name='summary-detail'),
   #  path('summaries/<uuid:summary_id>/export/', api_views.ExportSummaryView.as_view(), name='export-summary'),
    
   #  # ==================== AI RECOMMENDATIONS ====================
   #  path('recommendations/', api_views.AIRecommendationsView.as_view(), name='ai-recommendations'),
   #  path('recommendations/topics/', api_views.RecommendedTopicsView.as_view(), name='recommended-topics'),
   #  path('recommendations/sessions/', api_views.RecommendedSessionsView.as_view(), name='recommended-sessions'),
   #  path('recommendations/refresh/', api_views.RefreshRecommendationsView.as_view(), name='refresh-recommendations'),
    
    # ==================== NUDGES ====================
   #  path('nudges/', api_views.NudgesView.as_view(), name='nudges'),
   #  path('nudges/<uuid:nudge_id>/', api_views.NudgeDetailView.as_view(), name='nudge-detail'),
   #  path('nudges/<uuid:nudge_id>/interact/', api_views.RecordNudgeInteractionView.as_view(), name='nudge-interact'),
   #  path('nudges/<uuid:nudge_id>/dismiss/', api_views.DismissNudgeView.as_view(), name='nudge-dismiss'),
    
   #  # Nudge analytics
   #  path('nudges/analytics/', api_views.NudgeAnalyticsView.as_view(), name='nudge-analytics'),
    
   #  # ==================== LEARNING HISTORY ====================
   #  path('history/', api_views.LearningHistoryView.as_view(), name='learning-history'),
   #  path('history/topics/', api_views.TopicHistoryView.as_view(), name='topic-history'),
   #  path('history/timeline/', api_views.LearningTimelineView.as_view(), name='learning-timeline'),
   #  path('history/stats/', api_views.HistoryStatsView.as_view(), name='history-stats'),
    
   #  # ==================== ANALYTICS ====================
   #  path('analytics/', api_views.TutorAnalyticsView.as_view(), name='tutor-analytics'),
   #  path('analytics/overview/', api_views.AnalyticsOverviewView.as_view(), name='analytics-overview'),
   #  path('analytics/engagement/', api_views.EngagementAnalyticsView.as_view(), name='engagement-analytics'),
   #  path('analytics/performance/', api_views.PerformanceAnalyticsView.as_view(), name='performance-analytics'),
   #  path('analytics/topics/', api_views.TopicAnalyticsView.as_view(), name='topic-analytics'),
    
   #  # ==================== AI FEATURES ====================
   #  # Text-to-Speech
   #  path('tts/generate/', api_views.GenerateTTSView.as_view(), name='generate-tts'),
    
   #  # Speech-to-Text
   #  path('stt/transcribe/', api_views.TranscribeAudioView.as_view(), name='transcribe-audio'),
    
   #  # Content generation
   #  path('generate/explanation/', api_views.GenerateExplanationView.as_view(), name='generate-explanation'),
   #  path('generate/examples/', api_views.GenerateExamplesView.as_view(), name='generate-examples'),
   #  path('generate/practice/', api_views.GeneratePracticeView.as_view(), name='generate-practice'),
    
   #  # ==================== SEMANTIC SEARCH ====================
   #  path('search/semantic/', api_views.SemanticSearchView.as_view(), name='semantic-search'),
   #  path('search/similar-sessions/', api_views.FindSimilarSessionsView.as_view(), name='similar-sessions'),
   #  path('search/related-content/', api_views.FindRelatedContentView.as_view(), name='related-content'),
    
   #  # ==================== PREFERENCES ====================
   #  path('preferences/', api_views.TutorPreferencesView.as_view(), name='tutor-preferences'),
   #  path('preferences/voice/', api_views.VoicePreferencesView.as_view(), name='voice-preferences'),
   #  path('preferences/ai/', api_views.AIPreferencesView.as_view(), name='ai-preferences'),
    
   #  # ==================== FEEDBACK ====================
   #  path('feedback/', api_views.SubmitFeedbackView.as_view(), name='submit-feedback'),
   #  path('feedback/<uuid:feedback_id>/', api_views.FeedbackDetailView.as_view(), name='feedback-detail'),
    
   #  # ==================== ADMIN/MANAGEMENT ====================
   #  # Requires admin permissions
   #  path('manage/sync-embeddings/', api_views.SyncEmbeddingsView.as_view(), name='sync-embeddings'),
   #  path('manage/reindex/', api_views.ReindexContentView.as_view(), name='reindex-content'),
   #  path('manage/clear-cache/', api_views.ClearCacheView.as_view(), name='clear-cache'),
    
    # ==================== HEALTH & STATUS ====================
   #  path('status/', api_views.AIStatusView.as_view(), name='ai-status'),
   #  path('status/ollama/', api_views.OllamaStatusView.as_view(), name='ollama-status'),
   #  path('status/chroma/', api_views.ChromaStatusView.as_view(), name='chroma-status'),
    
   #      path('sessions/start/', api_views.StartSessionAPIView.as_view(), name='session-start'),
   #  path('sessions/<uuid:uuid>/delete/', api_views.DeleteSessionAPIView.as_view(), name='session-delete'),
   #  path('sessions/recent/', api_views.RecentSessionsAPIView.as_view(), name='sessions-recent'),
    
   #  # AI Chat
   #  path('respond/stream/', api_views.AIRespondStreamingAPIView.as_view(), name='ai-respond-stream'),
   #  path('respond/', api_views.AIRespondAPIView.as_view(), name='ai-respond'),
    
   #  # Summary & Quiz Generation
   #  path('sessions/<uuid:uuid>/summary/', api_views.GenerateSummaryAPIView.as_view(), name='generate-summary'),
   #  path('sessions/<uuid:uuid>/generate-quiz/', api_views.GenerateQuizAPIView.as_view(), name='generate-quiz'),
   #  path('quizzes/<uuid:uuid>/save-to-library/', api_views.SaveQuizToLibraryAPIView.as_view(), name='save-quiz-to-library'),
    
   #  # Nudges
   #  path('nudges/track-click/', api_views.TrackNudgeClickAPIView.as_view(), name='track-nudge-click'),
]


# ==================== URL PATTERNS SUMMARY ====================
"""
COMPLETE URL STRUCTURE:
========================

/api/v1/ai-tutor/

ViewSet Endpoints (REST):
  GET     /sessions/                          - List user's sessions
  POST    /sessions/                          - Create session (manual)
  GET     /sessions/<uuid>/                   - Session detail
  PUT     /sessions/<uuid>/                   - Update session
  DELETE  /sessions/<uuid>/                   - Delete session
  GET     /sessions/<uuid>/statistics/        - Session statistics
  GET     /sessions/my_statistics/            - User overall statistics
  
  GET     /quizzes/                           - List quizzes
  POST    /quizzes/                           - Create quiz
  GET     /quizzes/<pk>/                      - Quiz detail
  POST    /quizzes/<pk>/submit_attempt/       - Submit quiz attempt
  GET     /quizzes/<pk>/leaderboard/          - Quiz leaderboard
  
  GET     /quiz-questions/                    - List questions
  POST    /quiz-questions/                    - Create question
  GET     /quiz-questions/<pk>/               - Question detail
  
  GET     /quiz-attempts/                     - List attempts
  GET     /quiz-attempts/<pk>/                - Attempt detail
  
  GET     /nudges/                            - List nudges
  POST    /nudges/                            - Create nudge
  GET     /nudges/<pk>/                       - Nudge detail
  POST    /nudges/<pk>/record_click/          - Record click
  POST    /nudges/<pk>/record_impression/     - Record impression
  
  GET     /learning-history/                  - List history
  GET     /learning-history/current/          - Current user history

Custom Endpoints:
  POST    /sessions/start/                    - Start new session
  DELETE  /sessions/<uuid>/delete/            - Delete session
  GET     /sessions/recent/                   - Get recent sessions
  
  POST    /respond/stream/                    - AI response (SSE streaming)
  POST    /respond/                           - AI response (non-streaming)
  
  POST    /sessions/<uuid>/summary/           - Generate summary (Ollama)
  
  POST    /sessions/<uuid>/generate-quiz/     - Generate quiz (Ollama)
  POST    /quizzes/<uuid>/save-to-library/    - Save to exam library
  DELETE  /quizzes/<uuid>/delete/             - Delete quiz
  POST    /quiz-followup/                     - Quiz followup actions
  
  POST    /transcribe/                        - Transcribe audio (Whisper)
  POST    /speak/                             - Text-to-speech
  
  GET     /recommendations/                   - Personalized recommendations (ChromaDB)
  
  POST    /nudges/track-click/                - Track nudge click

TOTAL: 35+ API endpoints covering ALL functionality from views.py
"""


# ==================== INTEGRATION NOTES ====================
"""
CRITICAL DEPENDENCIES:

1. Ollama (REQUIRED):
   - Models: llama3, mistral, gemma
   - Used for: Chat, summaries, quiz generation, recommendations
   - Endpoint: http://localhost:11434
   - Fallback: Try models in order until one succeeds

2. ChromaDB (REQUIRED):
   - Used for: Semantic recommendations
   - Collections: learning_content, articles, exams
   - Setup: ai_tutor/chroma_setup.py

3. Whisper (REQUIRED):
   - Used for: Audio transcription
   - Service: ai_tutor/whisper_service.py

4. TTS (REQUIRED):
   - Used for: Text-to-speech
   - Service: ai_tutor/tts_service.py

MODELS USED:
- TutorSession - Chat sessions
- TutorMessage - Individual messages
- TutorSummary - AI-generated summaries
- TutorQuiz - Generated quizzes
- TutorQuizQuestion - Quiz questions
- TutorQuizAttempt - Quiz attempts
- NudgeInteraction - Behavioral nudges
- UserLearningHistory - Learning tracking

EXTERNAL INTEGRATIONS:
- exam_management.models.Exam - For saving quizzes
- resources.models.Article - For recommendations
- quiz_core.models - For quiz library
"""


urlpatterns = [
    path('', include(router.urls)),
]
