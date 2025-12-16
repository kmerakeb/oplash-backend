# learning/management/commands/generate_learning_audio.py
from django.core.management.base import BaseCommand
from learning.models import LearningItem
from tts.utils import generate_tts_audio
from django.core.files import File
import os

class Command(BaseCommand):
    help = "Generate TTS audio for all learning items that don't have audio"

    def handle(self, *args, **options):
        count = 0
        for item in LearningItem.objects.filter(audio_file__isnull=True).exclude(tifinagh_text__isnull=True).exclude(tifinagh_text=""):
            output_path = generate_tts_audio(item.tifinagh_text, speaker="yan", variant="shi")

            if not output_path or not os.path.exists(output_path):
                self.stderr.write(f"Failed to generate audio for: {item}")
                continue

            with open(output_path, 'rb') as f:
                item.audio_file.save(f"{item.pk}_tts.wav", File(f), save=True)
                count += 1
                self.stdout.write(f"✅ Audio generated for item: {item}")

        self.stdout.write(self.style.SUCCESS(f"Done. Generated audio for {count} items."))
