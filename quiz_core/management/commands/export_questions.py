# quiz_core/management/commands/export_questions.py
"""
Export Questions to File
"""
from django.core.management.base import BaseCommand
from quiz_core.models import Question, Category
from quiz_core.services import ImportExportService
import json


class Command(BaseCommand):
    help = 'Export questions to JSON file'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--output',
            type=str,
            default='questions_export.json',
            help='Output file path',
        )
        parser.add_argument(
            '--category',
            type=str,
            help='Export only questions from this category (slug)',
        )
        parser.add_argument(
            '--type',
            type=str,
            choices=['MC', 'TF', 'ES', 'ORD', 'IMG', 'MTC', 'IML'],
            help='Export only questions of this type',
        )
    
    def handle(self, *args, **options):
        output_file = options['output']
        category_slug = options.get('category')
        question_type = options.get('type')
        
        # Build query
        questions = Question.objects.select_related(
            'category', 'subcategory'
        ).prefetch_related('choices', 'tags')
        
        if category_slug:
            try:
                category = Category.objects.get(slug=category_slug)
                questions = questions.filter(category=category)
                self.stdout.write(f'Filtering by category: {category.name}')
            except Category.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Category not found: {category_slug}')
                )
                return
        
        if question_type:
            questions = questions.filter(type=question_type)
            self.stdout.write(f'Filtering by type: {question_type}')
        
        count = questions.count()
        self.stdout.write(f'Exporting {count} questions...')
        
        # Export
        data = ImportExportService.export_questions_to_json(questions)
        
        # Write to file
        with open(output_file, 'w') as f:
            f.write(data)
        
        self.stdout.write(
            self.style.SUCCESS(
                f'✓ Exported {count} questions to {output_file}'
            )
        )

