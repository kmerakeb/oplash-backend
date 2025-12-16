#ai_tutor/chroma_setup.py
import chromadb
from chromadb.errors import NotFoundError
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

embedding_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

# ai_recommender/chroma_setup.py

def get_chroma_client(persist_directory="./chroma_db"):
    """Initializes and returns a Chroma client."""
    client = chromadb.PersistentClient(path=str(persist_directory))  # Ensure string path
    return client

def get_or_create_collection(client, collection_name, embedding_function=None):
    """Retrieves or creates a Chroma collection with optional embedding function."""
    try:
        return client.get_collection(name=collection_name, embedding_function=embedding_function)
    except chromadb.errors.NotFoundError:
        return client.create_collection(name=collection_name, embedding_function=embedding_function)

