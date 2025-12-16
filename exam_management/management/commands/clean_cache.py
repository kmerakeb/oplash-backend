# exam_management/commands/clean_cache.py
from django.core.management.base import BaseCommand
from django.core.cache import cache

class Command(BaseCommand):
    help = 'Clears the cache.'

    def handle(self, *args, **options):
        cache.clear()
        self.stdout.write(self.style.SUCCESS('Successfully cleared cache.'))
## This command can be run using:
# python manage.py clean_cache
# It will clear the cache used by the Django application.
        # 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'