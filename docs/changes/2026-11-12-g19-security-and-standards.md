# G19 security and code-standards changes — 2026-11-12

Branch `chore-g19-security-standards`, from `dev`. Measured against the G19 engineering kit
(`g19-standards/g19-engineering-kit/standards`). CI pipelines were out of scope and were not changed.

Each item says **what** was wrong, **how** it was fixed, and **where** the change is. Severity is the finding's,
from the G19 analysis of 2026-11-12. Decisions with real alternatives have an ADR in `docs/ADR/`.

**Base:** `dev` after the full care-modification history was brought in (all 103 commits, up to `77a1f52` of
2026-11-17 — access-control portal, branding, outreach end dates). The audit migration is therefore numbered
`0020`, after care-modification's `0019_merge_access_control_portal`.

---

## Critical / High

### 1. Fixed OTP `456123` — anyone could sign in as any patient
- **What:** With `USE_SMS=False` and `IS_PRODUCTION=False` (the deployed dev box), every OTP was `456123`, and the
  mobile `send_otp` response returned it.
- **How:** OTPs are always random and only ever texted. Without SMS, sending fails closed with
  `503 OTP_SMS_NOT_CONFIGURED` and stores nothing. SMS failures are `503 OTP_SMS_FAILED` and log only the error
  type, never the number. Local development defaults `USE_SMS=True` with the console SMS backend, so the code
  appears in the server console. (ADR-0004)
- **Where:**
  - `care/emr/api/otp_viewsets/login.py` — `send_otp`, `OTPSmsNotConfiguredError`, `OTPSmsFailedError`
  - `hmis/views/mobile.py` — `SendOtpView` no longer returns `otp`
  - `config/settings/local.py` — `USE_SMS` default on
  - `hmis/mobile.openapi.json` — `otp` field removed from the send response; examples changed
  - `deploy/.env.example` — `USE_SMS=True`, FoxSMS keys listed empty
  - Tests: `care/emr/tests/otp_helpers.py` (new `TextedOTPMixin` reads the texted code),
    `test_otp_login.py` (new: fails closed without SMS, old fixed code refused), `test_otp_reset_password_api.py`,
    `hmis/tests/test_mobile_auth.py`, `test_mobile_registration.py`

### 2. DEBUG forced on in the deploy stack; API docs public
- **What:** `deploy/docker-compose.yml` forced `DJANGO_DEBUG=True` and DEBUG/SQL logging on the backend, worker and
  beat, on a port open to the internet. Swagger/ReDoc/schema were public whenever `IS_PRODUCTION` was False.
- **How:** The forced debug block is removed. API docs are a setting, `ENABLE_API_DOCS`: on with `DEBUG`
  locally, off by default in deployment, always off in production.
- **Where:** `deploy/docker-compose.yml`, `config/settings/base.py`, `config/settings/deployment.py`,
  `config/settings/production.py`, `config/settings/test.py`, `config/urls.py`

### 3. Weak or default `SECRET_KEY` and `ALLOWED_HOSTS=["*"]` accepted
- **What:** `base.py` ships a default `SECRET_KEY` (it signs every JWT), and `docker/.prebuilt.env` uses `123`.
  `ALLOWED_HOSTS` defaulted to `["*"]`; `staging.py` forced it.
- **How:** Deployment settings (and so staging and production) refuse to start with an empty, known, or
  shorter-than-32-character key, or with no hosts or `"*"`.
- **Where:** `config/settings/deployment.py`, `config/settings/staging.py`, `deploy/.env.example`

### 4. Database connection not encrypted; HSTS 60 s
- **What:** No `sslmode` on the database connection anywhere; HSTS stuck at 60 seconds (a TODO).
- **How:** `DATABASE_SSLMODE` sets libpq `sslmode`: `require` by default in production, `prefer` in deployment
  (the dev box's Postgres container has no certificate). HSTS comes from `DJANGO_SECURE_HSTS_SECONDS`: one year in
  production, 60 s on the dev box.
- **Where:** `config/settings/deployment.py`, `config/settings/production.py`, `deploy/.env.example`

### 5. No audit trail for POH writes
- **What:** No hmis endpoint recorded who changed what; CARE's audit log was off by default.
- **How:** New append-only `hmis.AuditEvent` table. Every successful POST/PUT/PATCH/DELETE through the POH base
  views records actor, action, entity type and id, status and time — best-effort, in its own savepoint, so an
  audit failure never breaks the action. Rows can't be edited or deleted (model and read-only admin). A view that only reads through POST (the patient summary) opts out with `audit_writes = False`.
  `AUDIT_LOG_ENABLED` now defaults on in deployment. (ADR-0003)
- **Where:** `hmis/models.py` (`AuditEvent`), `hmis/migrations/0020_audit_events.py` (new table only),
  `hmis/audit.py` (new), `hmis/views/base.py`, `hmis/views/mobile.py`, `hmis/views/emergency.py`,
  `hmis/admin.py`, `config/settings/deployment.py`; tests `hmis/tests/test_audit.py` (new)

### 6. No common error format; no machine error codes
- **What:** Three error shapes (`errors[]`, `detail`, mobile `status/message`), no `error_code`; unhandled
  exceptions fell through to Django's 500 page.
- **How:** Every error now also carries `error_code`, `message` and `status_code` at the top level; the old keys
  stay so no client breaks (developer's choice). Typed errors subclass `config.errors.AppError`. Unhandled
  exceptions are logged, rolled back and answered `500 INTERNAL_ERROR` without a traceback. (ADR-0002)
- **Where:** `config/errors.py` (new), `config/exception_handler.py`, `care/emr/api/viewsets/base.py`
  (`emr_exception_handler`), `hmis/views/mobile.py` (`mobile_exception_handler`; its private `error_message`
  replaced by the shared `first_message`), `hmis/mobile.openapi.json` (`MobileError` documents the new keys)

  Example:
  ```json
  {"error_code": "UPLOAD_TOO_LARGE", "message": "Images can be up to 10 MB", "status_code": 413,
   "detail": "Images can be up to 10 MB"}
  ```

### 7. G19 kit not installed
- **What:** No `AGENTS.md`, `.g19-kit.yml`, ADRs, component map, agent roles or `.env` protection.
- **How:** Kit repo files installed for a Django backend (CI workflows deliberately left out). `CLAUDE.md` is now
  the kit's; the useful upstream notes moved to `docs/claude_usage/engineering_context.md`.
- **Where:** `AGENTS.md`, `CLAUDE.md`, `.g19-kit.yml`, `.mcp.json.example`, `.claude/settings.json`,
  `.claude/hooks/block-env.sh`, `.claude/agents/*`, `docs/claude_usage/*`, `docs/ADR/*`,
  `docs/architecture-diagram/component-map.yml`, `docs/pr-automation/pr-review-guidelines.md`, `.cursorignore`

---

## Medium

### 8. Uploads: no real type check, 5 MB
- **What:** The client's Content-Type was trusted (a renamed HTML or executable passed as a "JPEG"); limit 5 MB;
  the profile photo's bytes were never checked.
- **How:** One check, `hmis/uploads.py`, with the type detected from the file's bytes and a limit of
  `HMIS_MAX_UPLOAD_MB` (default 10):
  - **documents** — ID capture and other desk documents, camp consent forms: JPEG, PNG, WebP or **PDF**
  - **photos** — the mobile profile photo and a camp participant's photo: JPEG, PNG or WebP only

  Errors `413 UPLOAD_TOO_LARGE`, `415 UPLOAD_TYPE_NOT_ALLOWED`, `400 UPLOAD_EMPTY`. The stored file records the
  detected type. The profile photo's first bytes are read back from S3 and must match the declared image type.
  (ADR-0004)
- **Where:** `hmis/uploads.py` (new: `validate_document_upload`, `validate_image_upload`),
  `config/settings/config.py` (`HMIS_MAX_UPLOAD_MB`), `hmis/views/documents.py`, `hmis/services.py`
  (`store_document(mime_type=...)`), `hmis/outreach.py` (`check_files`), `hmis/profile_photo.py`
  (`stored_head`), `hmis/constants.py` (old `DOCUMENT_MIME_TYPES` removed); tests
  `hmis/tests/test_documents.py`, `test_outreach.py`, `test_mobile_profile_photo.py`

### 9. No per-client limit on OTP endpoints (SMS pumping)
- **What:** Only per-phone limits, so one client could text OTPs to number after number.
- **How:** `OTPClientThrottle`: per client IP across all numbers, `OTP_CLIENT_THROTTLE_RATE` (default
  `60/hour`, generous because mobile carriers share IPs). Applied to Care's OTP login and password-reset views and
  to the mobile send-OTP, verify-OTP and complete-registration views (not to refresh/logout/facility list).
- **Where:** `care/emr/api/otp_viewsets/login.py`, `care/users/api/otp_viewset/reset_password.py`,
  `hmis/views/mobile.py` (`PublicOTPView`), `hmis/views/mobile_registration.py`, `config/settings/base.py`,
  `config/settings/test.py`; test `OTPClientThrottleTests` in `care/emr/tests/test_otp_login.py`

### 10. Permissions by role name or borrowed permission
- **What:** Camp mode was decided by `roles == {"Camp Staff"}`; patient merge borrowed the payment permission
  `can_destroy_payment_reconciliation_in_facility`; API keys were gated on `is_superuser`.
- **How:** New permission codes `can_merge_patients` (same roles as before: Facility Admin, Admin) and
  `can_manage_api_keys` (no role by default, so still superusers only until an admin grants it). Camp mode is now
  "the user's roles grant exactly `can_capture_camp_participant`". A shared `hmis/permissions.has_permission`
  replaces the copy in `outreach.py`. Nobody gains or loses access; the codes are synced by the existing
  `sync_permissions_roles` at startup.
- **Where:** `care/security/permissions/poh_admin.py` (new), `care/security/permissions/base.py`,
  `hmis/permissions.py` (new), `hmis/merge.py` (`can_merge`), `hmis/views/api_keys.py`, `hmis/outreach.py`
  (`capabilities`)

### 11. Registration edit skipped the facility check for "No phone"
- **What:** Registering a patient with "No phone" checked `can_register_patient_at_facility_obj` on create (POST)
  but not on edit (PUT), so an editor could file a patient under another facility's desk number.
- **How:** One shared `apply_desk_phone` used by both. The repeated `"No phone"` literal (about 15 places) is now
  `hmis.constants.NO_PHONE`.
- **Where:** `hmis/views/registration.py`, `hmis/constants.py`, `hmis/contact.py`, `hmis/merge.py`,
  `hmis/specs.py`, `hmis/tasks.py`, `hmis/views/patient_contact.py`

### 12. Secret-detection lint switched off
- **What:** Ruff's hardcoded-password rules `S105`/`S106` were ignored globally.
- **How:** On again everywhere except tests; each false positive (token type names, cache-key prefixes, the
  dev-only fixture password) has a `noqa` with its reason.
- **Where:** `pyproject.toml`, `care/emr/resources/tag/config_spec.py`, `care/fixtures/scripts/default_fixtures.py`,
  `config/auth_views.py`, `config/authentication.py`, `config/patient_otp_token.py`, `hmis/mobile_auth.py`,
  `care/security/models/access_audit.py` (the `password_set` audit event name)

### 13. `.gitignore` / line endings
- **What:** `.env.*`, `.mcp.json`, `*.local.json` were not ignored; `.gitattributes` didn't force LF.
- **How:** Kit lines added to `.gitignore` (lines only added); `* text=auto eol=lf`. Every file in the index is
  already LF, so nothing was renormalized.
- **Where:** `.gitignore`, `.gitattributes`

---

## Low

### 14. Example config held values
- **How:** `deploy/.env.example` now has empty secrets (`DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`,
  `DATABASE_URL`, FoxSMS keys), HTTPS-only CORS/CSRF origins, and the new keys documented.
- **Where:** `deploy/.env.example`

### 15. Local-time dates recorded as a decision
- **How:** The app's use of `Asia/Kolkata` for business dates (G19 says UTC) is written up as ADR-0001 rather than
  changed.

---

## Reviewed, not changed

| Finding | Why it stays |
|---|---|
| Camp login gives staff tokens for an email on the camp list (High) | Accepted risk for now, by the developer's decision (2026-11-12). Follow-up: email OTP. |
| `replace_lab_catalogue` deletes tests | Already a dry run unless `--apply` is passed — the confirmation G19 asks for. |
| `load_pincode_directory` replaces the PostOffice table | Public reference data, replaced inside one transaction; a failed load keeps the old directory. |
| Migration `care/emr/0089` changes a column's type | Already applied; reversible. Noted for future migrations: additive only. |
| ABHA linking trusts the app server's claim | Needs a decision on how the app server proves verification. Follow-up. |
| OTPs stored in plain text (`MobileOTP.otp`) | Upstream CARE model; hashing needs a migration and changes upstream code. Follow-up. |
| Camera capture on the registration form | Postponed by the developer. |
| Branding logo upload (`hmis/branding.py` `check_logo`, from care-modification 2026-11-17) | Already checks the bytes (Pillow `verify()`), allows PNG/JPEG/WebP/ICO only, caps at 1 MB — stricter than the 10 MB rule. |
| Platform admin CSV import (`hmis/views/platform_admin.py`) | Already capped at 2 MB and decoded as UTF-8 text. |

## Follow-up tickets (not in this change)

1. Camp login: email OTP instead of email-only.
2. Mobile profile photo: presigned POST with `content-length-range` so S3 refuses oversized files (app change).
3. Remove the old error keys (`errors`, `detail`, mobile `status`) once hmis_fe, the CARE frontend and the app use
   `error_code` / `message`.
4. Move business logic out of hmis views into services; split `outreach.py` (2,200 lines) and `specs.py`.
5. Type hints on hmis and `mypy` configured (currently installed, not run).
6. One pagination envelope and `/api/v1` versioning for the web hmis API; `extend_schema` docs.
7. Hash stored OTPs.
8. FoxSMS over HTTPS if the provider supports it (the API key travels in the request).
9. Test data: generated phone numbers instead of real-format ones.

## Before deploying this branch

On the dev box's env file (not in git):

- `DJANGO_SECRET_KEY` — a random value of 32+ characters, or the app won't start.
- `DJANGO_ALLOWED_HOSTS` — the box's host/IP as a JSON list, not `"*"`.
- `USE_SMS=True` plus the FoxSMS keys, or OTP sign-in answers 503.
- Optional: `DATABASE_SSLMODE` (default `prefer` here), `HMIS_MAX_UPLOAD_MB` (default 10),
  `OTP_CLIENT_THROTTLE_RATE` (default `60/hour`), `ENABLE_API_DOCS` (default off).
- `docker/.prebuilt.env` (upstream's pre-built compose file) still uses `DJANGO_SECRET_KEY=123` with deployment
  settings, so that compose file now refuses to start until it is given a real key.

The migration `hmis/0020_audit_events` only creates a table.

## Tests

Developer lane (Django test runner against PostgreSQL):

```bash
DJANGO_SETTINGS_MODULE=config.settings.test DATABASE_URL=postgres://<user>:<password>@localhost:5432/care-test \
  python manage.py test hmis care.emr.tests.test_otp_login care.emr.tests.test_otp_reset_password_api care.security --noinput
```

Results on 2026-11-17, on the full care-modification history (`77a1f52`), serial run, test database rebuilt from
all migrations (no `--keepdb`): **417 tests, 2 failures**, both the local S3 problem below
(`test_upload_to_a_patient_and_list`, `test_capture_takes_the_photo_and_paper_consent_as_multipart`:
`ValueError: Invalid endpoint`). `makemigrations --check`: no changes; `manage.py check`: no issues; Ruff: no new
findings over `dev`.

Results on 2026-11-12, local PostgreSQL, `hmis` + `care.emr.tests` (2,260 tests):

| | Original code (`7abe066`) | This branch |
|---|---|---|
| Failing tests | 20 | 15 — all of them also fail on the original code |
| New failures from this change | — | none |

- All 15 remaining failures are local-environment problems that exist on the original code too: no S3/MinIO
  configured locally (`ValueError: Invalid endpoint`) for file uploads, profile pictures and consent
  attachments. They need the QA environment or a local MinIO.
- Some patient-creating tests (newborn, patient numbers) fail at random under `--parallel` with "Patient
  creation failed, try again after a while" (CARE's patient-creation lock shared between test processes), on
  both the original code and this branch; they pass when run alone. Not caused by this change.
- Two existing tests were updated because the behaviour changed on purpose: the merge supervisor test now grants
  `can_merge_patients` (and a new test proves the payment permission alone no longer merges), and the mobile
  registration rollback test now expects a `500 INTERNAL_ERROR` response instead of a raised exception.
- ✅ Automated: listed under each item above.
- 🤖 For QA: OTP sign-in end to end with real SMS on the dev box; desk document and camp uploads from a real
  phone camera (JPEG/HEIC behaviour); the mobile profile photo upload to real S3.
- 📋 Manual: start the dev box with the new settings (secret key, hosts, SMS) and confirm `/swagger/` is 404 and an
  error page shows no traceback.
