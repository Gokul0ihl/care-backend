# ADR-0001 — Business dates use the Asia/Kolkata local calendar, not UTC

- **Status:** Proposed
- **Date:** 2026-11-12
- **Owner:** POH HMIS backend team

## Context
The G19 kit's database standard (`standards/2-code/database.md` §5) says dates are UTC everywhere: "today" is
`datetime.now(UTC).date()`. This app serves hospitals that all run on Indian Standard Time, and its business
dates are calendar days at the hospital: the day-scoped unknown-patient number (`UNK-LN-20260908-001`,
`hmis/services.py` `allocate_patient_number`), date-of-birth and document-date validation (`hmis/specs.py`),
appointment and outreach dates, and the Celery beat schedule. Computing those with UTC would roll the day over
at 05:30 IST, so a patient registered at 02:00 IST would get the previous day's number and date checks would be
off for five and a half hours every night.

This was recorded by setup from the existing code; the decision itself predates it.

## Decision
The app runs with `TIME_ZONE = "Asia/Kolkata"` and `USE_TZ = True` (`config/settings/base.py`). Timestamps
stay timezone-aware and are stored in UTC (`timezone.now()` / `care.utils.time_util.care_now()`); business
dates — "today", day-scoped sequences, date validations — use the hospital's local calendar through
`timezone.localdate()`. Celery beat follows `TIME_ZONE` (`CELERY_TIMEZONE`). `date.today()` and naive
`datetime.now()` are never used (Ruff `DTZ` rules enforce it).

## Alternatives considered
- **UTC everywhere, per the G19 standard** (`datetime.now(UTC).date()`, UTC beat schedules, local time only in
  the UI). UNKNOWN: why it was rejected beyond the IST day-boundary problem above — e.g. whether upstream
  CARE's own `TIME_ZONE` default drove it.
- **Per-facility time zone** (a zone on each facility, "today" computed per facility). UNKNOWN: whether this
  was weighed; all current facilities are in India.

## Consequences
- Easier: day-scoped numbers, date checks and schedules match the hospital's calendar without conversions.
- Harder: the app deviates from the kit's `database.md` §5, so reviewers and agents must treat
  `timezone.localdate()` as correct here (`engineering_context.md` §4 Stack rules records it).
- Must keep true: never mix `timezone.localdate()` with `timezone.now().date()` (UTC date) in the same
  comparison; tests touching "today" pin the clock near IST midnight. A facility outside IST would need this
  record superseded.
