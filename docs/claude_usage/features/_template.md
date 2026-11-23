---
version: 1.0
last_updated: YYYY-MM-DD
owner: <owner>
last_reviewed: YYYY-MM-DD
status: unverified
---

# Feature Context: <Feature Name>

> Priority and conflict rules: `docs/claude_usage/ai_priority.md` (canonical, do not restate).
> This file is loaded **on demand** for its feature — never preloaded with the others.
> Copy this file to `<feature>.md`, then add the feature to `README.md` in this folder.

## Changelog

| Date | What changed, and what it was before |
|---|---|

## 1. Feature Overview

**Purpose** — the business problem this solves, readable by someone non-technical.
**Priority** — Critical / High / Medium / Low.
**Lifecycle** — Planned / In progress / Production.

## 2. Business Requirements

**User story** — As a <user>, I want to <action>, so that <outcome>.

**Acceptance criteria** — `Given … when … then …`, one per line. These become the test list.

**Out of scope** — what this deliberately does not cover.

## 3. Workflow

**Main flow** — numbered steps, user action to system response.

**Alternate flows** — one short block per scenario.

| Failure scenario | Expected behaviour |
|---|---|

## 4. Business Rules

Rules use this feature's prefix: `<PREFIX>-1`, `<PREFIX>-2`, … Each: description · condition · expected
result. A formula is written exactly, with a one-sentence plain-language gloss under it — or "none".

> A feature rule must not contradict a core rule in `business_context.md`. If it must, change
> `business_context.md` first (with sign-off).

| Edge case | Expected outcome |
|---|---|

## 5. Data Requirements

| Field | Type | Required | Constraints |
|---|---|---|---|

**Entities affected** and **relationships** — links, cardinality, where else they are used.

## 6. Dependencies

| Upstream / downstream system or feature | Purpose |
|---|---|

## 7. API / Integration Requirements

| Method | Endpoint | Sync / async |
|---|---|---|

**External calls** and their timeout / retry / fallback behaviour. Conforms to
`docs/claude_usage/architecture/api_standards.md`.

## 8. Security & Validation

| Validation rule | `ERROR_CODE` | HTTP status | Message | Blocking / warning |
|---|---|---|---|---|

**Sanitization** — trimming, casing, defaults applied before storage.
**Authorization** — the permission codes that gate each action (never a role name).
**Sensitive data** — what needs special handling.

## 9. Test Scenarios

**Happy path · negative cases · edge cases.** Each one lands in exactly one list: ✅ automated here,
🤖 handed to QA (with a case ID), or 📋 manual (with steps).

## 10. AI Implementation Rules

**Must** — follow `ai_priority.md`, Business Context, Engineering Context and this file.
**Must not** — invent business rules, add undocumented fields, change workflows or validation rules.
Every mistake already made once on this feature gets a line here.

| Open question | Owner |
|---|---|

## Key Files

Paths from the repo root. In a shared docs repo, each starts with its repo's name (`<repo>/app/…`).

| File | What it holds |
|---|---|

## Source of Truth

See `docs/claude_usage/ai_priority.md`. On a conflict, follow the higher-priority document and raise
`UNKNOWN: <detail>` rather than assume.
