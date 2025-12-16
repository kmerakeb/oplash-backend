import os

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME', 'quiz_app'),
        'USER': os.environ.get('DB_USER', 'quiz_user'),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '5432'),
        'CONN_MAX_AGE': int(os.environ.get('DB_CONN_MAX_AGE', 600)),
        'CONN_HEALTH_CHECKS': True,
        'ATOMIC_REQUESTS': True,  # <-- Add this line
        'OPTIONS': {
            'connect_timeout': int(os.environ.get('DB_CONNECT_TIMEOUT', 10)),
            'options': '-c statement_timeout={}'.format(
                os.environ.get('DB_STATEMENT_TIMEOUT', 30000)
            ),
            'keepalives': 1,
            'keepalives_idle': 30,
            'keepalives_interval': 10,
            'keepalives_count': 5,
        },
        'ATOMIC_REQUESTS': True,  # <-- add this
    }
}

if not os.environ.get('DEBUG', 'True') == 'True':
    DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True

# For production with pgBouncer
from django.conf import settings
if not settings.DEBUG:
    DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True


# Minimal router for default database
class DatabaseRouter:
    """
    All reads/writes go to 'default'.
    """
    def db_for_read(self, model, **hints):
        return 'default'

    def db_for_write(self, model, **hints):
        return 'default'

    def allow_relation(self, obj1, obj2, **hints):
        return True

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        return True