# quiz_core/management/commands/import_questions.py
"""
Import Questions from JSON File
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction
from quiz_core.models import Question, Choice, Category, Tag
from quiz_core.models_extended import QuestionAnalytics
import json

User = get_user_model()


class Command(BaseCommand):
    help = 'Import questions from JSON file'
    
    def add_arguments(self, parser):
        parser.add_argument(
            'file',
            type=str,
            help='JSON file to import',
        )
        parser.add_argument(
            '--user',
            type=str,
            default='admin',
            help='Username of the user importing (default: admin)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Test import without saving data',
        )
    
    def handle(self, *args, **options):
        file_path = options['file']
        username = options['user']
        dry_run = options['dry_run']
        
        # Get user
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'User not found: {username}')
            )
            return
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('DRY RUN - No data will be saved')
            )
        
        # Load JSON
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
        except FileNotFoundError:
            self.stdout.write(
                self.style.ERROR(f'File not found: {file_path}')
            )
            return
        except json.JSONDecodeError:
            self.stdout.write(
                self.style.ERROR('Invalid JSON file')
            )
            return
        
        self.stdout.write(f'Found {len(data)} questions to import')
        
        imported = 0
        errors = 0
        
        for item in data:
            try:
                with transaction.atomic():
                    # Get or create category
                    category_name = item.get('category', 'General')
                    category, _ = Category.objects.get_or_create(
                        name=category_name,
                        defaults={'slug': category_name.lower().replace(' ', '-')}
                    )
                    
                    # Create question
                    question = Question(
                        text=item['text'],
                        type=item['type'],
                        explanation=item.get('explanation', ''),
                        category=category
                    )
                    
                    if not dry_run:
                        question.save()
                        
                        # Create choices
                        for choice_data in item.get('choices', []):
                            Choice.objects.create(
                                question=question,
                                text=choice_data['text'],
                                is_correct=choice_data.get('is_correct', False),
                                order=choice_data.get('order', 0)
                            )
                        
                        # Create analytics
                        QuestionAnalytics.objects.create(question=question)
                    
                    imported += 1
                    
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error importing question: {e}')
                )
                errors += 1
                continue
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f'DRY RUN: Would import {imported} questions '
                    f'({errors} errors)'
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'✓ Imported {imported} questions '
                    f'({errors} errors)'
                )
            )
