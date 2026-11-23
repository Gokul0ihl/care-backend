from .deployment import *  # noqa

# ALLOWED_HOSTS comes from DJANGO_ALLOWED_HOSTS (deployment.py); "*" is refused.

IS_PRODUCTION = True

USE_SMS = env.bool("USE_SMS", default=True)  # noqa F405
