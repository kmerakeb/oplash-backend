#quiz_app/quiz_core/constants.py
# Choices for question types
from django.db import models
class QuestionTypeChoices(models.TextChoices):
    MULTIPLE_CHOICE = "MC", "Multiple Choice"
    TRUE_FALSE = "TF", "True / False"
    ESSAY = "ES", "Essay"
    ORDERING = "ORD", "Ordering"
    IMAGE_SELECT = "IMG", "Image Selection"
    MATCHING = "MTC", "Matching Pairs" 
    IMG_LABEL = 'IML', 'Image Select with Labels'


 