"""The API's error envelope and its typed errors.

Every error response carries, at the top level:

    error_code   machine code clients branch on (e.g. "VALIDATION_ERROR")
    message      one human-readable sentence; may change, never parse it
    status_code  the HTTP status, repeated in the body

The older keys each handler already returned (``errors``, ``detail`` and the
mobile app's ``status``) are kept beside them until the frontends move to the
new keys, so adding the envelope breaks no client.

A new failure mode gets a new ``AppError`` subclass with its own error_code,
not an inline exception with a hand-written body: the type is what makes it
testable and greppable.
"""

import logging

from django.http import Http404
from pydantic import ValidationError as PydanticValidationError
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import set_rollback

logger = logging.getLogger(__name__)


class AppError(exceptions.APIException):
    error_code = "APP_ERROR"
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "The request could not be completed"


class ServiceUnavailableError(AppError):
    error_code = "SERVICE_UNAVAILABLE"
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "This service is not available right now"


# DRF's own exceptions, by default_code. Anything unlisted uses its
# default_code upper-cased.
DRF_ERROR_CODES = {
    "invalid": "VALIDATION_ERROR",
    "parse_error": "PARSE_ERROR",
    "authentication_failed": "AUTHENTICATION_FAILED",
    "not_authenticated": "NOT_AUTHENTICATED",
    "permission_denied": "PERMISSION_DENIED",
    "not_found": "NOT_FOUND",
    "method_not_allowed": "METHOD_NOT_ALLOWED",
    "not_acceptable": "NOT_ACCEPTABLE",
    "unsupported_media_type": "UNSUPPORTED_MEDIA_TYPE",
    "throttled": "THROTTLED",
    "error": "APP_ERROR",
}

INTERNAL_ERROR_MESSAGE = "Something went wrong. Try again or contact support."


def error_code(exc):
    if isinstance(exc, PydanticValidationError):
        return "VALIDATION_ERROR"
    if isinstance(exc, Http404):
        return "NOT_FOUND"
    code = getattr(exc, "error_code", None)
    if code:
        return code
    default = getattr(exc, "default_code", "error")
    return DRF_ERROR_CODES.get(default, str(default).upper())


def first_message(detail):
    """The first human-readable message in a DRF detail, a Pydantic error
    list or one of the existing error bodies."""
    if isinstance(detail, dict):
        for key in ("message", "msg", "detail"):
            if isinstance(detail.get(key), str):
                return detail[key]
        if "errors" in detail:
            return first_message(detail["errors"])
        detail = next(iter(detail.values()), "")
    if isinstance(detail, list):
        detail = detail[0] if detail else ""
    if isinstance(detail, (dict, list)):
        return first_message(detail)
    return str(detail)


def exception_message(exc):
    if isinstance(exc, PydanticValidationError):
        errors = exc.errors()
        return errors[0]["msg"] if errors else "Invalid request"
    if isinstance(exc, Http404):
        return exc.args[0] if exc.args else "Not found"
    detail = getattr(exc, "detail", None)
    return first_message(detail) if detail is not None else str(exc)


def add_envelope(response, exc):
    """Adds error_code, message and status_code to an error response, keeping
    its existing keys. A list body (DRF's ValidationError("...") on the
    default handler) is left as it is, since wrapping it would change its
    shape for the clients that read it."""
    if response is None or response.status_code < status.HTTP_400_BAD_REQUEST:
        return response
    if not isinstance(response.data, dict):
        return response
    response.data.setdefault("error_code", error_code(exc))
    response.data.setdefault("message", exception_message(exc) or "Request failed")
    response.data["status_code"] = response.status_code
    return response


def internal_error_response(exc, context):
    """An unhandled exception: logged with its traceback (Sentry picks it up
    from the log), rolled back like DRF does, and answered with a generic
    envelope, so no stack trace, SQL or path reaches the client."""
    view = context.get("view") if context else None
    logger.exception(
        "Unhandled API error in %s", type(view).__name__ if view else "unknown view"
    )
    set_rollback()
    return Response(
        {
            "error_code": "INTERNAL_ERROR",
            "message": INTERNAL_ERROR_MESSAGE,
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
