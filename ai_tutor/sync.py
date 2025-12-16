# ai_tutor/sync.py

# sync_quizzes(): embeds and inserts quiz content into ChromaDB.

# sync_articles(): embeds and inserts article content into ChromaDB.

# Purpose:
# Populates the ChromaDB with searchable content for recommendations.
# ai_recommender/sync.py

from exam_management.models import Exam
from resources.models import Article
from quiz_app.ai_tutor.chroma_setup import get_chroma_client, get_or_create_collection
from django.conf import settings
from quiz_app.ai_tutor.chroma_setup import embedding_fn

def sync_chroma_data():
    client = get_chroma_client(settings.CHROMA_SETTINGS['PERSIST_DIRECTORY'])

    exams = get_or_create_collection(client, "exams", embedding_function=embedding_fn)
    articles = get_or_create_collection(client, "articles", embedding_function=embedding_fn)

    print("📚 Syncing exams...")
    for exam in Exam.objects.all():
        content = exam.description or exam.title  # Adjust based on your model
        exams.upsert(
            documents=[content],
            ids=[f"exam-{exam.id}"],
            metadatas=[{
                "title": exam.title,
                "category": exam.category.name if exam.category else None,
                "owner": exam.owner.username,
            }]
        )

    print("📰 Syncing articles...")
    for article in Article.objects.filter(is_published=True):
        content = f"{article.title}\n\n{article.content}"
        articles.upsert(
            documents=[content],
            ids=[f"article-{article.id}"],
            metadatas=[{
                "title": article.title,
                "category": article.category.name if article.category else None,
                "views": article.views,
            }]
        )

    print("✅ Embedding sync completed.")

