import os

# Settings are instantiated at import time, so defaults must be set first.
_DEFAULTS = {
    "POSTGRES_USER": "test",
    "POSTGRES_PASSWORD": "test",
    "POSTGRES_DB": "test",
    "POSTGRES_HOST": "localhost",
    "POSTGRES_PORT": "5432",
    "SECRET_KEY": "test-webhook-secret",
    "JWT_SECRET_KEY": "test-jwt-secret",
    "JWT_ALGORITHM": "HS256",
    "ACCESS_TOKEN_EXPIRE_MINUTES": "30",
}

for key, value in _DEFAULTS.items():
    os.environ.setdefault(key, value)
