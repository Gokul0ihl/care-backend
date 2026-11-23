"""Permission checks for POH code: always by permission code, never by role
name, since roles are data an admin can rename."""

from care.security.authorization.base import AuthorizationHandler


def has_permission(user, facility, permission):
    """The permission through any role the user holds in the facility (root
    organization or a department), or in any facility when facility is None.
    Superusers have every permission."""
    return AuthorizationHandler().check_permission_in_facility_organization(
        [permission], user, facility=facility
    )
