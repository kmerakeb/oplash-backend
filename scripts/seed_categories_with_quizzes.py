import uuid
from django.utils.text import slugify
from quiz_core.models import Category, SubCategory, Question, Choice
from exam_management.models import Exam, ExamQuestion

def run():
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
                }
            ]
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
                    "explanation": "Mean is the sum divided by the count: (1+2+3+4+5)/5 = 3."
                }
            ]
        }
    }

    for category_name, sub_data in seed_data.items():
        category, _ = Category.objects.get_or_create(name=category_name)

        for subcat_name, questions in sub_data.items():
            subcategory, _ = SubCategory.objects.get_or_create(name=subcat_name, category=category)

            exam_name = f"{subcat_name} Basics"
            exam, _ = Exam.objects.get_or_create(
                name=exam_name,
                slug=slugify(exam_name),
                category=category,
                subcategory=subcategory,
                defaults={"is_published": True}
            )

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

    print("✅ Categories, Subcategories, Exams, and Sample Questions seeded successfully.")
