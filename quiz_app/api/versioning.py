# quiz_app/api/versioning.py (NEW FILE)
from rest_framework.versioning import URLPathVersioning

class APIVersioning(URLPathVersioning):
    """Custom API versioning."""
    default_version = 'v1'
    allowed_versions = ['v1', 'v2']
    version_param = 'version'

# Update settings.py
REST_FRAMEWORK = {
    # ... existing config
    'DEFAULT_VERSIONING_CLASS': 'quiz_app.api.versioning.APIVersioning',
}