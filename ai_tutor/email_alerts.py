#ai_tutor/email_alerts.py
from django.core.mail import mail_admins

def alert_admins_on_llm_failure(session, prompt, models_tried, error):
    subject = f"LLM Quiz Generation Failed [Session ID: {session.id}]"
    message = f"""
Quiz generation failed for session: {session.id} (User: {session.user.username})
Topic: {session.topic}
Models tried: {models_tried}
Prompt:
{prompt}

Error:
{str(error)}
"""
    mail_admins(subject, message)
