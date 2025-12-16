# quiz_core/management/commands/generate_sample_questions.py
"""
Generate Sample Questions for Testing
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from quiz_core.models import Question, Choice, Category, SubCategory, Tag
from quiz_core.models_extended import QuestionAnalytics
import random

User = get_user_model()


class Command(BaseCommand):
    help = 'Generate sample questions for testing'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=50,
            help='Number of questions to generate (default: 50)',
        )
    
    def handle(self, *args, **options):
        count = options['count']
        
        self.stdout.write(f'Generating {count} sample questions...')
        
        # Get or create categories
        categories = [
            ('Python', 'python'),
            ('JavaScript', 'javascript'),
            ('Django', 'django'),
            ('Web Development', 'web-development'),
            ('Databases', 'databases'),
        ]
        
        category_objects = []
        for name, slug in categories:
            cat, _ = Category.objects.get_or_create(
                slug=slug,
                defaults={'name': name}
            )
            category_objects.append(cat)
        
        # Sample question templates
        templates = [
            "What is {topic}?",
            "Which of the following best describes {topic}?",
            "How does {topic} work?",
            "What is the purpose of {topic}?",
            "When should you use {topic}?",
        ]
        
        topics = [
            'a variable', 'a function', 'a class', 'an object',
            'inheritance', 'polymorphism', 'encapsulation',
            'REST API', 'HTTP', 'JSON', 'XML', 'SQL'
        ]
        
        # Generate questions
        created = 0
        for i in range(count):
            template = random.choice(templates)
            topic = random.choice(topics)
            
            question = Question.objects.create(
                text=template.format(topic=topic),
                type=random.choice(['MC', 'TF']),
                explanation=f'This is an explanation about {topic}.',
                category=random.choice(category_objects)
            )
            
            # Add choices
            if question.type == 'MC':
                num_choices = random.randint(3, 5)
                for j in range(num_choices):
                    Choice.objects.create(
                        question=question,
                        text=f'Choice {j+1}',
                        is_correct=(j == 0),  # First choice is correct
                        order=j+1
                    )
            else:  # TF
                Choice.objects.create(
                    question=question,
                    text='True',
                    is_correct=random.choice([True, False]),
                    order=1
                )
                Choice.objects.create(
                    question=question,
                    text='False',
                    is_correct=True,  # Opposite of True choice
                    order=2
                )
            
            # Create analytics with random data
            QuestionAnalytics.objects.create(
                question=question,
                times_used=random.randint(0, 100),
                times_answered=random.randint(0, 80),
                times_correct=random.randint(0, 60),
                difficulty_score=random.uniform(0.2, 0.9),
                quality_score=random.uniform(0.5, 1.0)
            )
            
            created += 1
        
        self.stdout.write(
            self.style.SUCCESS(f'✓ Generated {created} sample questions')
        )

