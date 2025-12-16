# learning/asr/evaluator.py
from difflib import SequenceMatcher

def is_transcription_acceptable(expected, actual, script="kabyle", threshold=0.8):
    """
    Returns True if the transcription is acceptable.
    Uses simple similarity ratio.
    """
    if not expected or not actual:
        return False

    expected = expected.strip().lower()
    actual = actual.strip().lower()

    ratio = SequenceMatcher(None, expected, actual).ratio()
    return ratio >= threshold
