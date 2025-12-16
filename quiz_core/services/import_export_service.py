# quiz_core/services/import_export_service.py
"""
Import/Export Service - Business logic for bulk operations.
"""
import csv
import json
from django.db import transaction
from ..models import Question, Choice
from ..models_extended import BulkImportLog


class ImportExportService:
    """Service for import/export operations."""
    
    @staticmethod
    @transaction.atomic
    def import_questions_from_csv(user, file_path, file_name):
        """Import questions from CSV file."""
        import_log = BulkImportLog.objects.create(
            uploaded_by=user,
            file_name=file_name,
            file_path=file_path,
            file_type='csv',
            status='processing'
        )
        
        try:
            # This is a placeholder - actual implementation would parse CSV
            # and create questions
            
            import_log.status = 'completed'
            import_log.save()
            
        except Exception as e:
            import_log.status = 'failed'
            import_log.error_log.append(str(e))
            import_log.save()
            raise
        
        return import_log
    
    @staticmethod
    def export_questions_to_json(questions):
        """Export questions to JSON format."""
        data = []
        
        for question in questions:
            item = {
                'id': str(question.id),
                'text': question.text,
                'type': question.type,
                'explanation': question.explanation,
                'choices': [{
                    'text': c.text,
                    'is_correct': c.is_correct,
                    'order': c.order
                } for c in question.choices.all()]
            }
            data.append(item)
        
        return json.dumps(data, indent=2)