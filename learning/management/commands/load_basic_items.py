#quiz_app/learning/management/commands/load_basic_items.py
import json
from django.core.management.base import BaseCommand
from learning.models import LearningItem
import os

class Command(BaseCommand):
    help = 'Load Tifinagh items from JSON file'

    def add_arguments(self, parser):
        parser.add_argument(
            '--path',
            type=str,
            default='fixtures/basic_tifinagh_items.json',
            help='Path to the JSON file containing items'
        )

    def handle(self, *args, **options):
        file_path = options['path']

        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR(f'File not found: {file_path}'))
            return

        with open(file_path, encoding='utf-8') as f:
            data = json.load(f)

        count = 0
        for entry in data:
            # Create or update by tifinagh_text to avoid duplicates
            obj, created = LearningItem.objects.update_or_create(
                tifinagh_text=entry['tifinagh_text'],
                defaults={'english_translation': entry['english_translation']}
            )
            count += 1

        self.stdout.write(self.style.SUCCESS(f'Successfully loaded {count} items.'))
