# quiz_app/__init__.py

from __future__ import absolute_import, unicode_literals
import os
from dotenv import load_dotenv

load_dotenv()  # loads environment variables from .env
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'quiz_app.settings')

#from .celery import app as celery_app


#__all__ = ('celery_app',)