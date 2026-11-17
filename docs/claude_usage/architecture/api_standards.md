---
version: 1.0
last_updated: 2026-11-12
owner: POH HMIS backend team
status: unverified
---

# API Standards — mu-backend-core

> Level 4 of `docs/claude_usage/ai_priority.md`. Authoritative for its topic; `engineering_context.md`
> only summarizes it. Read it when a level-1–3 doc points here, not by default.

> _Written by setup from the code — unverified._

- **Prefixes and versions:** CARE `/api/v1/…`; POH `/api/hmis/…` (unversioned); patient mobile
  `/api/hmis/mobile/api/v1/…` (trailing slash optional, the app's own envelope); legacy
  `/api/care_emergency/…` (three app-server routes, removed once that server moves to `/api/hmis/`).
- **Requests:** JSON. POH input is parsed by Pydantic specs (`hmis/specs.py`), CARE input by its resource specs
  (`care/emr/resources/`). Document uploads are multipart.
- **Errors:** CARE viewsets and POH views (`EmergencyAPIView`) return
  `{"errors": [{"type": "<code>", "msg": "<message>"}]}` through `emr_exception_handler`
  (`care/emr/api/viewsets/base.py`): Pydantic validation errors as `{"errors": [...]}` with 400, not found as
  `object_not_found` with 404. Other DRF views use DRF's default `{"detail": ...}` (`config/exception_handler.py`).
  Mobile auth failures are 401 with `WWW-Authenticate` (the app refreshes its token only on a 401).
- **Pagination:** limit/offset (`CareLimitOffsetPagination`): `{"count", "results"}`, default 14, max 200.
- **Auth on a request:** staff `Authorization: Bearer <JWT>`; API clients `X-API-Key: poh_…` or
  `Authorization: api-key …`; mobile patients a bearer token of their own token type.
- **Schema:** drf-spectacular OpenAPI at `/api/schema/`, `/swagger/`, `/redoc/` (outside production); the
  mobile contract is `hmis/mobile.openapi.json`.
- **Contract changes:** additive; `hmis_fe` is the only staff client, so a breaking change ships with its
  `hmis_fe` change. UNKNOWN: versioning policy for the mobile API.
