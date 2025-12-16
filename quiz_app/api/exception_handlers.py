# quiz_app/api/exception_handlers.py (NEW FILE)
from rest_framework.views import exception_handler
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)

def custom_exception_handler(exc, context):
    """
    Custom exception handler for consistent error responses.
    
    Returns responses in format:
    {
        "error": {
            "code": "ERROR_CODE",
            "message": "Human readable message",
            "details": {...},
            "trace_id": "unique-id-for-tracking"
        }
    }
    """
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)
    
    # Generate trace ID for logging
    import uuid
    trace_id = str(uuid.uuid4())
    
    if response is not None:
        # Standardize error response format
        error_data = {
            'error': {
                'code': getattr(exc, 'default_code', 'error'),
                'message': str(exc),
                'trace_id': trace_id
            }
        }
        
        # Add details if available
        if hasattr(exc, 'detail'):
            error_data['error']['details'] = exc.detail
        
        response.data = error_data
        
        # Log the error
        logger.error(
            f"API Error [{trace_id}]: {exc}",
            exc_info=True,
            extra={
                'trace_id': trace_id,
                'view': context.get('view'),
                'request': context.get('request'),
            }
        )
    else:
        # Handle non-DRF exceptions
        logger.error(
            f"Unhandled Exception [{trace_id}]: {exc}",
            exc_info=True,
            extra={
                'trace_id': trace_id,
                'view': context.get('view'),
                'request': context.get('request'),
            }
        )
        
        response = Response(
            {
                'error': {
                    'code': 'internal_error',
                    'message': 'An internal error occurred. Please contact support.',
                    'trace_id': trace_id
                }
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
    
    return response

# Custom exceptions
class TTSGenerationError(APIException):
    status_code = 503
    default_detail = 'TTS service is temporarily unavailable'
    default_code = 'tts_unavailable'

class ASRTranscriptionError(APIException):
    status_code = 503
    default_detail = 'ASR service is temporarily unavailable'
    default_code = 'asr_unavailable'

class ModelNotLoadedError(APIException):
    status_code = 503
    default_detail = 'Required ML model is not loaded'
    default_code = 'model_not_loaded'