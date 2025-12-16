# ai_tutor/tts_service.py
from TTS.api import TTS
import tempfile
import os


# ai_tutor/tts_service.py
from TTS.api import TTS
from io import BytesIO
import numpy as np
import soundfile as sf

tts = TTS(model_name="tts_models/en/ljspeech/tacotron2-DDC", progress_bar=False)

def synthesize_speech(text):
    """Generate audio from text and return it as a BytesIO object (in-memory WAV)."""
    waveform = tts.tts(text)
    buffer = BytesIO()
    sf.write(buffer, waveform, samplerate=22050, format="WAV")
    buffer.seek(0)
    return buffer



# tts = TTS(model_name="tts_models/en/ljspeech/tacotron2-DDC", progress_bar=False)
# #tts=TTS(model_name="tts_models/multilingual/multi-dataset/xtts_v2")  # British-accented male/female
# #TTS(model_name="tts_models/en/multi-dataset/your_tts")  # multi-speaker support

# def synthesize_speech(text):
#     with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as fp:
#         tts.tts_to_file(text=text, file_path=fp.name)
#         return fp.name
# Clone from your audio
# tts.tts_to_file(
#     text="Hello, I am using a custom voice!",
#     speaker_wav="path_to_your_recording.wav",
#     language="en",
#     file_path="output.wav"
# )