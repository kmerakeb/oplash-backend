# quiz_app/throttles.py (NEW FILE)
from rest_framework.throttling import UserRateThrottle

class TTSGenerationThrottle(UserRateThrottle):
    """Throttle for TTS audio generation."""
    scope = 'tts_generation'

class ASRTranscriptionThrottle(UserRateThrottle):
    """Throttle for ASR transcription."""
    scope = 'asr_transcribe'

class FileUploadThrottle(UserRateThrottle):
    """Throttle for file uploads."""
    scope = 'file_upload'