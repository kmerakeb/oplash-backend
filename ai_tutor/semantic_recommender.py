# ai_tutor/semantic_recommender.py

# Purpose:
# Takes a natural language query, embeds it, and retrieves nearest content from ChromaDB.

# Used for personalized or semantic recommendations.
    
# ai_recommender/semantic_recommender.py

from django.conf import settings
from .chroma_setup import get_chroma_client, get_or_create_collection, embedding_fn

def recommend_exams_by_query(query, n_results=5):
    client = get_chroma_client(settings.CHROMA_SETTINGS['PERSIST_DIRECTORY'])
    exam_collection = get_or_create_collection(client, settings.CHROMA_SETTINGS['QUIZ_COLLECTION'], embedding_function=embedding_fn)

    results = exam_collection.query(query_texts=[query], n_results=n_results)
    ids = results['ids'][0]
    scores = results['distances'][0]  # Lower is more similar

    from exam_management.models import Exam
    exams = Exam.objects.in_bulk([id.split("-")[1] for id in ids])
    return [(exams[id.split("-")[1]], score) for id, score in zip(ids, scores)]


def recommend_articles_by_query(query, n_results=5):
    client = get_chroma_client(settings.CHROMA_SETTINGS['PERSIST_DIRECTORY'])
    article_collection = get_or_create_collection(client, settings.CHROMA_SETTINGS['ARTICLE_COLLECTION'], embedding_function=embedding_fn)

    results = article_collection.query(query_texts=[query], n_results=n_results)
    ids = [id.split("-")[1] for id in results['ids'][0]]
    scores = results['distances'][0] 
    from resources.models import Article
    articles = Article.objects.in_bulk([id.split("-")[1] for id in ids])
    return [(articles[id.split("-")[1]], score) for id, score in zip(ids, scores)]

