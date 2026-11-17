---
version: 1.0
last_updated: 2026-11-12
owner: POH HMIS backend team
status: unverified
---

# Engineering Context — POH HMIS Backend (CARE) (mu-backend-core)

> Priority and conflict rules: `docs/claude_usage/ai_priority.md`.
>
> **Single source of truth:** the detailed system design, API, security and deployment standards live in
> `docs/claude_usage/architecture/*`. This file **summarizes and links** to them; it does not duplicate them.
> Team-wide rules (coding, git, PRs, testing, security) live in the G19 engineering kit; this file holds only
> what is specific to this repo.

> _Written by setup from the code and the repo's former `CLAUDE.md` — unverified._

## 1. Architecture Overview

One Django monolith: a fork of OHC's CARE (an open-source EMR and hospital management system) for Pacific
OneHealth (POH). It serves the REST API for the POH frontend (`hmis_fe`), the patient mobile app (under
`/api/hmis/mobile/`) and the patient app server, plus Celery workers and a Celery beat scheduler.

- `care/` and `config/` are upstream CARE code (EMR, facilities, users, security, scheduling, billing,
  settings). The fork does **not** merge from upstream, and `hmis_fe` is its only staff client, so core models
  and APIs may change to suit POH — POH patches already live inside `care/` (e.g.
  `care/security/permissions/outreach.py`, `CAMP_STAFF_ROLE` in `care/security/roles/role.py`).
- `hmis/` is POH's own app (formerly the `care_emergency` plug): registration desk, emergency, patient numbers
  (UHID), documents, merge, restriction / break-glass, billing masters and rules, lab catalogue, PIN directory,
  outreach events and camps, API keys and the patient mobile API. Served at `/api/hmis/`, with the patient app
  server's three legacy routes still under `/api/care_emergency/` (`hmis/urls_legacy.py`).
- `hmis/` extends CARE through hooks rather than forks where it can: `hmis/apps.py` registers the billing
  extension and patient serialization / phone hooks (restricted-patient masking, desk-phone hiding).
- Not owned here: the staff UI (`hmis_fe`), the patient app's own server, the AI chat service
  (`ai-service`). Detail: `architecture/system_design.md`.

---

## 2. Technology Stack

From `pyproject.toml` and `uv.lock` (pinned):

- Python `==3.13.*` (strict); dependencies managed by **uv** (`pyproject.toml` + `uv.lock`; add with `uv add`,
  dev tools with `uv add --dev`).
- Django `6.0`, Django REST Framework `3.16.1`, drf-nested-routers `0.95.0`, djangorestframework-simplejwt
  `5.5.1` (JWT), drf-spectacular `0.29.0` (OpenAPI), django-filter `25.2`, Pydantic `2.12.5` (CARE's resource
  specs; `hmis/specs.py`), django-ratelimit `4.1.0`.
- PostgreSQL 16 via psycopg `3.3.6`; Redis via django-redis `6.0.0` / redis `7.1.0` (cache, locks, Celery
  broker); Celery `5.6.0` (worker + beat). Files on S3-compatible storage (boto3; MinIO locally).
- Lint/format: Ruff `0.14.14` (replaces black, isort, flake8), config in `pyproject.toml` `[tool.ruff]`
  (`target-version = "py313"`, migrations and `care/facility/**` excluded; rule sets include `S` bandit and
  `DTZ` datetimez).
- Tests: Django's test runner (`django.test.runner.DiscoverRunner`), **not pytest**. Settings
  `config.settings.test` (selected automatically by `manage.py` for `test`). Base class
  `care.utils.tests.base.CareAPITestBase` (DRF `APITestCase` + model_bakery + Faker helpers for users, roles,
  organizations, facilities). Tests run against a real PostgreSQL test database (`DATABASE_URL`, default
  `postgres:///care-test`). POH tests live in `hmis/tests/test_*.py`; CARE's in `care/**/tests/`.

---

## 3. Commands

Every agent uses these exact commands — never a guessed equivalent.

| Purpose | Command |
|---|---|
| Install | `uv sync` |
| Test | `uv run python manage.py test hmis --keepdb --noinput` (a module: `uv run python manage.py test care.emr.tests.test_patient_api --keepdb`). **Never `--parallel`** (see Stack rules → Test) |
| Lint | `uv run ruff check .` (format: `uv run ruff format .`) |
| Type-check / build | none — no type checker runs; migrations check instead: `uv run python manage.py makemigrations --check --dry-run` |
| Import / smoke check | `uv run python manage.py check` |
| Run locally | `DJANGO_SETTINGS_MODULE=config.settings.local DJANGO_READ_DOT_ENV_FILE=true uv run python manage.py runserver 0.0.0.0:9000` (needs PostgreSQL 16 and Redis running) |

With Docker (`Makefile`): `make up` (db, redis, minio, backend, celery), `make load-fixtures` (test data and
test credentials), `make migrate`, `make makemigrations`, `make logs`, `make down`. The Makefile's
`make test` passes `--parallel`, which deadlocks — run tests serially inside the container instead:
`docker compose exec -T backend bash -c "python manage.py test hmis care.emr.tests.test_patient_api --keepdb --noinput"`.

Without Docker: `uv run python manage.py migrate`, `uv run python manage.py load_fixtures`.

---

## 4. Repository Standards

### Key files

The files the agent roles are told to find here — so a role never guesses a path.

| What | Where |
|---|---|
| Permission catalog | `care/security/permissions/` (one module per resource; POH's: `care/security/permissions/outreach.py`); roles in `care/security/roles/role.py` |
| Error classes | `config/errors.py`: `AppError` subclasses with their own `error_code`; every error body carries `error_code`, `message`, `status_code` beside the handler's older keys (ADR-0002). Handlers: `emr_exception_handler` (hmis views via `EmergencyAPIView`), `mobile_exception_handler`, global `config/exception_handler.py` |
| Audit writer | `care/audit_log/receivers.py` (model-change audit via signals, on when `AUDIT_LOG_ENABLED`); domain records in `hmis/models.py` (`PatientMerge`, `BreakGlassAccess`) |
| Pagination helper | `care/utils/pagination/care_pagination.py` (`CareLimitOffsetPagination`, max 200) |
| Permission gates | `care/security/authorization/` (`AuthorizationController.call(...)`); hmis wrappers `hmis/views/base.py` (`can`, `can_on_resource`) |
| Migrations folder | `hmis/migrations/` (POH); CARE's under `care/*/migrations/` |
| Settings | `config/settings/base.py` (+ `local.py`, `test.py`, `deployment.py`, `production.py`, `staging.py`) |
| URL routing | `config/urls.py`, `config/api_router.py`, `hmis/urls.py`, `hmis/urls_mobile.py`, `hmis/urls_legacy.py` |
| Request specs (Pydantic) | `hmis/specs.py`; CARE's under `care/emr/resources/` |
| Business logic | `hmis/services.py` (patient numbers, documents), plus one module per feature in `hmis/` |
| Celery tasks and schedule | `hmis/tasks.py`, `care/emr/tasks/__init__.py`, `config/celery_app.py` |
| Test base | `care/utils/tests/base.py` (`CareAPITestBase`) |

### Stack rules

What this stack gets wrong without any test noticing — each line the trap and the right way. The agent
roles read these before building (Build), testing (Test) or reviewing (Security). The kit has no notes for
Django yet; these are written from the code and Django / DRF docs for the installed versions.

**Build**

- A POH endpoint is an `APIView` subclass of `hmis/views/base.py` `EmergencyAPIView` (so errors use CARE's
  `{"errors": [...]}` envelope), routed in `hmis/urls.py`. Input is parsed with a Pydantic spec from
  `hmis/specs.py`, not a DRF serializer.
- To reuse CARE's create/update logic (validation, authorization, locks, identifiers), call the CARE viewset
  through `hmis/views/base.py` `care_view(...)` — never re-implement it, or CARE's checks are silently skipped.
- Permission gates call `AuthorizationController.call("<permission code>", user, obj)` (or `can(...)`); gate
  on permission codes, never role names. The default DRF permission classes only check authentication.
- Every queryset is scoped to what the caller may reach (facility / organization); `get_object_or_404` by an
  external id alone is an IDOR.
- **Dates: this repo uses Asia/Kolkata local dates on purpose** (`TIME_ZONE = "Asia/Kolkata"`,
  `USE_TZ = True`). "Today" is `timezone.localdate()`; timestamps are aware (`timezone.now()` /
  `care.utils.time_util.care_now()`) and stored UTC. Never `date.today()` or naive `datetime.now()` (ruff
  `DTZ` flags them). This is a known deviation from the kit's `database.md` §5 (UTC everywhere) — see
  `docs/ADR/0001-local-time-zone-asia-kolkata.md`.
- Model change → `makemigrations` in the same change; never hand-edit an applied migration. Changing a CARE
  model is allowed (fork) but goes in a CARE migration under `care/*/migrations/`.
- Extend CARE through its hooks where one exists (`hmis/apps.py`: `ExtensionRegistry`, patient serialization
  and phone hooks) — a new hook must be idempotent (the `ready()` code guards against double insertion).
- Write related rows in `transaction.atomic()`; patient creation takes `PatientCreateLock`
  (`care/emr/locks/billing.py`); a Celery task that sends something claims the row first with a conditional
  `update()` (see `hmis/tasks.py` `send_appointment_reminders`) so two workers never double-send.
- Querysets in loops: use `select_related` / `prefetch_related`; N+1 queries pass every test.

**Test**

- Django `TestCase` / `CareAPITestBase`, run by `python manage.py test` — not pytest; pytest fixtures and
  `conftest.py` do nothing here.
- **Never `--parallel`**: it deadlocks on `PatientCreateLock`. Run serially with `--keepdb`.
- `--keepdb` reuses the test database: after adding a migration, run once without `--keepdb` (or it may be
  skipped silently on a stale schema).
- `CareAPITestBase` stubs CARE's valueset validation globally (`validate_valueset`), so terminology/coding
  validation is never exercised by tests.
- Celery tasks run only when a test calls them directly; beat schedules, Redis locks across processes, S3
  uploads, SMS and the data.gov.in PIN API are not exercised — mock at the boundary and list the rest as
  manual / QA cases.
- Date boundaries: a test touching "today" must pin the clock (`mock.patch` / `timezone.localdate`) near
  IST midnight; otherwise UTC/IST mismatches only fail between 18:30 and 00:00 UTC.

**Security**

- Injection sinks: `.raw()`, `.extra()`, `RawSQL`, `cursor.execute()` with f-strings; ORM and bound
  parameters are fine. `djangoql` / `evalidate` expressions must never take raw user input unvalidated.
- Restricted patients (`hmis/restricted.py`): any new response carrying a patient must go through CARE's
  patient serialization (so `mask_patient` runs) or call `can_see_identity` itself — a hand-built dict
  leaks the identity.
- Auth: staff JWT (`config/authentication.py` `CustomJWTAuthentication`), API keys (`hmis/api_keys.py`,
  SHA-256 hashed, header `X-API-Key`), patient mobile tokens (`hmis/mobile_auth.py`, own token type, never
  Django users). A new mobile view must use the mobile authenticator, not the staff default.
- File uploads: check MIME against `hmis/constants.py` `DOCUMENT_MIME_TYPES`; S3 objects are private and
  served by short-lived presigned URLs.
- Rate limits: django-ratelimit via `config/ratelimit.py`, used by staff login (`config/auth_views.py`),
  password reset and MFA. UNKNOWN: how the mobile OTP endpoints (`hmis/views/mobile.py`) are rate-limited —
  no limiter found in `hmis/`.
- Security lint already runs via Ruff `S` (bandit) rules; don't re-report them.

### Conventions

```text
hmis/
  views/        one module per feature; APIView subclasses of EmergencyAPIView
  specs.py      Pydantic request specs           serializers.py  response dicts
  services.py   patient numbers, documents       <feature>.py    one module per feature's logic
  models.py     POH tables                       migrations/     POH migrations
  tasks.py      Celery tasks + beat schedule     management/commands/  setup_* and load_* commands
  tests/        test_<feature>.py, CareAPITestBase
care/           upstream CARE (patched in place where POH needs it)
config/         settings, URL routing, auth, Celery app
```

- New POH code goes in `hmis/`; patch `care/` only when a hook can't do it, and say so in the PR.
- URL names are kebab-case; POH routes live under `/api/hmis/`; mobile routes under
  `/api/hmis/mobile/api/v1/…` with the app's own envelope.
- Environment variables are UPPER_SNAKE, read with `django-environ` in `config/settings/*`, keys listed in
  `.env.example`.
- Before coding, read the relevant model, resource spec, authorization controller, viewset and test files.
  After changes: `ruff check --fix .` and `ruff format .`, then the related tests serially.
- The former `CLAUDE.md` named branch naming `issues/{issue#}/{short-name}` and default branch `develop`;
  superseded by `AGENTS.md` (`<type>-POH-<n>-<slug>`). UNKNOWN: the repo's current default/integration branch
  (`main` is what the deploy workflow uses; `dev` may not exist yet).
- The kit's CI gates (`adr-guard.yml`, AI PR review, docs-sync, security scans, app-tests) are **not
  installed** in this repo (by request); `AGENTS.md`'s ADR gate is followed by convention until they are.
- Nothing stricter than AGENTS.md.

---

## 5. API Standards

Authoritative source: **`docs/claude_usage/architecture/api_standards.md`**. Summary only here.

- Versioning: CARE under `/api/v1/`; POH under `/api/hmis/` (unversioned); mobile under
  `/api/hmis/mobile/api/v1/`.
- Errors: `{"error_code", "message", "status_code", "errors": [{"type": ..., "msg": ...}]}` (CARE's
  `emr_exception_handler` plus `config/errors.py` `add_envelope`), 400/403/404/413/415.
- Auth: `Authorization: Bearer <JWT>` (staff), `X-API-Key` / `Authorization: api-key …` (clients), mobile
  patient tokens. Lists: limit/offset, `{"count", "results"}`, default 14, max 200.

---

## 6. Data Standards

- CARE models (`care/emr/models/`) are the record of truth for patients, encounters, bookings, billing.
  POH tables (`hmis/models.py`) extend them: `PatientNumberSequence`, `MlcSequence`, `PatientDocument`,
  `ArtCouple`, `StatutoryFlag`, `BreakGlassAccess`, `PostOffice`, `PatientMerge`, `LabTestRule`, `ApiKey`,
  `AppPatientLink`, mobile (`MobileRegistration`, `PatientAccount`, `PatientSession`,
  `MobileAppointmentSubmission`), outreach (`OutreachEvent*`, `OutreachFormTemplate`, `CampSession`,
  `CampParticipant*`). Most extend `EMRBaseModel` (external UUID, soft delete, created/modified by).
- Timestamps are aware and stored UTC; calendar dates and day-scoped sequences use the IST local date
  (ADR-0001).
- Migrations are additive and backward-compatible (expand, then contract). `scripts/celery_beat.sh` runs
  `manage.py migrate` on every start, so a migration ships with the next deploy.
- Throwaway-database check on a migration change: `uv run python manage.py makemigrations --check --dry-run`,
  then run the tests once **without** `--keepdb` so the test database is rebuilt from all migrations.
  UNKNOWN: a documented reverse-migration / rollback procedure.

---

## 7. Security Standards

Authoritative source: **`docs/claude_usage/architecture/security_standards.md`**. Summary only here.

- Staff: JWT (simplejwt) with CARE's role/permission model (`care/security/`), facility- and
  organization-scoped.
- Patients: OTP-verified mobile accounts with their own sessions (`hmis/mobile_auth.py`).
- Secrets: environment variables (`.env` locally, server env in deploy); never in code or git.

---

## 8. Quality Standards

**Definition of Done** is in `AGENTS.md` → "The loop" — one definition for every agent, not restated here.
Add below only what this repo needs on top of it.

- `makemigrations --check --dry-run` clean and `manage.py check` clean on every change.
- Tests run serially (no `--parallel`).

---

## 9. Operational Standards

Authoritative deployment source: **`docs/claude_usage/architecture/deployment_standards.md`**.

- Logging: Python `logging` to console (`LOGGING` in `config/settings/base.py`); Sentry SDK installed.
  Never log phone numbers, OTPs, tokens, API keys or identity of restricted patients.
- Audit: model-change audit log when `AUDIT_LOG_ENABLED=true`.
- Deploy: push to `main` → `.github/workflows/deploy-ec2.yml` (approval, then SSM to one EC2 box,
  `deploy/deploy.sh`); forward-fix. UNKNOWN: metrics and alerting.

---

## 10. Reference Example (Good)

```python
# hmis/views/patient_merge.py (abridged)
class PatientMergeView(EmergencyAPIView):          # CARE's {"errors": [...]} envelope
    def get_pair(self, source_id, target_id, lock=False):
        ...
        source = get_object_or_404(patients, external_id=source_id)
        target = get_object_or_404(patients, external_id=target_id)
        if not can_merge(self.request.user, source, target):   # permission-code gate
            raise PermissionDenied("You do not have permission to merge these records")
        return source, target

    def post(self, request):
        spec = PatientMergeSpec.model_validate(request.data)   # Pydantic spec, hmis/specs.py
        lock = PatientCreateLock()
        ...
            with transaction.atomic():
                source, target = self.get_pair(spec.source, spec.target, lock=True)
                merge = merge_patients(source, target, spec.choices, spec.reason, request.user)
                transaction.on_commit(lock.release)
        ...
```

---

## Engineering Source of Truth Rule

If generated code conflicts with this document, this document takes precedence (subject to
`docs/claude_usage/ai_priority.md`). Where this file links to `docs/claude_usage/architecture/*`, those
documents are authoritative for their topic. No undocumented patterns or technologies; output
`UNKNOWN: <detail>` when something is unspecified.
