# ADR-0002 — Every API error carries error_code, message and status_code, added beside the old keys

- **Status:** Proposed
- **Date:** 2026-11-12
- **Owner:** POH HMIS backend team

## Context
The API returned three error shapes: CARE's `{"errors": [{"type", "msg"}]}` (`emr_exception_handler`), DRF's
`{"detail": ...}` for everything that handler passed through, and the mobile app's
`{"status": "error", "message", "errors": [{"field", "message"}]}`. None had a machine-readable code, so clients
could only branch on HTTP status or parse text. Unhandled exceptions fell through to Django's 500 page. The G19
backend standard (`standards/2-code/backend.md` §4) asks for one envelope `{error_code, message, status}` built
from typed error classes. hmis_fe, the CARE frontend and the patient app already parse the old shapes.

## Decision
`config/errors.py` owns the envelope. Every error response from the three handlers (`config/exception_handler.py`,
`emr_exception_handler`, `hmis/views/mobile.py` `mobile_exception_handler`) gets three top-level keys —
`error_code` (machine code: `VALIDATION_ERROR`, `NOT_FOUND`, `PERMISSION_DENIED`, `THROTTLED`, or a typed
`AppError` subclass's own code), `message` (one human sentence) and `status_code` — while the keys each handler
already returned stay. The key is `status_code`, not G19's `status`, because the mobile envelope already uses
`status: "error"`. New failure modes are `AppError` subclasses with their own `error_code`. An unhandled exception
is logged, rolled back and answered `500 INTERNAL_ERROR` with no traceback (Django's debug page only with DEBUG on).

## Alternatives considered
- **One strict shape now**, replacing the old keys. Rejected by the developer (2026-11-12): hmis_fe, the CARE
  frontend and the mobile app would all have to change their error handling in the same release.
- **Leave each handler's shape alone.** Rejected: clients keep parsing message text, which the standard forbids.

## Consequences
- Clients can switch to `error_code` at their own pace; once all have, the old keys can be removed in a
  breaking, versioned change (follow-up).
- A DRF `ValidationError("text")` raised on the global (non-EMR) handler still returns a bare JSON list, which
  can't carry extra keys without changing its shape; those endpoints are upstream CARE ones.
- `status_code` now duplicates the HTTP status in every error body.
