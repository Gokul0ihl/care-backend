# ADR-0003 — Successful POH writes are recorded in an append-only AuditEvent table by the base views

- **Status:** Proposed
- **Date:** 2026-11-12
- **Owner:** POH HMIS backend team

## Context
G19 requires every mutating endpoint to record who, what, when and which entity, best-effort and append-only
(`standards/2-code/backend.md` §8, `database.md` §3). No hmis endpoint did. CARE's `care.audit_log` middleware
logs model changes to the application log, and was off by default (`AUDIT_LOG_ENABLED=False`).

## Decision
`hmis/audit.py` records one `hmis.AuditEvent` row for every request that changes something (POST, PUT, PATCH,
DELETE) and succeeds (< 400), through `AuditedViewMixin.finalize_response` on the three POH base views:
`EmergencyAPIView`, `MobileView` and `EmergencyEncounterViewSet`. A row holds the staff user (or
`patient_account:<id>` for the mobile app), the action (`<View>.<method>`), the entity type (the view module) and
id (URL id, else the response's `id`), and the status. The write runs in its own savepoint and its failure is
logged, never raised. The model refuses `save()` on an existing row and `delete()`; the admin is read-only.
`AUDIT_LOG_ENABLED` now defaults to on in deployment settings, so CARE's own field-level log runs too.

## Alternatives considered
- **An explicit `audit_service.record(...)` call in each handler**, as the standard's example shows. Rejected for
  now: about 40 handlers, and a forgotten call is silent. The mixin can't forget, at the cost of recording the
  view rather than a domain verb.
- **Only turning on CARE's `care.audit_log`.** Rejected as the only trail: it goes to logs, not an append-only
  table, and logs rotate.

## Consequences
- Every new POH view that subclasses the base views is audited with no extra code.
- Upstream CARE viewsets (`/api/v1/...`) are not in this table; they are covered by `care.audit_log` only.
- The action is a view name, not a business verb; a handler that needs a richer record can still write one.
- The table grows with every write; retention is append-only by rule, so archiving needs its own decision.
