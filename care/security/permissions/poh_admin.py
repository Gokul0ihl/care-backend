"""POH desk administration: merging duplicate patients and managing API keys.

Each action has its own code, so a role can be given one without the other
and none of them borrows a permission meant for something else.
"""

import enum

from care.security.permissions.constants import Permission, PermissionContext
from care.security.roles.role import ADMIN_ROLE, FACILITY_ADMIN_ROLE


class POHAdminPermissions(enum.Enum):
    can_merge_patients = Permission(
        "Can merge duplicate patients",
        "Merge a duplicate patient record into the record that is kept",
        PermissionContext.FACILITY,
        # The desk supervisors who could merge before this code existed.
        [FACILITY_ADMIN_ROLE, ADMIN_ROLE],
    )
    can_manage_api_keys = Permission(
        "Can manage API keys",
        "Create, list and revoke API keys for clients such as the mobile app",
        PermissionContext.FACILITY,
        # No role by default: only superusers, as before. Grant it to a role
        # deliberately; a key holder can mint keys for any staff user.
        [],
    )
