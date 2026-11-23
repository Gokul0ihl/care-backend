---
version: 1.0
last_updated: 2026-11-12
owner: POH HMIS backend team
status: unverified
---

# Deployment Standards — mu-backend-core

> Level 4 of `docs/claude_usage/ai_priority.md`. Authoritative for its topic; `engineering_context.md`
> only summarizes it. Read it when a level-1–3 doc points here, not by default.

> _Written by setup from the code and `DEPLOYMENT.md` — unverified._

- **Environment:** one EC2 instance running `deploy/docker-compose.yml` — backend (gunicorn :9000),
  celery-worker, celery-beat, Redis and PostgreSQL containers. Images are built on the box from
  `docker/prod.Dockerfile`; there is no registry. Detail: `DEPLOYMENT.md`, `deploy/SETUP_GUIDE.md`.
- **Pipeline:** `.github/workflows/deploy-ec2.yml` — on push to `main` (docs-only changes skipped) or manual
  dispatch with a ref; waits for approval on the `development` environment, assumes an AWS role through GitHub
  OIDC and runs `deploy/deploy.sh` over SSM Run Command (no SSH).
- **Migrations:** applied by `scripts/celery_beat.sh` (`manage.py migrate`) on every start.
- **Config and secrets:** environment variables on the server; S3 buckets for uploads.
  UNKNOWN: environments beyond `development` (staging / production).
- **Health:** `/ping/`, `/health/` (healthy-django), `scripts/healthcheck.sh`.
- **Backups:** `scripts/backup.sh`; `make dump-db` / `make load-db` locally.
- **Recovery:** forward-fix, or redeploy an earlier ref through the manual dispatch.
  UNKNOWN: the database restore procedure after a bad migration.
