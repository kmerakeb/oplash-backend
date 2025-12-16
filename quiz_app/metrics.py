# quiz_app/metrics.py
from prometheus_client import Counter, Histogram, Gauge
import time

# API metrics
api_requests_total = Counter(
    'api_requests_total',
    'Total API requests',
    ['method', 'endpoint', 'status']
)

api_request_duration = Histogram(
    'api_request_duration_seconds',
    'API request duration',
    ['method', 'endpoint']
)

# TTS metrics
tts_generations_total = Counter(
    'tts_generations_total',
    'Total TTS generations',
    ['speaker', 'variant', 'status']
)

tts_generation_duration = Histogram(
    'tts_generation_duration_seconds',
    'TTS generation duration'
)

# ASR metrics
asr_transcriptions_total = Counter(
    'asr_transcriptions_total',
    'Total ASR transcriptions',
    ['dialect', 'status']
)

asr_transcription_duration = Histogram(
    'asr_transcription_duration_seconds',
    'ASR transcription duration'
)

# Model status metrics
models_loaded = Gauge(
    'models_loaded',
    'ML models loaded status',
    ['model_type', 'model_name']
)

# Database metrics
db_connections_active = Gauge(
    'db_connections_active',
    'Active database connections'
)

# Cache metrics
cache_hits_total = Counter(
    'cache_hits_total',
    'Total cache hits'
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total cache misses'
)