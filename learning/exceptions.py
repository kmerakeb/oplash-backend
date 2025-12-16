# quiz_app/learning/exceptions.py

"""
Learning App Exceptions
======================
Domain-specific exceptions for the learning app.
"""


class LearningError(Exception):
    """
    Base exception for the learning domain.
    All learning-related exceptions should inherit from this.
    """

    default_message = "A learning module error occurred."

    def __init__(self, message=None):
        super().__init__(message or self.default_message)


class EnrollmentError(LearningError):
    """Raised when course enrollment fails."""

    default_message = "Enrollment operation failed."


class UnenrollmentError(LearningError):
    """Raised when course unenrollment fails."""

    default_message = "Unenrollment operation failed."


class CertificateError(LearningError):
    """Raised when certificate generation or validation fails."""

    default_message = "Certificate operation failed."


class ProgressError(LearningError):
    """Raised when learning progress cannot be updated."""

    default_message = "Progress update failed."
