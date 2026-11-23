---
version: 1.0
last_updated: 2026-11-12
owner: POH HMIS backend team
status: unverified
---

# System Design — mu-backend-core

> Level 4 of `docs/claude_usage/ai_priority.md`. Authoritative for its topic; `engineering_context.md`
> only summarizes it. Read it when a level-1–3 doc points here, not by default.

> _Written by setup from the code — unverified._

## Repos

The project's repos, so an agent working in one knows the others exist. A change that crosses repos goes in this
order: the repo that owns the contract first, then the repos that call it — each tested on its own side.

| Repo | Side | Owns | Calls | Called by |
|---|---|---|---|---|
| `Indus-Consulting-Inc/mu-backend-core` (this) | backend | patients, encounters, scheduling, billing, POH front-desk data, the mobile API | S3, SMS, data.gov.in | hmis_fe, mobile app, patient app server, ai-service |
| hmis_fe (UNKNOWN: GitHub owner/repo) | frontend | the staff UI; the product's feature docs (`hmis_fe/docs/`) | this repo | staff |
| ai-service (UNKNOWN: GitHub owner/repo) | service | the website chat assistant | this repo's HTTP API | the website widget |
| Patient app server (UNKNOWN: repo) | service | the patient mobile app's own server | this repo (API key; `/api/hmis/app/…`, legacy `/api/care_emergency/…`) | the mobile app |

## Composition

- **Processes:** Django/gunicorn (`scripts/start.sh`, port 9000), Celery worker (`scripts/celery_worker.sh`),
  Celery beat (`scripts/celery_beat.sh`, which also runs `migrate`). PostgreSQL and Redis alongside.
- **Settings:** `config/settings/base.py` with `local`, `test`, `deployment`, `production`, `staging`.
- **Routing:** `config/urls.py` mounts auth (`/api/v1/auth/…`), CARE's API (`config/api_router.py`, `/api/v1/`),
  POH (`hmis/urls.py`, `/api/hmis/`; mobile at `/api/hmis/mobile/`) and the legacy app-server prefix
  (`hmis/urls_legacy.py`, `/api/care_emergency/`).
- **CARE (`care/`):** `emr/` (core domain: models, resources/specs, viewsets, scheduling, billing, locks,
  extensions), `facility/`, `users/`, `security/` (roles, permissions, authorization controllers),
  `audit_log/`, `utils/`.
- **POH (`hmis/`):** one view module per feature in `hmis/views/` over a feature module (`services.py`,
  `merge.py`, `outreach.py`, `billing.py` / `billing_rules.py`, `lab_catalogue.py`, `pincodes.py`,
  `restricted.py`, `mobile_*.py`, `api_keys.py`, `app_server.py`). It plugs into CARE in `hmis/apps.py`: the
  billing extension (`ExtensionRegistry`) and the patient serialization and phone hooks.
- **Plugins:** `plug_config.py` / `plugs/` — no plugs installed; the loop stays for future plugs.
