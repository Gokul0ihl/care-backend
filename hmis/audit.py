"""The POH audit trail: one AuditEvent per successful create, update or
delete through the desk and mobile APIs.

Recording is best-effort. It runs in its own savepoint and swallows its own
failure, so a hiccup in the audit write never fails or rolls back the user's
action; the failure is logged instead.
"""

import logging

from django.db import transaction
from rest_framework import status

from care.users.models import User
from hmis.models import AuditEvent

logger = logging.getLogger(__name__)

MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def actor_of(request):
    """The staff User, or None and a label for a mobile-app patient."""
    user = getattr(request, "user", None)
    if user is None or not getattr(user, "is_authenticated", False):
        return None, "anonymous"
    if isinstance(user, User):
        return user, user.username
    account = getattr(user, "account", None)
    if account is not None:
        # An id, never the patient's name or phone number.
        return None, f"patient_account:{account.pk}"
    return None, type(user).__name__


def entity_id_of(view, response):
    """The record the request acted on: the URL's id, else the id the
    response returned."""
    for value in (getattr(view, "kwargs", None) or {}).values():
        return str(value)
    data = getattr(response, "data", None)
    if isinstance(data, dict):
        inner = data.get("data") if isinstance(data.get("data"), dict) else data
        for key in ("id", "external_id"):
            if inner.get(key):
                return str(inner[key])
    return ""


def record(request, view, response):
    if (
        request.method not in MUTATING_METHODS
        or response.status_code >= status.HTTP_400_BAD_REQUEST
    ):
        return
    try:
        actor, label = actor_of(request)
        with transaction.atomic():
            AuditEvent.objects.create(
                actor=actor,
                actor_label=label[:150],
                action=f"{type(view).__name__}.{request.method.lower()}",
                entity_type=type(view).__module__.rsplit(".", 1)[-1],
                entity_id=entity_id_of(view, response)[:100],
                status_code=response.status_code,
            )
    except Exception:
        logger.exception(
            "audit.record_failed view=%s method=%s",
            type(view).__name__,
            request.method,
        )


class AuditedViewMixin:
    """Records every successful mutating request the view answers. A view
    that only reads through POST (a long id list in the body) sets
    audit_writes = False."""

    audit_writes = True

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        if self.audit_writes:
            record(request, self, response)
        return response
