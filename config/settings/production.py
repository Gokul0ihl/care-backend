from .deployment import *  # noqa

REST_FRAMEWORK["DEFAULT_AUTHENTICATION_CLASSES"] = (  # noqa F405
    "config.authentication.CustomJWTAuthentication",
    "hmis.api_keys.ApiKeyAuthentication",
)

IS_PRODUCTION = True
USE_SMS = env.bool("USE_SMS", default=True)  # noqa F405

# Production holds real patient data: the database connection is encrypted
# and the API docs are never served.
DATABASES["default"]["OPTIONS"]["sslmode"] = env(  # noqa F405
    "DATABASE_SSLMODE", default="require"
)
ENABLE_API_DOCS = False
SECURE_HSTS_SECONDS = env.int("DJANGO_SECURE_HSTS_SECONDS", default=31536000)  # noqa F405
