#ai_tutorpp/chroma_client.py
"""
Purpose:
Sets up the persistent ChromaDB client with an embedding function.

Centralizes client + embedding setup for reuse.

How to use:
Import client and embedding_fn where needed:
"""
import chromadb
from django.conf import settings
from chromadb import PersistentClient
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

embedding_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
client = PersistentClient(path="./chroma_db")

