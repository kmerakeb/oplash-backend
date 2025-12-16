#quiz_app/learning/services/cerificate_serivce.py

"""
Certificate Service
===================
Business logic for certificate generation.
"""

from django.utils import timezone
from django.core.files.base import ContentFile
from ..models import Certificate
import hashlib


class CertificateService:
    """Service for managing certificates."""
    
    @staticmethod
    def generate_certificate(user, course):
        """Generate a certificate for course completion."""
        # Check if already exists
        if Certificate.objects.filter(user=user, course=course).exists():
            return Certificate.objects.get(user=user, course=course)
        
        # Generate unique certificate number
        cert_number = CertificateService._generate_certificate_number(
            user, course
        )
        
        # Create certificate
        certificate = Certificate.objects.create(
            user=user,
            course=course,
            certificate_number=cert_number,
            issued_date=timezone.now(),
            status='issued'
        )
        
        # Generate PDF (implement actual PDF generation)
        # pdf_content = CertificateService._generate_pdf(certificate)
        # certificate.pdf_file.save(
        #     f'certificate_{cert_number}.pdf',
        #     ContentFile(pdf_content)
        # )
        
        return certificate
    
    @staticmethod
    def _generate_certificate_number(user, course):
        """Generate unique certificate number."""
        data = f"{user.id}-{course.id}-{timezone.now().timestamp()}"
        return hashlib.sha256(data.encode()).hexdigest()[:16].upper()
    
    @staticmethod
    def verify_certificate(certificate_number):
        """Verify certificate authenticity."""
        try:
            certificate = Certificate.objects.get(
                certificate_number=certificate_number,
                status='issued'
            )
            return True, certificate
        except Certificate.DoesNotExist:
            return False, None
