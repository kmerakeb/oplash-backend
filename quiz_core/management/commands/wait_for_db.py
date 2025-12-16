#quiz_app/quiz_core/management/commands/wait_for_db.py
import time
from django.db import connections
from django.db.utils import OperationalError
from django.core.management.base import BaseCommand

class Command(BaseCommand):
    help = 'Waits for the database to be ready.'

    def handle(self, *args, **kwargs):
        self.stdout.write('⏳ Waiting for database...')
        attempts = 0
        while True:
            try:
                connections['default'].cursor()
                break
            except OperationalError:
                attempts += 1
                self.stdout.write(f'🚫 DB unavailable, waiting 1s... (attempt {attempts})')
                time.sleep(1)
        self.stdout.write(self.style.SUCCESS('✅ Database is ready!'))
