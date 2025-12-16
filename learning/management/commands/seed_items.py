import json
import uuid
from django.core.management.base import BaseCommand
from learning.models import Topic, LearningItem, TopicLearningItem


class Command(BaseCommand):
    help = 'Load learning items from a JSON file and associate them with topics'

    def add_arguments(self, parser):
        parser.add_argument(
            'json_file',
            type=str,
            help='Path to the JSON file containing learning items'
        )

    def handle(self, *args, **kwargs):
        json_file = kwargs['json_file']

        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        created = 0
        skipped = 0

        for topic_name, items in data.items():
            try:
                topic = Topic.objects.get(name=topic_name)
            except Topic.DoesNotExist:
                self.stdout.write(self.style.WARNING(f"Topic '{topic_name}' not found. Skipping."))
                continue

            for i, item_data in enumerate(items):
                # Extract & clean fields
                content_type = item_data.get('content_type')
                tifinagh_text = item_data.get('tifinagh_text', '')
                ipa_pronunciation = item_data.get('ipa_pronunciation', '')
                english_translation = item_data.get('english_translation', '')
                audio_file = item_data.get('audio_file', None)
                image = item_data.get('image', None)
                animation_url = item_data.get('animation_url', None)
                expected_user_input = item_data.get('expected_user_input', '')
                hint = item_data.get('hint', '')
                is_active = True

                # Create learning item
                item = LearningItem.objects.create(
                    content_type=content_type,
                    tifinagh_text=tifinagh_text,
                    ipa_pronunciation=ipa_pronunciation,
                    english_translation=english_translation,
                    audio_file=None,  # Files are not uploaded via JSON
                    image=None,
                    animation_url=animation_url,
                    expected_user_input=expected_user_input,
                    is_tts_generated=False,
                    hint=hint,
                    is_active=is_active,
                )

                # Link to topic
                TopicLearningItem.objects.create(
                    topic=topic,
                    learning_item=item,
                    order=i
                )
                created += 1

        self.stdout.write(self.style.SUCCESS(f"{created} learning items created and linked."))
