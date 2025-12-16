    # ai_tutor/urls.py
from django.urls import path
from . import views

app_name = "ai_tutor"

urlpatterns = [
    path('', views.session_list, name='session_list'),
    path('start/', views.start_session, name='start_session'),
    path('session/<uuid:session_uuid>/', views.tutor_chat, name='tutor_chat'),
    path('api/respond/', views.ai_respond_api, name='ai_respond_api'),
    path("session/<uuid:session_uuid>/summary/", views.generate_summary, name="generate_summary"),
    path("session/<uuid:session_uuid>/quiz/", views.generate_quiz, name="generate_quiz"),
    path('quiz/<uuid:quiz_uuid>/save/', views.save_quiz_to_library, name='save_quiz_to_library'),
    path('quiz/followup/<str:topic>/', views.quiz_followup, name='quiz_followup'),
    path('exam/<uuid:exam_id>/edit/', views.edit_exam, name='edit_exam'),

    path('quiz/<uuid:uuid>/delete/', views.delete_quiz, name='delete_quiz'),
    path('session/<uuid:uuid>/delete/', views.delete_session, name='delete_session'),
    #path('<uuid:session_id>/chat/', views.tutor_chat, name='tutor_chat'),
    path('transcribe-audio/', views.transcribe_audio, name='transcribe_audio'),
    path('speak-text/', views.speak_text, name='speak_text'),
    path('recommender/', views.recommendations_view, name='dashboard'),
]

