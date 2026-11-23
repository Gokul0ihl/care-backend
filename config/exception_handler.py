from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.fields import get_error_detail
from rest_framework.views import exception_handler as drf_exception_handler

from config.errors import add_envelope, internal_error_response


def exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        exc = DRFValidationError(detail={"detail": get_error_detail(exc)[0]})

    response = drf_exception_handler(exc, context)
    if response is None:
        # DEBUG keeps Django's traceback page for local development.
        return None if settings.DEBUG else internal_error_response(exc, context)
    return add_envelope(response, exc)
