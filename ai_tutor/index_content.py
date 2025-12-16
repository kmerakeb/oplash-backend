# ai_tutor/index_content.py
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from exam_management.models import Exam
from resources.models import Article

embedding_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
client = chromadb.Client()
client.reset()

quiz_collection = client.create_collection(name="quizzes", embedding_function=embedding_fn)
article_collection = client.create_collection(name="articles", embedding_function=embedding_fn)

# Index Exams
for exam in Exam.objects.filter(is_published=True):
    quiz_collection.add(
        documents=[f"{exam.name}. {exam.description}"],
        ids=[str(exam.id)],
        metadatas=[{"type": "quiz", "slug": exam.slug}]
    )

# Index Articles
for article in Article.objects.filter(is_published=True):
    article_collection.add(
        documents=[f"{article.title}. {article.overview}"],
        ids=[str(article.id)],
        metadatas=[{"type": "article", "slug": article.slug}]
    )
