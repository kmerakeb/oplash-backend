#quiz_app/learning/management/commands/generate_certificates.py

"""
Generate Certificates Command
==============================
"""

from django.core.management.base import BaseCommand
from learning.models import UserCourseEnrollment
from learning.services.certificate_service import CertificateService


class Command(BaseCommand):
    help = 'Generate certificates for completed courses'
    
    def handle(self, *args, **options):
        enrollments = UserCourseEnrollment.objects.filter(
            status='completed',
            course__certificate_available=True,
        ).select_related('user', 'course')
        
        count = 0
        for enrollment in enrollments:
            if not hasattr(enrollment, 'certificate'):
                CertificateService.generate_certificate(
                    enrollment.user,
                    enrollment.course
                )
                count += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Generated {count} certificates'
            )
        )
