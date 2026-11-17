# POH HMIS Backend (mu-backend-core)

The backend for the Pacific OneHealth (POH) hospital information system. It is a fork of
[OHC CARE](https://github.com/ohcnetwork/care) (Django + Django REST Framework, PostgreSQL, Redis, Celery) with
POH's own app, `hmis/`, for the front desk, billing, emergency, outreach camps and the patient mobile app.

| Path | What it is |
|---|---|
| `hmis/` | POH code: desk registration, documents, patient numbers, billing rules, emergency/MLC, merge, outreach camps, mobile app API (`/api/hmis/...`) |
| `care/` | Upstream CARE (EMR, scheduling, users, permissions), with a few POH edits |
| `config/` | Settings, URLs, authentication, the API error envelope (`config/errors.py`) |
| `deploy/` | The dev box's Docker Compose stack and its example env file |
| `docs/` | Engineering context, ADRs, architecture map, change records |

## Engineering standards

This repo follows the **G19 engineering kit**. Start with [`AGENTS.md`](AGENTS.md) and
[`docs/claude_usage/engineering_context.md`](docs/claude_usage/engineering_context.md). Decisions are in
[`docs/ADR/`](docs/ADR/ADR.md); change records are in [`docs/changes/`](docs/changes/).

The rules that catch people most often:

- **Branches:** one per ticket, cut from `dev`, named with dashes (`feature-POH-123-short-name`). PR into `dev`;
  only release and hotfix branches go to `main`.
- **Errors:** every API error has `error_code`, `message` and `status_code` (ADR-0002). Raise a typed
  `config.errors.AppError` subclass for a new failure, not an inline message.
- **Permissions:** gate on permission codes (`care/security/permissions/`), never on role names.
- **Audit:** POH views subclass `EmergencyAPIView` or `MobileView`, which record every successful write in
  `hmis.AuditEvent` (ADR-0003).
- **Uploads:** go through `hmis/uploads.py`, up to `HMIS_MAX_UPLOAD_MB`: documents (ID capture, consent forms)
  may be JPEG, PNG, WebP or PDF; photos (profile picture, camp photo) images only (ADR-0004).
- **Migrations:** additive only — no dropping, renaming or type changes on data the running app reads.
- **Secrets:** never in git. `.env` files are ignored; `.env.example` files hold empty keys.

## Local development

Requirements: Python 3.13, PostgreSQL, Redis, and libmagic (WeasyPrint's DLLs on Windows).

```bash
uv sync                                      # or: pip install -e .
cp .env.example .env                          # then fill in your local values
export DJANGO_READ_DOT_ENV_FILE=true DJANGO_SETTINGS_MODULE=config.settings.local
python manage.py migrate
python manage.py sync_permissions_roles
python manage.py runserver 0.0.0.0:9000
```

- **OTP sign-in:** OTPs are always random and only sent by SMS. Locally the console SMS backend is on
  (`USE_SMS=True`), so the code is printed in the server console. There is no fixed test OTP.
- **API docs:** `/swagger/` and `/redoc/` are on when `DEBUG` is on (`ENABLE_API_DOCS`). The patient app's contract
  is `hmis/mobile.openapi.json`.

## Tests and lint

```bash
DJANGO_SETTINGS_MODULE=config.settings.test DATABASE_URL=postgres://<user>:<password>@localhost:5432/care-test \
  python manage.py test hmis care.emr.tests --keepdb --parallel 4
ruff check .
ruff format --check <changed files>
python manage.py makemigrations --check --dry-run
```

Tests stub SMS and S3 at their seams; they never call a live service. To test an OTP flow, use
`care.emr.tests.otp_helpers.TextedOTPMixin`, which reads the code that was "texted".

## Deployment (dev box)

The dev box runs `deploy/docker-compose.yml` with `DJANGO_SETTINGS_MODULE=config.settings.deployment`. Copy
`deploy/.env.example` to the box and fill it in. The app **refuses to start** without:

- `DJANGO_SECRET_KEY` — random, 32+ characters
- `DJANGO_ALLOWED_HOSTS` — the served hosts as a JSON list (`"*"` is refused)

and OTP sign-in answers `503 OTP_SMS_NOT_CONFIGURED` unless `USE_SMS=True` and the SMS provider keys are set.

| Setting | Default | Notes |
|---|---|---|
| `DJANGO_DEBUG` | `False` | Never on a box with real patient data |
| `ENABLE_API_DOCS` | off in deployment, always off in production | Swagger / ReDoc / schema |
| `DATABASE_SSLMODE` | `prefer` (deployment), `require` (production) | TLS to PostgreSQL |
| `DJANGO_SECURE_HSTS_SECONDS` | 60 (deployment), 1 year (production) | |
| `AUDIT_LOG_ENABLED` | on in deployment | CARE's field-level audit log |
| `HMIS_MAX_UPLOAD_MB` | 10 | POH uploads; profile/camp photos images only, documents also PDF |
| `OTP_CLIENT_THROTTLE_RATE` | `60/hour` | OTP requests per client IP, across numbers |

## Credits

Built on [OHC CARE](https://github.com/ohcnetwork/care) (MIT licence). See [`LICENSE`](LICENSE).
