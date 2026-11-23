# ADR — POH HMIS Backend (CARE) (mu-backend-core)

Index of Architecture Decision Records. One file per decision, this file as the index.

**Numbering:** `NNNN-short-title.md`, four digits. Numbers are stable and never reused — a
superseded record stays, marked superseded, and the new one points back at it.

**The gate:** a PR touching `hmis/`, `care/`, `config/` must add or modify a record here, or `adr-guard.yml`
(`check_adr_sync.py`) fails it. Label the PR `no-adr-needed` for routine work with no real decision
behind it. When to write one and who accepts it: the G19 kit's `standards/1-workflow/architecture.md` §2 — in short, a
session that made a real choice writes it as `Proposed`, and only a person sets `Accepted`.

## Format

`check_adr_sync.py` reads the inline bold `Date` field, not YAML frontmatter — keep it exactly so:

```markdown
# ADR-NNNN — <decision, as a sentence>

- **Status:** Proposed | Accepted | Superseded by ADR-NNNN
- **Date:** YYYY-MM-DD
- **Owner:** <name or team>

## Context
What forced a decision. The constraint, not the history.

## Decision
What we do now. One paragraph a newcomer can act on.

## Alternatives considered
Only the ones actually weighed. A reason that isn't known is `UNKNOWN: why <option> was rejected`.

## Consequences
What gets easier, what gets harder, what we now have to keep true.
```

## Records

| Record | Decision | Status |
|---|---|---|
| [ADR-0001](0001-local-time-zone-asia-kolkata.md) | Business dates use the Asia/Kolkata local calendar (`timezone.localdate()`), not UTC | Proposed |
| [ADR-0002](0002-one-error-envelope-additive.md) | Every API error carries `error_code`, `message` and `status_code`, added beside the old keys | Proposed |
| [ADR-0003](0003-append-only-audit-table-for-poh-writes.md) | Successful POH writes are recorded in an append-only `AuditEvent` table by the base views | Proposed |
| [ADR-0004](0004-otp-only-by-sms-uploads-checked-by-bytes.md) | OTPs are always random and only sent by SMS; POH uploads are type-checked from their bytes, up to 10 MB | Proposed |

The next record is `0005`.
