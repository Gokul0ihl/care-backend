---
version: 1.0
last_updated: 2026-11-12
owner: POH HMIS backend team
status: unverified
---

# Security Standards — mu-backend-core

> Level 4 of `docs/claude_usage/ai_priority.md`. Authoritative for its topic; `engineering_context.md`
> only summarizes it. Read it when a level-1–3 doc points here, not by default.

> _Written by setup from the code — unverified._

- **Staff auth:** simplejwt access/refresh tokens (`config/authentication.py`, `config/auth_views.py`),
  rate-limited login (`config/ratelimit.py`), MFA (`care/emr/utils/mfa.py`). JWKS from the `JWKS_BASE64`
  environment variable, falling back to a file (`care/utils/jwks/generate_jwk.py`).
- **API clients:** `hmis/api_keys.py` — random 256-bit keys with prefix `poh_`, stored as SHA-256 hashes,
  revocable. The patient app server acts through its own roles (`hmis/app_server.py`).
- **Patients (mobile):** `hmis/mobile_auth.py` — OTP-verified `PatientAccount`, a `PatientSession` checked on
  every request; reuse of an old refresh token after a 2-minute grace revokes the session. Patients are never
  Django users, and the staff authenticator rejects their tokens.
- **Permission model:** CARE permission codes (`care/security/permissions/`) assigned to roles and checked by
  `AuthorizationController` (`care/security/authorization/`) against facility / organization membership. Gate
  on codes, never role names.
- **Confidential patients:** statutory flags and break-glass (`hmis/restricted.py`). Masking runs in CARE's
  patient serialization hook, so any patient output must go through it or check `can_see_identity`.
- **Files:** private S3 bucket, presigned upload/download URLs, MIME allowlist (`hmis/constants.py`
  `DOCUMENT_MIME_TYPES`).
- **Secrets:** environment variables (keys listed in the repo's example env file; agents never open the real
  one) and server environment on EC2. Never in code or git.
- **Audit:** model-change audit via signals when `AUDIT_LOG_ENABLED`; merges (`PatientMerge`) and break-glass
  (`BreakGlassAccess`) keep their own rows.
- **Known risks:**
  - UNKNOWN: how the mobile OTP endpoints are rate-limited (no limiter found in `hmis/`).
  - `jwks.b64.txt` is tracked at the repo root. UNKNOWN: whether it holds private signing keys used outside
    local development (agents must not open it to check — ask the team).
  - The kit's CI security scans are not installed in this repo.
