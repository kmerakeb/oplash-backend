# learning/asr/utils_improved.py
"""
Improved ASR Utilities with Validation and Error Handling
==========================================================
Replace the existing learning/asr/utils.py with this version.
"""
import os
import torch
import librosa
import logging
import tempfile
from typing import Optional, Tuple, Dict
from django.core.exceptions import ValidationError
from django.conf import settings

logger = logging.getLogger(__name__)

# Configuration
MAX_AUDIO_DURATION_SECONDS = getattr(settings, 'MAX_AUDIO_DURATION_SECONDS', 60)
MIN_AUDIO_DURATION_SECONDS = 0.5
ALLOWED_SAMPLE_RATES = [8000, 16000, 22050, 44100, 48000]
TARGET_SAMPLE_RATE = 16000  # Wav2Vec2 standard

# Maximum file size (10MB)
MAX_AUDIO_FILE_SIZE = 10 * 1024 * 1024


def validate_audio_file(audio_file_path: str) -> bool:
    """
    Validate audio file before processing.
    
    Args:
        audio_file_path: Path to audio file
        
    Returns:
        bool: True if validation passes
        
    Raises:
        ValidationError: If validation fails
    """
    # Check file exists
    if not os.path.exists(audio_file_path):
        raise ValidationError(f"Audio file not found: {audio_file_path}")
    
    # Check file size
    file_size = os.path.getsize(audio_file_path)
    if file_size == 0:
        raise ValidationError("Audio file is empty")
    
    if file_size > MAX_AUDIO_FILE_SIZE:
        raise ValidationError(
            f"Audio file too large ({file_size / 1024 / 1024:.2f}MB). "
            f"Maximum allowed: {MAX_AUDIO_FILE_SIZE / 1024 / 1024:.0f}MB"
        )
    
    # Check file extension
    _, ext = os.path.splitext(audio_file_path)
    allowed_extensions = ['.wav', '.mp3', '.ogg', '.flac', '.m4a']
    if ext.lower() not in allowed_extensions:
        raise ValidationError(
            f"Unsupported audio format: {ext}. "
            f"Supported: {', '.join(allowed_extensions)}"
        )
    
    try:
        # Try to load audio to validate it's a real audio file
        duration = librosa.get_duration(path=audio_file_path)
        
        # Check duration
        if duration < MIN_AUDIO_DURATION_SECONDS:
            raise ValidationError(
                f"Audio too short ({duration:.2f}s). "
                f"Minimum: {MIN_AUDIO_DURATION_SECONDS}s"
            )
        
        if duration > MAX_AUDIO_DURATION_SECONDS:
            raise ValidationError(
                f"Audio too long ({duration:.2f}s). "
                f"Maximum: {MAX_AUDIO_DURATION_SECONDS}s"
            )
        
    except librosa.LibrosaError as e:
        raise ValidationError(f"Invalid audio file: {str(e)}")
    except Exception as e:
        raise ValidationError(f"Error validating audio file: {str(e)}")
    
    return True


def load_and_preprocess_audio(
    audio_file_path: str,
    target_sr: int = TARGET_SAMPLE_RATE
) -> Tuple[torch.Tensor, int]:
    """
    Load and preprocess audio file for ASR.
    
    Args:
        audio_file_path: Path to audio file
        target_sr: Target sample rate (default: 16000)
        
    Returns:
        Tuple of (audio_array, sample_rate)
        
    Raises:
        RuntimeError: If audio loading fails
    """
    try:
        # Load audio with target sample rate
        speech_array, sampling_rate = librosa.load(
            audio_file_path,
            sr=target_sr,
            mono=True  # Convert to mono if stereo
        )
        
        # Normalize audio to [-1, 1] range
        if speech_array.max() > 1.0 or speech_array.min() < -1.0:
            speech_array = speech_array / max(abs(speech_array.max()), abs(speech_array.min()))
        
        logger.debug(
            f"Audio loaded: duration={len(speech_array)/sampling_rate:.2f}s, "
            f"sample_rate={sampling_rate}Hz"
        )
        
        return speech_array, sampling_rate
        
    except Exception as e:
        logger.error(f"Failed to load audio: {e}", exc_info=True)
        raise RuntimeError(f"Failed to load audio file: {str(e)}")


def transcribe_audio_file(
    audio_file: str,
    script: str = "kabyle"
) -> Tuple[str, Dict]:
    """
    Transcribe audio file using appropriate ASR model.
    
    Args:
        audio_file: Path to audio file or file-like object
        script: Script/dialect to use ('kabyle', 'tifinagh')
        
    Returns:
        Tuple of (transcription, metadata)
        
    Raises:
        ValidationError: If input validation fails
        RuntimeError: If ASR model not available or transcription fails
    """
    from .model_manager import get_asr_manager
    
    # Handle file-like objects
    if hasattr(audio_file, 'read'):
        # It's a file object, save to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_file:
            tmp_file.write(audio_file.read())
            audio_file_path = tmp_file.name
        temp_file_created = True
    else:
        audio_file_path = audio_file
        temp_file_created = False
    
    try:
        # Validate audio file
        validate_audio_file(audio_file_path)
        
        # Get ASR manager
        manager = get_asr_manager()
        
        # Get model and processor
        processor, model = manager.get_model(script)
        
        if processor is None or model is None:
            error_msg = (
                f"ASR model for '{script}' is not available. "
                "The service may be starting up or the model may not be installed."
            )
            logger.error(f"ASR transcription failed: model not loaded for '{script}'")
            raise RuntimeError(error_msg)
        
        # Load and preprocess audio
        speech_array, sampling_rate = load_and_preprocess_audio(audio_file_path)
        
        logger.info(
            f"Transcribing audio: script={script}, duration={len(speech_array)/sampling_rate:.2f}s"
        )
        
        # Prepare input
        input_values = processor(
            speech_array,
            return_tensors="pt",
            sampling_rate=sampling_rate
        ).input_values
        
        # Move to appropriate device
        device = manager.get_device()
        if device == 'cuda':
            input_values = input_values.cuda()
        elif device == 'mps':
            input_values = input_values.to('mps')
        
        # Perform inference
        with torch.no_grad():
            logits = model(input_values).logits
        
        # Decode
        predicted_ids = torch.argmax(logits, dim=-1)
        transcription = processor.batch_decode(predicted_ids)[0]
        
        # Clean up transcription
        transcription = transcription.strip()
        
        # Prepare metadata
        metadata = {
            'script': script,
            'audio_duration': len(speech_array) / sampling_rate,
            'sample_rate': sampling_rate,
            'device': device,
            'text_length': len(transcription),
            'success': True
        }
        
        logger.info(
            f"Transcription completed: script={script}, "
            f"text_length={len(transcription)}, "
            f"duration={metadata['audio_duration']:.2f}s"
        )
        
        return transcription, metadata
        
    except ValidationError as e:
        logger.warning(f"Audio validation failed: {e}")
        raise
        
    except Exception as e:
        logger.error(f"ASR transcription failed: {e}", exc_info=True)
        raise RuntimeError(f"Failed to transcribe audio: {str(e)}")
        
    finally:
        # Clean up temp file if created
        if temp_file_created and os.path.exists(audio_file_path):
            try:
                os.remove(audio_file_path)
                logger.debug(f"Cleaned up temp audio file: {audio_file_path}")
            except OSError as e:
                logger.warning(f"Failed to clean up temp file: {e}")


def transcribe_kabyle(audio_file: str) -> str:
    """
    Transcribe using Kabyle ASR model.
    Simplified interface for backwards compatibility.
    
    Args:
        audio_file: Path to audio file
        
    Returns:
        str: Transcription text
        
    Raises:
        RuntimeError: If transcription fails
    """
    transcription, _ = transcribe_audio_file(audio_file, script='kabyle')
    return transcription


def transcribe_tifinagh(audio_file: str) -> str:
    """
    Transcribe using Tifinagh ASR model.
    Simplified interface for backwards compatibility.
    
    Args:
        audio_file: Path to audio file
        
    Returns:
        str: Transcription text
        
    Raises:
        RuntimeError: If transcription fails
    """
    transcription, _ = transcribe_audio_file(audio_file, script='tifinagh')
    return transcription


def batch_transcribe(
    audio_files: list,
    script: str = 'kabyle',
    max_batch_size: int = 10
) -> list:
    """
    Transcribe multiple audio files.
    
    Args:
        audio_files: List of audio file paths
        script: Script/dialect to use
        max_batch_size: Maximum files to process in one batch
        
    Returns:
        list: List of (transcription, metadata) tuples
    """
    if len(audio_files) > max_batch_size:
        logger.warning(
            f"Batch size ({len(audio_files)}) exceeds maximum ({max_batch_size}). "
            f"Processing first {max_batch_size} files."
        )
        audio_files = audio_files[:max_batch_size]
    
    results = []
    
    for i, audio_file in enumerate(audio_files):
        try:
            logger.info(f"Processing batch file {i+1}/{len(audio_files)}")
            transcription, metadata = transcribe_audio_file(audio_file, script)
            results.append((transcription, metadata))
        except Exception as e:
            logger.error(f"Failed to transcribe file {i+1}: {e}")
            results.append((None, {'error': str(e), 'success': False}))
    
    return results


def get_supported_scripts() -> list:
    """
    Get list of supported scripts/dialects.
    
    Returns:
        list: List of supported script names
    """
    from .model_manager import get_asr_manager
    manager = get_asr_manager()
    return list(manager.SUPPORTED_DIALECTS.keys())


def check_asr_health() -> Dict:
    """
    Check health status of ASR models.
    
    Returns:
        dict: Health status for each dialect
    """
    from .model_manager import get_asr_manager
    manager = get_asr_manager()
    return manager.get_status()
