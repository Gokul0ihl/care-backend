# mu-backend-core PR Review Guidelines

> Authority: `AGENTS.md`, `docs/claude_usage/ai_priority.md`, `docs/claude_usage/business_context.md`,
> `docs/claude_usage/engineering_context.md`. This file does not override them — it is the review
> checklist derived from them, for a human reviewer and the AI reviewer alike.
>
> It is also the `{guidelines}` payload `.github/scripts/pr_review.py` puts into the AI reviewer's
> system prompt, so keep every item concrete enough to check against a diff.
>
> `pr-review.yml` runs the base branch's copy of this file and of `.github/scripts/`, never the PR's
> own, so a PR cannot rewrite the rules it is reviewed against.

## Review mindset

- Review the code, not the person.
- Verify behaviour against the Jira ticket's Acceptance Criteria / Steps to Reproduce
  (the ticket format is in `.claude/agents/jira.md`), not only "does it compile".
- Cross-check against the core rules in `business_context.md` §5. A PR must never redefine them.
- Flag anything that reads as an invented business rule, status, role, field or endpoint that no doc
  describes.

## What to review

### 1. Correctness
- [ ] The change does what the ticket asks — and nothing the ticket did not ask for.
- [ ] Error paths, empty input and boundaries are handled, not only the happy path.

### 2. Separation of concerns
- [ ] Each changed module still has one reason to change. A wide multi-file diff for a small ask
      means a concern was never separated.
- [ ] No unrelated refactor bundled into a fix.

### 3. Contracts — API and data
- [ ] Shared signatures are extended or wrapped, never edited in place.
- [ ] Data shapes gain fields; an existing field is never repurposed. Payload changes are versioned.

### 4. State
- [ ] No new module-level mutable state or hidden globals between calls.

### 5. Auth and security
- [ ] Gates check a permission code, never a role name.
- [ ] No secret or credential file in the PR. CI finds them and lists them in this review's *Secrets* section;
      the AI never sees a value. Config comes from the environment, its keys listed in `.env.example`.
- [ ] Untrusted input is validated at the trust boundary.

### 6. Testing
- [ ] A fix carries a regression test for the exact bug; a test was never deleted or weakened to go green.
- [ ] A feature tests what can be automated and lists the rest as manual cases.
- [ ] Tests write the expected value out and mock only at a boundary (network, the HTTP client or API module,
      clock, another service) — a mock-was-called check alone proves nothing.

### 7. Documentation sync (mandatory, not a nit)
- [ ] Every doc describing the changed behaviour moved in the same PR (`AGENTS.md` → Doc sync) — or, in a repo
      whose docs live in a shared docs repo, in that repo's PR for the same ticket, linked from this one.
- [ ] One fact, one home: a rule, term or state is defined once and cited by its ID elsewhere (`BR-7 applies`) —
      never copied, and never said again in other words.
- [ ] A feature rule refines a core `BR` rule, never contradicts it.
- [ ] A change under `hmis/`, `care/`, `config/` carries an ADR, or the PR is labelled `no-adr-needed`.
- [ ] A pure refactor says so explicitly instead of touching docs.
- [ ] A fact only one feature needs went into that feature's doc, not `business_context.md` or
      `engineering_context.md`, which load on every task.

### 8. Code quality
- [ ] No dead or commented-out code, no unused imports.
- [ ] No abstraction with one user, no dependency added for what a few lines do.
- [ ] A new dependency is maintained, has no open advisory for the version added, and is the exact name its
      docs use.
- [ ] Weight this below 1–7: formatters and linters already catch most of it.

### 9. Backend — API and data
- [ ] Every new or changed route checks the caller's permission on the server, and loads a record scoped
      to what that caller may reach — never by its ID alone (API1, API5).
- [ ] A request model accepts only the fields the caller may set; a response returns only the fields the
      caller may see — never a whole database object (API3).
- [ ] Input is validated by schema at the boundary; queries and shell calls take parameters, never strings
      built from input.
- [ ] A list has a maximum page size, an upload or body a size limit, and a costly or abusable flow (login,
      OTP, export, checkout) a rate limit (API4, API6).
- [ ] A URL taken from input is checked against an allowlist before the server fetches it (API7); every
      outbound call has a timeout, and a third-party response is validated like user input (API10).
- [ ] Writes that belong together run in one transaction; a create or payment that may be retried is
      idempotent (an idempotency key or a unique constraint).
- [ ] A migration can be rolled back, or the PR says how; a column is dropped only after no code reads it
      (expand, then contract); a backfill on a large table runs in batches, apart from the schema change.
- [ ] A new query on a growing table has an index for its filter; no query runs inside a loop over results.
- [ ] Errors return the repo's error shape — no stack trace, SQL or internal ID; logs carry context but no
      secret or personal data.
- [ ] A state change the business rules audit writes its audit record in the same transaction.
- [ ] A contract change is additive, or versioned — the schema or OpenAPI updated and its consumers named
      (API9).

#### Jobs and workers
- [ ] A job is safe to run twice: delivery is at-least-once, so a retry never double-charges, double-sends
      or duplicates a row (deduplicate on a stable key).
- [ ] Retries are capped, with backoff and jitter; only an idempotent step is retried; a message that keeps
      failing goes to a dead-letter queue or a failed state — never an endless retry.
- [ ] Every external call has a timeout; a stuck job can't hold a lock or a worker forever.
- [ ] On shutdown a worker finishes or hands back the work in flight.
- [ ] Two workers can't take the same item (a lock, a claim column, or the queue's visibility timeout).
- [ ] A new or changed schedule names its time zone and what happens when a run is missed or overlaps.

### 10. Django / CARE specifics
- [ ] A new POH endpoint subclasses `EmergencyAPIView` (`hmis/views/base.py`) and parses input with a Pydantic
      spec in `hmis/specs.py`; CARE create/update logic is reused through `care_view(...)`, not copied.
- [ ] Every gate is `AuthorizationController.call("<permission code>", ...)` (or `can(...)`) on the object being
      touched; querysets are scoped to the caller's facility / organization.
- [ ] Any new response carrying a patient goes through CARE's patient serialization (so `mask_patient` hides
      restricted patients, `hmis/restricted.py`) or checks `can_see_identity` itself.
- [ ] "Today" is `timezone.localdate()` and timestamps are `timezone.now()` / `care_now()` (ADR-0001); no
      `date.today()`, no naive `datetime.now()`, and no comparison mixing the local date with a UTC date.
- [ ] A model change carries its migration (`makemigrations --check --dry-run` is clean); a change to a CARE
      model under `care/` says why a hook in `hmis/apps.py` could not do it.
- [ ] Patient creation or merge takes `PatientCreateLock`; multi-row writes run in `transaction.atomic()`;
      a Celery task that sends a message claims its row first with a conditional `update()`.
- [ ] Tests use `CareAPITestBase` and `python manage.py test`; nothing relies on `--parallel`.
- [ ] Mobile views use the patient authenticator (`hmis/mobile_auth.py`), never staff auth, and keep the
      mobile envelope; `hmis/mobile.openapi.json` is updated with any mobile contract change.
- [ ] No phone number, OTP, token, API key or restricted patient identity in a log line.


## Comment types

| Prefix | Meaning | Action required |
|---|---|---|
| `[Blocking]` | Must fix before merge | Yes |
| `[Suggestion]` | Improvement idea | No |
| `[Question]` | Needs clarification | Depends |
| `[Nit]` | Minor style issue | No |

## Merge criteria

- [ ] All `[Blocking]` comments resolved
- [ ] Two human approvals
- [ ] Every CI gate green
- [ ] Doc sync complete, or "pure refactor, no docs" stated
- [ ] Branch named `<type>-POH-<n>-<slug>` (kit `standards/1-workflow/branches.md`) and up to date with its base
