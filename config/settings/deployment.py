import base64
import json
import logging

import sentry_sdk
from authlib.jose import JsonWebKey
from django.core.exceptions import ImproperlyConfigured
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.logging import LoggingIntegration, ignore_logger
from sentry_sdk.integrations.redis import RedisIntegration

from care.utils.jwks.generate_jwk import get_jwks_from_file

from .base import *  # noqa
from .base import APP_VERSION, DATABASES, TEMPLATES, env

# DATABASES
# ------------------------------------------------------------------------------
DATABASES["default"] = env.db("DATABASE_URL")
DATABASES["default"]["ATOMIC_REQUESTS"] = True
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=60)
# TLS to the database. "prefer" here because the dev box's Postgres container
# has no certificate; production.py defaults to "require".
DATABASES["default"].setdefault("OPTIONS", {})["sslmode"] = env(
    "DATABASE_SSLMODE", default="prefer"
)

# SECURITY
# ------------------------------------------------------------------------------
# A deployed app never runs on the development key or a placeholder: it
# signs sessions and every JWT, so a known key lets anyone forge a login.
KNOWN_SECRET_KEYS = {
    "",
    "CHANGE-ME",
    "123",
    "eXZQzOzx8gV38rDG0Z0fFZWweUGl3LwMZ9aTKqJiXQTI0nKMh0Z7sbHfqT8KFEnd",
}
MIN_SECRET_KEY_LENGTH = 32
SECRET_KEY = env("DJANGO_SECRET_KEY", default="")
if SECRET_KEY in KNOWN_SECRET_KEYS or len(SECRET_KEY) < MIN_SECRET_KEY_LENGTH:
    msg = (
        f"DJANGO_SECRET_KEY must be set to a random value of at least "
        f"{MIN_SECRET_KEY_LENGTH} characters"
    )
    raise ImproperlyConfigured(msg)
# Named hosts only: "*" accepts any Host header (cache poisoning, password
# reset links pointing at an attacker's host).
ALLOWED_HOSTS = env.json("DJANGO_ALLOWED_HOSTS", default=[])
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
    msg = 'DJANGO_ALLOWED_HOSTS must list the served hosts, and not "*"'
    raise ImproperlyConfigured(msg)
ENABLE_API_DOCS = env.bool("ENABLE_API_DOCS", default=False)
AUDIT_LOG_ENABLED = env.bool("AUDIT_LOG_ENABLED", default=True)
# https://docs.djangoproject.com/en/dev/ref/settings/#secure-proxy-ssl-header
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# https://docs.djangoproject.com/en/dev/ref/settings/#secure-ssl-redirect
SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)
# https://docs.djangoproject.com/en/dev/ref/settings/#session-cookie-secure
SESSION_COOKIE_SECURE = True
# https://docs.djangoproject.com/en/dev/ref/settings/#csrf-cookie-secure
CSRF_COOKIE_SECURE = True
# https://docs.djangoproject.com/en/dev/topics/security/#ssl-https
# https://docs.djangoproject.com/en/dev/ref/settings/#secure-hsts-seconds
# Short on the dev box; production.py defaults to a year.
SECURE_HSTS_SECONDS = env.int("DJANGO_SECURE_HSTS_SECONDS", default=60)
# https://docs.djangoproject.com/en/dev/ref/settings/#secure-hsts-include-subdomains
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool(
    "DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", default=True
)
# https://docs.djangoproject.com/en/dev/ref/settings/#secure-hsts-preload
SECURE_HSTS_PRELOAD = env.bool("DJANGO_SECURE_HSTS_PRELOAD", default=True)
# https://docs.djangoproject.com/en/dev/ref/middleware/#x-content-type-options-nosniff
SECURE_CONTENT_TYPE_NOSNIFF = env.bool(
    "DJANGO_SECURE_CONTENT_TYPE_NOSNIFF", default=True
)
# https://github.com/adamchainz/django-cors-headers#cors_allowed_origins-sequencestr
CORS_ALLOWED_ORIGINS = env.json("CORS_ALLOWED_ORIGINS", default=[])
CORS_ALLOWED_ORIGIN_REGEXES = env.json("CORS_ALLOWED_ORIGIN_REGEXES", default=[])

# TEMPLATES
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#templates
TEMPLATES[-1]["OPTIONS"]["loaders"] = [  # type: ignore[index]
    (
        "django.template.loaders.cached.Loader",
        [
            "django.template.loaders.filesystem.Loader",
            "django.template.loaders.app_directories.Loader",
        ],
    )
]

# EMAIL
# ------------------------------------------------------------------------------
EMAIL_USE_TLS = True

# LOGGING
# ------------------------------------------------------------------------------
# https://docs.djangoproject.com/en/dev/ref/settings/#logging
# See https://docs.djangoproject.com/en/dev/topics/logging for
# more details on how to customize your logging configuration.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": True,
    "formatters": {
        "verbose": {
            "format": "%(levelname)s %(asctime)s %(module)s "
            "%(process)d %(thread)d %(message)s"
        }
    },
    "handlers": {
        "console": {
            "level": "DEBUG",
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        }
    },
    "root": {"level": env("DJANGO_LOG_LEVEL", default="INFO"), "handlers": ["console"]},
    "loggers": {
        # SQL is only logged at DEBUG, and only while DJANGO_DEBUG is on.
        "django.db.backends": {
            "level": env("DJANGO_DB_LOG_LEVEL", default="ERROR"),
            "handlers": ["console"],
            "propagate": False,
        },
        # Errors logged by the SDK itself
        "sentry_sdk": {"level": "ERROR", "handlers": ["console"], "propagate": False},
    },
}

# Sentry
# ------------------------------------------------------------------------------
# https://docs.sentry.io/platforms/python/guides/django/configuration/
if SENTRY_DSN := env("SENTRY_DSN", default=""):
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        release=APP_VERSION,
        environment=env("SENTRY_ENVIRONMENT", default="deployment-unknown"),
        traces_sample_rate=env.float("SENTRY_TRACES_SAMPLE_RATE", default=0),
        profiles_sample_rate=env.float("SENTRY_PROFILES_SAMPLE_RATE", default=0),
        integrations=[
            LoggingIntegration(
                event_level=env.int("SENTRY_EVENT_LEVEL", default=logging.ERROR)
            ),
            DjangoIntegration(),
            CeleryIntegration(monitor_beat_tasks=True),
            RedisIntegration(),
        ],
    )
    ignore_logger("django.security.DisallowedHost")

# SMS API KEYS
# Off unless set: base.py has USE_SMS = False and staging/production turn it on.
USE_SMS = env.bool("USE_SMS", default=False)
SMS_BACKEND = env("SMS_BACKEND", default="care.utils.sms.backend.sns.SnsBackend")
SNS_ACCESS_KEY = env("SNS_ACCESS_KEY", default="")
SNS_SECRET_KEY = env("SNS_SECRET_KEY", default="")
SNS_REGION = env("SNS_REGION", default="ap-south-1")
SNS_ROLE_BASED_MODE = env.bool("SNS_ROLE_BASED_MODE", default=False)

# FoxxSMS (SMS_BACKEND=care.utils.sms.backend.foxsms.FoxSmsBackend)
FOX_SMS_BASE_URL = env("FOX_SMS_BASE_URL", default="")
FOX_SMS_USER = env("FOX_SMS_USER", default="")
FOX_SMS_API_KEY = env("FOX_SMS_API_KEY", default="")
FOX_SMS_SENDER_ID = env("FOX_SMS_SENDER_ID", default="")
FOX_SMS_TIMEOUT = env.int("FOX_SMS_TIMEOUT", default=15)

# open id connect
JWKS = JsonWebKey.import_key_set(
    json.loads(
        base64.b64decode(env("JWKS_BASE64", default=get_jwks_from_file(BASE_DIR)))  # noqa F405
    )
)
