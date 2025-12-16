# learning/tts/utils.py (IMPROVED)
import re
from django.core.exceptions import ValidationError

MAX_TTS_TEXT_LENGTH = 5000  # Configurable
ALLOWED_SPEAKERS = {'yan', 'female1', 'female2'}  # Whitelist
ALLOWED_VARIANTS = {'shi', 'kab', 'tzm'}  # Whitelist

def validate_tts_input(text, speaker, variant):
    """Validate TTS input parameters."""
    if not text or not isinstance(text, str):
        raise ValidationError("Text must be a non-empty string")
    
    if len(text) > MAX_TTS_TEXT_LENGTH:
        raise ValidationError(
            f"Text exceeds maximum length of {MAX_TTS_TEXT_LENGTH} characters"
        )
    
    if speaker not in ALLOWED_SPEAKERS:
        raise ValidationError(f"Invalid speaker. Must be one of: {ALLOWED_SPEAKERS}")
    
    if variant not in ALLOWED_VARIANTS:
        raise ValidationError(f"Invalid variant. Must be one of: {ALLOWED_VARIANTS}")
    
    # Sanitize potential injection attempts
    dangerous_patterns = [r'<script', r'javascript:', r'onerror=']
    for pattern in dangerous_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            raise ValidationError("Text contains potentially dangerous content")
    
    return True

def generate_tts_audio(text, speaker="yan", variant="shi", output_filename=None):
    """Generate TTS audio with proper validation."""
    validate_tts_input(text, speaker, variant)
    
    normalized_text = normalize_tamazight_text(text)
    
    if not output_filename:
        # Use secure temp file creation
        import tempfile
        fd, output_filename = tempfile.mkstemp(suffix='.wav', prefix='tts_')
        os.close(fd)
    
    try:
        TTS_MODEL.tts_to_file(
            text=normalized_text,
            file_path=output_filename,
            speaker=speaker,
            language=variant
        )
        return output_filename
    except Exception as e:
        # Clean up on error
        if os.path.exists(output_filename):
            os.remove(output_filename)
        raise

# import tempfile
# import os
# import re
# import torch
# from django.conf import settings
# from TTS.api import TTS
# # from snfl_imdann import TifinaghNumberConverter  # Optional

# # --- Configuration ---
# MODEL_DIR = os.path.join(settings.BASE_DIR, "quiz_app/learning", "tts", "models", "coqui-vits")
# MODEL_PATH = os.path.join(MODEL_DIR, "checkpoint_390000.pth")
# CONFIG_PATH = os.path.join(MODEL_DIR, "config.json")
# SPEAKERS_PATH = os.path.join(MODEL_DIR, "speakers.pth")

# # Sanity check
# if not os.path.exists(MODEL_PATH):
#     raise FileNotFoundError(f"Model checkpoint not found at: {MODEL_PATH}")
# if not os.path.exists(CONFIG_PATH):
#     raise FileNotFoundError(f"Config not found at: {CONFIG_PATH}")
# if not os.path.exists(SPEAKERS_PATH):
#     raise FileNotFoundError(f"Speakers file not found at: {SPEAKERS_PATH}")

# # --- Load TTS Model ---
# DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
# TTS_MODEL = TTS(model_path=MODEL_PATH, config_path=CONFIG_PATH).to(DEVICE)

# # Load speakers.pth if not handled in config
# if hasattr(TTS_MODEL, "load_speaker_embedding"):
#     TTS_MODEL.load_speaker_embedding(SPEAKERS_PATH)
# elif hasattr(TTS_MODEL, "load_speakers"):  # fallback for older Coqui TTS versions
#     TTS_MODEL.load_speakers(SPEAKERS_PATH)
# else:
#     print("Warning: TTS model does not support manual speaker loading. Ensure your config.json references 'speakers.pth'.")

# # --- Text Normalization ---
# def normalize_tamazight_text(text):
#     text = text.replace("\n", ". ")
#     text = text.replace("(", ",").replace(")", ",").replace('"', ",").replace("'", ",")
#     text = text.replace(";", ",").replace("-", " ")
#     # text = re.sub(r"\d+", lambda x: TifinaghNumberConverter.convert(int(x.group(0))), text)
#     return text

# # --- Audio Generation ---
# def generate_tts_audio(text, speaker="yan", variant="shi", output_filename=None):
#     normalized_text = normalize_tamazight_text(text)

#     if not output_filename:
#         output_filename = os.path.join(tempfile.gettempdir(), f"tts_{speaker}_{variant}.wav")

#     TTS_MODEL.tts_to_file(
#         text=normalized_text,
#         file_path=output_filename,
#         speaker=speaker,
#         language=variant
#     )

#     return output_filename

