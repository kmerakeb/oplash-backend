# quiz_app/health_urls.py
"""
Health Check URLs
=================
Simple health check endpoints for monitoring.
"""

from django.urls import path
from . import health_views

app_name = 'health'

urlpatterns = [
    path('', health_views.health_check, name='health-check'),
    path('detailed/', health_views.detailed_health_check, name='detailed-health-check'),
]
