#ai_tutor/whisper_service.py
import whisper
import tempfile
import os

# Load once
model = whisper.load_model("base")

def transcribe_audio_file(audio_file) -> str:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as tmp:
        for chunk in audio_file.chunks():
            tmp.write(chunk)
        temp_audio_path = tmp.name

    try:
        result = model.transcribe(temp_audio_path)
        return result.get("text", "").strip()
    except Exception as e:
        print(f"[Whisper Error] {e}")
        return "⚠️ Could not transcribe audio."
    finally:
        if os.path.exists(temp_audio_path):
            os.remove(temp_audio_path)
