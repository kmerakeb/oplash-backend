#ai_tutori/collections_initializer.py
import chromadb
from django.conf import settings
from django.conf import settings
from chromadb.errors import NotFoundError
from quiz_app.ai_tutor.chroma_client import embedding_fn  # Ensure consistency
from chromadb.config import Settings

client = chromadb.Client(Settings())

def initialize_collections():
    client = chromadb.PersistentClient(path=settings.CHROMA_DB_PATH)
    collections = ["exams", "articles", "users"]

    for name in collections:
        try:
            client.get_collection(name, embedding_function=embedding_fn)
            print(f"✅ Collection [{name}] already exists.")
        except NotFoundError:
            print(f"⚠️ Collection [{name}] not found. Creating it...")
            client.create_collection(name, embedding_function=embedding_fn)
