
# quiz_app/learning/asr/utils.py
import os
import torch
import librosa
import tempfile
from django.conf import settings
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

KABYLE_MODEL_DIR = os.path.join(settings.BASE_DIR, "learning", "asr", "asr_kabyle_final")
TIFINAGH_MODEL_DIR = os.path.join(settings.BASE_DIR, "learning", "asr", "asr_tifinagh_final")


def load_asr_model(model_dir, label=""):
    if not os.path.isdir(model_dir):
        print(f"[ASR] Model directory not found for '{label}': {model_dir}")
        return None, None

    try:
        processor = Wav2Vec2Processor.from_pretrained(model_dir)
        model = Wav2Vec2ForCTC.from_pretrained(model_dir)
        model.eval()
        return processor, model
    except Exception as e:
        print(f"[ASR] Failed to load model '{label}' from {model_dir}: {e}")
        return None, None

# Load both models with fallback safety
# processor_kabyle, model_kabyle = load_asr_model(KABYLE_MODEL_DIR, label="kabyle")
# print(f"[ASR] Loaded Kabyle model: {processor_kabyle is not None}, Tifinagh model: {processor_kabyle is not None}")
# processor_tifinagh, model_tifinagh = load_asr_model(TIFINAGH_MODEL_DIR, label="tifinagh")
# print(f"[ASR] Loaded Tifinagh model: {processor_kabyle is not None}, Tifinagh model: {processor_tifinagh is not None}")

try:
    processor_kabyle, model_kabyle = load_asr_model(KABYLE_MODEL_DIR, label="kabyle")
except Exception as e:
    print(f"[ASR] Kabyle model load failed: {e}")
    processor_kabyle, model_kabyle = None, None

try:
    processor_tifinagh, model_tifinagh = load_asr_model(TIFINAGH_MODEL_DIR, label="tifinagh")
except Exception as e:
    print(f"[ASR] Tifinagh model load failed: {e}")
    processor_tifinagh, model_tifinagh = None, None



def transcribe_audio_file(audio_file, script="kabyle"):
    """
    Dispatches to the appropriate ASR engine based on the script preference.
    Supported scripts: 'kabyle', 'tifinagh'.
    """
    if script == "kabyle":
        return transcribe_kabyle(audio_file)
    elif script == "tifinagh":
        return transcribe_tifinagh(audio_file)
    raise ValueError(f"Unsupported script: {script}")


def transcribe_kabyle(audio_file):
    """
    Transcribe using Kabyle ASR model.
    """
    if not model_kabyle or not processor_kabyle:
        raise RuntimeError("Kabyle ASR model not loaded.")

    speech_array, sampling_rate = librosa.load(audio_file, sr=16000)
    input_values = processor_kabyle(speech_array, return_tensors="pt", sampling_rate=16000).input_values
    with torch.no_grad():
        logits = model_kabyle(input_values).logits
    predicted_ids = torch.argmax(logits, dim=-1)
    transcription = processor_kabyle.batch_decode(predicted_ids)[0]
    return transcription.strip()



def transcribe_tifinagh(audio_file):
    """
    Transcribe using Kabyle ASR model.
    """
    if not model_tifinagh or not processor_tifinagh:
        raise RuntimeError("Kabyle ASR model not loaded.")

    speech_array, sampling_rate = librosa.load(audio_file, sr=16000)
    input_values = processor_tifinagh(speech_array, return_tensors="pt", sampling_rate=16000).input_values
    with torch.no_grad():
        logits = model_tifinagh(input_values).logits
    predicted_ids = torch.argmax(logits, dim=-1)
    transcription = processor_tifinagh.batch_decode(predicted_ids)[0]
    return transcription.strip()

