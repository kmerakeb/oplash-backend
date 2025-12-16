#ai_tutor/sync_embedding.py
from exam_management.models import ExamQuestion, Exam
from resources.models import Article
from django.conf import settings
from .chroma_client import client, embedding_fn  # embedding_fn should be defined in chroma_client.py

# Use consistent embedding function
exams = client.get_collection("exams", embedding_function=embedding_fn)
articles = client.get_collection("articles", embedding_function=embedding_fn)

def sync_quizzes():
    print("📚 Syncing exams questions...")
    for q in Exam.objects.all():
        content = q.text
        exams.upsert(
            documents=[content],
            ids=[f"quiz-{q.id}"],
            metadatas=[{
                "title": q.text[:60],
                "tags": [tag.name for tag in q.tags.all()],
                "category": q.category.name if q.category else None,
            }]
        )

def sync_articles():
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

def run_sync():
    sync_quizzes()
    sync_articles()
    print("✅ Embedding sync completed.")
