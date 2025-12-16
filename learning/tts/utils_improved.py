# learning/tts/utils_improved.py
"""
Improved TTS Utilities with Security and Validation
===================================================
Replace the existing learning/tts/utils.py with this version.
"""
import os
import re
import tempfile
import logging
from typing import Optional, Tuple
from django.core.exceptions import ValidationError
from django.conf import settings

logger = logging.getLogger(__name__)

# Configuration
MAX_TTS_TEXT_LENGTH = getattr(settings, 'MAX_TTS_TEXT_LENGTH', 5000)
ALLOWED_SPEAKERS = {'yan', 'female1', 'female2'}  # Update based on your speakers
ALLOWED_VARIANTS = {'shi', 'kab', 'tzm'}  # Update based on your language variants

# Dangerous patterns to block
DANGEROUS_PATTERNS = [
    r'<script',
    r'</script',
    r'javascript:',
    r'onerror=',
    r'onclick=',
    r'onload=',
    r'<iframe',
    r'eval\(',
]


def validate_tts_input(text: str, speaker: str, variant: str) -> bool:
    """
    Validate TTS input parameters for security and correctness.
    
    Args:
        text: Text to convert to speech
        speaker: Speaker voice identifier
        variant: Language variant
        
    Returns:
        bool: True if validation passes
        
    Raises:
        ValidationError: If any validation fails
    """
    # Validate text
    if not text or not isinstance(text, str):
        raise ValidationError("Text must be a non-empty string")
    
    if len(text.strip()) == 0:
        raise ValidationError("Text cannot be empty or only whitespace")
    
    if len(text) > MAX_TTS_TEXT_LENGTH:
        raise ValidationError(
            f"Text exceeds maximum length of {MAX_TTS_TEXT_LENGTH} characters. "
            f"Current length: {len(text)}"
        )
    
    # Validate speaker
    if not speaker or not isinstance(speaker, str):
        raise ValidationError("Speaker must be a non-empty string")
    
    if speaker not in ALLOWED_SPEAKERS:
        raise ValidationError(
            f"Invalid speaker '{speaker}'. Must be one of: {', '.join(ALLOWED_SPEAKERS)}"
        )
    
    # Validate variant
    if not variant or not isinstance(variant, str):
        raise ValidationError("Variant must be a non-empty string")
    
    if variant not in ALLOWED_VARIANTS:
        raise ValidationError(
            f"Invalid variant '{variant}'. Must be one of: {', '.join(ALLOWED_VARIANTS)}"
        )
    
    # Check for dangerous patterns (potential injection attacks)
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            logger.warning(f"Blocked potentially dangerous content: pattern '{pattern}' found")
            raise ValidationError(
                "Text contains potentially dangerous content and cannot be processed"
            )
    
    # Check for null bytes (can cause issues in C libraries)
    if '\x00' in text:
        raise ValidationError("Text contains null bytes which are not allowed")
    
    return True


def normalize_tamazight_text(text: str) -> str:
    """
    Normalize Tamazight text for TTS processing.
    
    Args:
        text: Raw text input
        
    Returns:
        str: Normalized text safe for TTS
    """
    # Replace newlines with periods for natural pauses
    text = text.replace("\n", ". ")
    text = text.replace("\r", "")
    
    # Replace problematic punctuation with commas
    text = text.replace("(", ",").replace(")", ",")
    text = text.replace('"', ",").replace("'", ",")
    text = text.replace(";", ",")
    
    # Replace hyphens with spaces (unless between numbers)
    text = re.sub(r'(?<!\d)-(?!\d)', ' ', text)
    
    # Remove multiple consecutive spaces
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    # Optionally convert numbers to words (if library available)
    # from snfl_imdann import TifinaghNumberConverter
    # text = re.sub(r"\d+", lambda x: TifinaghNumberConverter.convert(int(x.group(0))), text)
    
    return text


def generate_tts_audio(
    text: str, 
    speaker: str = "yan", 
    variant: str = "shi", 
    output_filename: Optional[str] = None
) -> Tuple[str, dict]:
    """
    Generate TTS audio with comprehensive error handling and validation.
    
    Args:
        text: Text to convert to speech
        speaker: Speaker voice to use (default: 'yan')
        variant: Language variant (default: 'shi')
        output_filename: Optional output path (creates temp file if None)
        
    Returns:
        Tuple[str, dict]: (output_filename, metadata)
        
    Raises:
        ValidationError: If input validation fails
        RuntimeError: If TTS model is not available or generation fails
    """
    from .model_manager import get_tts_manager
    
    # Validate inputs
    try:
        validate_tts_input(text, speaker, variant)
    except ValidationError as e:
        logger.warning(f"TTS input validation failed: {e}")
        raise
    
    # Get TTS model manager
    manager = get_tts_manager()
    
    # Get model instance
    model = manager.get_model()
    if model is None:
        error_msg = (
            "TTS model is not available. The service may be starting up or "
            "experiencing technical difficulties. Please try again later."
        )
        logger.error("TTS generation failed: model not loaded")
        raise RuntimeError(error_msg)
    
    # Normalize text
    normalized_text = normalize_tamazight_text(text)
    
    # Create output filename if not provided
    if not output_filename:
        # Use secure temp file creation
        fd, output_filename = tempfile.mkstemp(
            suffix='.wav',
            prefix=f'tts_{speaker}_{variant}_',
            dir=getattr(settings, 'TTS_TEMP_DIR', None)
        )
        os.close(fd)  # Close file descriptor, TTS will overwrite
    
    # Ensure output directory exists
    output_dir = os.path.dirname(output_filename)
    if output_dir and not os.path.exists(output_dir):
        try:
            os.makedirs(output_dir, mode=0o755)
        except OSError as e:
            logger.error(f"Failed to create output directory {output_dir}: {e}")
            raise RuntimeError(f"Cannot create output directory: {e}")
    
    try:
        logger.info(
            f"Generating TTS audio: speaker={speaker}, variant={variant}, "
            f"text_length={len(text)}, device={manager.get_device()}"
        )
        
        # Generate audio
        model.tts_to_file(
            text=normalized_text,
            file_path=output_filename,
            speaker=speaker,
            language=variant
        )
        
        # Verify output file was created and has content
        if not os.path.exists(output_filename):
            raise RuntimeError("TTS generation failed: output file not created")
        
        file_size = os.path.getsize(output_filename)
        if file_size == 0:
            raise RuntimeError("TTS generation failed: output file is empty")
        
        # Prepare metadata
        metadata = {
            'speaker': speaker,
            'variant': variant,
            'text_length': len(text),
            'normalized_text_length': len(normalized_text),
            'file_size': file_size,
            'device': manager.get_device(),
            'success': True
        }
        
        logger.info(f"TTS audio generated successfully: {output_filename} ({file_size} bytes)")
        
        return output_filename, metadata
        
    except Exception as e:
        logger.error(f"TTS generation failed: {e}", exc_info=True)
        
        # Clean up on error
        if output_filename and os.path.exists(output_filename):
            try:
                os.remove(output_filename)
                logger.debug(f"Cleaned up failed TTS output: {output_filename}")
            except OSError as cleanup_error:
                logger.warning(f"Failed to clean up output file: {cleanup_error}")
        
        # Re-raise as RuntimeError with user-friendly message
        raise RuntimeError(f"Failed to generate audio: {str(e)}")


def cleanup_temp_tts_files(max_age_hours: int = 24) -> int:
    """
    Clean up old temporary TTS files.
    Should be run periodically via Celery task.
    
    Args:
        max_age_hours: Maximum age in hours for temp files
        
    Returns:
        int: Number of files deleted
    """
    import time
    
    temp_dir = getattr(settings, 'TTS_TEMP_DIR', tempfile.gettempdir())
    if not os.path.exists(temp_dir):
        logger.warning(f"TTS temp directory does not exist: {temp_dir}")
        return 0
    
    current_time = time.time()
    max_age_seconds = max_age_hours * 3600
    deleted_count = 0
    
    try:
        for filename in os.listdir(temp_dir):
            if not filename.startswith('tts_') or not filename.endswith('.wav'):
                continue
            
            filepath = os.path.join(temp_dir, filename)
            
            if not os.path.isfile(filepath):
                continue
            
            try:
                # Check file age
                file_age = current_time - os.path.getmtime(filepath)
                
                if file_age > max_age_seconds:
                    os.remove(filepath)
                    deleted_count += 1
                    logger.debug(f"Deleted old TTS file: {filename}")
                    
            except Exception as e:
                logger.warning(f"Failed to delete {filepath}: {e}")
        
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old TTS temp files")
        
        return deleted_count
        
    except Exception as e:
        logger.error(f"Error during TTS temp file cleanup: {e}", exc_info=True)
        return deleted_count


# For backwards compatibility with existing code
def generate_tts_audio_simple(text: str, speaker: str = "yan", variant: str = "shi") -> str:
    """
    Simplified TTS generation that returns only the filename.
    For backwards compatibility with existing code.
    
    Args:
        text: Text to convert to speech
        speaker: Speaker voice to use
        variant: Language variant
        
    Returns:
        str: Path to generated audio file
        
    Raises:
        ValidationError: If input validation fails
        RuntimeError: If TTS generation fails
    """
    filename, _ = generate_tts_audio(text, speaker, variant)
    return filename
