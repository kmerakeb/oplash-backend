import uuid
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from quiz_core.models import Category, SubCategory, Question, Choice
from exam_management.models import Exam, ExamQuestion

class Command(BaseCommand):
    help = "Seed science and AI categories with exams and multiple choice questions"

    def handle(self, *args, **options):
        seed_data = {
            "Artificial Intelligence": {
                "Machine Learning": [
                    {
                        "question": "What is supervised learning?",
                        "choices": [
                            ("Learning from labeled data", True),
                            ("Learning without data", False),
                            ("Learning with reinforcement", False),
                        ],
                        "explanation": "Supervised learning uses labeled data to train models."
                    },
                    {
                        "question": "Which algorithm is used for classification tasks?",
                        "choices": [
                            ("Linear Regression", False),
                            ("Logistic Regression", True),
                            ("K-Means Clustering", False),
                        ],
                        "explanation": "Logistic Regression is used for classification."
                    }
                ],
                "Natural Language Processing": [
                    {
                        "question": "What does NLP stand for?",
                        "choices": [
                            ("Natural Language Processing", True),
                            ("Neural Learning Process", False),
                            ("Network Learning Protocol", False),
                        ],
                        "explanation": "NLP stands for Natural Language Processing."
                    }
                ],
            },
            "Mathematics": {
                "Statistics": [
                    {
                        "question": "What is the mean of the dataset [1, 2, 3, 4, 5]?",
                        "choices": [
                            ("3", True),
                            ("5", False),
                            ("15", False),
                        ],
                        "explanation": "Mean is sum divided by count: (1+2+3+4+5)/5 = 3."
                    }
                ],
                "Calculus": [
                    {
                        "question": "What is the derivative of sin(x)?",
                        "choices": [
                            ("cos(x)", True),
                            ("-cos(x)", False),
                            ("sin(x)", False),
                        ],
                        "explanation": "The derivative of sin(x) is cos(x)."
                    }
                ],
            },
            "Physics": {
                "Quantum Mechanics": [
                    {
                        "question": "What principle states you cannot simultaneously know position and momentum exactly?",
                        "choices": [
                            ("Pauli Exclusion Principle", False),
                            ("Heisenberg Uncertainty Principle", True),
                            ("Schrödinger's Cat Principle", False),
                        ],
                        "explanation": "Heisenberg Uncertainty Principle explains this."
                    }
                ],
                "Classical Mechanics": [
                    {
                        "question": "Newton's second law states that Force equals?",
                        "choices": [
                            ("Mass times acceleration", True),
                            ("Mass times velocity", False),
                            ("Energy times time", False),
                        ],
                        "explanation": "F = m * a, Force equals mass times acceleration."
                    }
                ],
            }
        }

        for cat_name, subcats in seed_data.items():
            category, _ = Category.objects.get_or_create(name=cat_name)
            self.stdout.write(self.style.SUCCESS(f"Category: {cat_name}"))

            for subcat_name, questions in subcats.items():
                subcategory, _ = SubCategory.objects.get_or_create(name=subcat_name, category=category)
                self.stdout.write(self.style.SUCCESS(f"  SubCategory: {subcat_name}"))

                exam_name = f"{subcat_name} Fundamentals"
                exam, created = Exam.objects.get_or_create(
                    name=exam_name,
                    slug=slugify(exam_name),
                    category=category,
                    subcategory=subcategory,
                    defaults={"is_published": True}
                )
                if created:
                    self.stdout.write(self.style.SUCCESS(f"    Created Exam: {exam_name}"))
                else:
                    self.stdout.write(self.style.WARNING(f"    Exam already exists: {exam_name}"))

                # Clear old questions if re-seeding
                exam.exam_questions.all().delete()

                for idx, qdata in enumerate(questions):
                    question = Question.objects.create(
                        text=qdata["question"],
                        type="MC",
                        explanation=qdata.get("explanation", "")
                    )

                    for choice_text, is_correct in qdata["choices"]:
                        Choice.objects.create(
                            question=question,
                            text=choice_text,
                            is_correct=is_correct
                        )

                    ExamQuestion.objects.create(
                        exam=exam,
                        question=question,
                        order=idx
                    )

                self.stdout.write(self.style.SUCCESS(f"    Added {len(questions)} questions to exam."))

        self.stdout.write(self.style.SUCCESS("✅ Science & AI categories, exams, and questions seeded successfully!"))



#python manage.py seed_science_ai