# ai_tutor/management/commands/sync_chroma.py

from django.core.management.base import BaseCommand
from quiz_app.ai_tutor.collections_initializer import initialize_collections
from quiz_app.ai_tutor.sync import sync_chroma_data

class Command(BaseCommand):
    help = "Initialize ChromaDB collections and sync data."

    def handle(self, *args, **options):
        self.stdout.write("🚀 Initializing ChromaDB collections...")
        initialize_collections()

        self.stdout.write("🔄 Syncing data to ChromaDB...")
        sync_chroma_data()

        self.stdout.write(self.style.SUCCESS("✅ ChromaDB setup and sync complete."))
