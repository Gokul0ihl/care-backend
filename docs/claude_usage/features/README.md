# Feature Context Index

Loaded **on demand** — read only the feature you are working on, never all at once
(`docs/claude_usage/ai_priority.md`).

Every file follows the ten-section shape in `_template.md`: Feature Overview · Business Requirements ·
Workflow · Business Rules · Data Requirements · Dependencies · API / Integration · Security & Validation ·
Test Scenarios · AI Implementation Rules, then Key Files. Feature rules carry a per-feature prefix
(`LOGIN-1`, `ORDER-4`); the core invariants stay `BR-1..BR-n` in `business_context.md` and are never
renumbered inside a feature file.

**New feature → copy `_template.md`** to `<feature>.md`, fill it, and add a row below in the same change.

| Feature file | Covers | Rule prefix | Primary actor |
|---|---|---|---|
| UNKNOWN: no feature doc yet | Desk registration (desk, quick, newborn, ART couple) — `hmis/views/registration.py`, `hmis/views/quick_registration.py`, `hmis/newborn.py` | — | — |
| UNKNOWN: no feature doc yet | Emergency registration and conversion — `hmis/views/emergency.py` | — | — |
| UNKNOWN: no feature doc yet | Patient numbers (UHID / PRE / UNK) — `hmis/services.py`, `hmis/views/patient_numbers.py` | — | — |
| UNKNOWN: no feature doc yet | Desk documents — `hmis/views/documents.py` | — | — |
| UNKNOWN: no feature doc yet | Patient merge — `hmis/merge.py`, `hmis/views/patient_merge.py` | — | — |
| UNKNOWN: no feature doc yet | Restriction and break-glass — `hmis/restricted.py`, `hmis/views/restricted.py` | — | — |
| UNKNOWN: no feature doc yet | Patient contact / desk phone — `hmis/contact.py`, `hmis/views/patient_contact.py` | — | — |
| UNKNOWN: no feature doc yet | Billing masters and rules — `hmis/billing.py`, `hmis/billing_rules.py`, `hmis/concessions.py` | — | — |
| UNKNOWN: no feature doc yet | Lab catalogue — `hmis/lab_catalogue.py`, `hmis/views/lab.py` | — | — |
| UNKNOWN: no feature doc yet | PIN directory — `hmis/pincodes.py`, `hmis/views/pincodes.py` | — | — |
| UNKNOWN: no feature doc yet | Outreach events and camps — `hmis/outreach.py`, `hmis/views/outreach.py` | — | — |
| UNKNOWN: no feature doc yet | Appointment request approvals — `hmis/appointment_approvals.py`, `hmis/views/appointment_approvals.py` | — | — |
| UNKNOWN: no feature doc yet | API keys — `hmis/api_keys.py`, `hmis/views/api_keys.py` | — | — |
| UNKNOWN: no feature doc yet | Patient mobile API (auth, registration, appointments, profile photo) — `hmis/mobile_*.py`, `hmis/profile_photo.py`, `hmis/views/mobile*.py` | — | — |
| UNKNOWN: no feature doc yet | Patient app server integration — `hmis/app_server.py`, `hmis/views/app.py` | — | — |

CARE's upstream EMR features (`care/emr/`) have no feature docs here; UNKNOWN: which ones POH documents.

"Primary actor" is a reading aid, not a gate. Every action is gated on permission codes, never on a role
name.
