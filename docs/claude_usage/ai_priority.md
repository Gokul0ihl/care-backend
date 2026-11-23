---
version: 1.0
last_updated: 2026-11-12
owner: POH HMIS backend team
---

# AI Context Priority (Canonical)

The **single source of truth** for context priority. Do not restate this order in other files —
import this file instead (`@docs/claude_usage/ai_priority.md`) so it can never drift.

## Priority order

1. **Business Context** — core invariants and rules. Highest authority.
2. **Feature Context** — requirements for the specific feature.
3. **Engineering Context** — stack, commands, standards, conventions.
4. **Architecture Standards** — `docs/claude_usage/architecture/*`. On its own topic (API contract, security,
   deployment, system design) an architecture doc is the detail and **outranks the engineering summary** of it.
5. **Existing Codebase** — patterns already present.

## Conflict resolution

- If a lower-priority source conflicts with a higher one, the higher one wins.
- A single **feature must not override a core business rule**. If a feature truly requires changing a
  business rule, update `business_context.md` first (with sign-off), then update the feature.
- **Outside sources** — official docs, advisories, OWASP (`AGENTS.md` → *Look it up*) — rank below all
  five levels. They settle *how* to build something, never *what* the product does.
- When information is missing or sources genuinely conflict at the same level, output
  `UNKNOWN: <what is missing>` and request clarification. Do not guess.

## What sits at each level

| Level | Files |
|---|---|
| 1 | `business_context.md` — glossary, roles, lifecycle, core rules `BR-1..BR-n` |
| 2 | `features/<feature>.md` — one per capability, loaded **on demand** (index: `features/README.md`) |
| 3 | `engineering_context.md` — stack, commands, key files, conventions, repo additions to Done (§8). In a shared docs repo: `repos/<repo>/engineering_context.md`, one per code repo — read the one for the repo you work in |
| 4 | `architecture/*` — `system_design`, `api_standards`, `security_standards`, `deployment_standards` |
| 5 | the codebase |

**Rule numbering.** Core invariants are `BR-1..BR-n` and live only in `business_context.md`. A feature
file numbers its own rules with a prefix (`LOGIN-1`, `ORDER-4`, …) so the two can never be confused. A
feature rule may **refine** a core rule but never contradict it.

**One fact, one home.** A rule, term or state is written once, in its home above, and every other doc cites its
ID (`BR-7 applies`) instead of copying the text — a copy drifts, a pointer can't.

**Do not preload `features/*`.** Loading every feature file blows the context window and degrades output.
Read the one for the task at hand.

## Doc status

| `status:` | Means | Trust it |
|---|---|---|
| `Draft` | written by setup for a new repo — mostly `UNKNOWN`, filled in as the product takes shape | for what it says; the gaps are real gaps |
| `unverified` | written by setup from a reading of existing code | as a lead — confirm against the code before relying on it, and say so |
| `Active` | a human has checked it against the product | yes |

Only a person moves a doc to `Active`.
