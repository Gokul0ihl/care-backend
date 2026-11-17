---
version: 1.0
last_updated: 2026-11-12
owner: POH HMIS backend team
status: unverified
---

# Business Context — POH HMIS Backend (CARE)

> Priority and conflict rules: `docs/claude_usage/ai_priority.md` (do not restate them here).

> _Written by setup from the code (module docstrings in `hmis/`) and the former `CLAUDE.md` — unverified._
> The product's own business docs live in the frontend repo (`hmis_fe/docs/`) and the KB; where they and
> this file disagree, they are the better source until this file is checked.

## 1. Project Overview

### Purpose
The hospital information system backend for Pacific OneHealth (POH), built on OHC's open-source CARE EMR. It
runs the hospital's front desk — patient registration, emergency intake, patient numbers (UHID), documents,
billing, appointments — plus outreach health camps and the API behind the patient mobile app.

### Scope
**In:** CARE's EMR (patients, encounters, clinical records, scheduling, billing, inventory) as patched for POH;
POH's `hmis/` features (desk and quick registration, newborn and ART-couple registration, emergency and MLC,
UHID / pre-registration / unknown-patient numbers, desk documents, duplicate merge, statutory restriction and
break-glass, billing masters and rules, lab catalogue, PIN directory, outreach events and camps, appointment
request approvals, API keys, patient mobile API).
**Out:** the staff UI (`hmis_fe`), the patient app's own server, the AI chat assistant (`ai-service`).
UNKNOWN: the full list of CARE modules POH uses vs. leaves unused.

### Success Criteria
UNKNOWN: how success is measured.

---

## 2. Business Terminology

| Term | Definition |
|---|---|
| UHID | The permanent hospital patient number, series `POH`, printed with the unit code (e.g. `POH-LN-0010294`) |
| Pre-registration reference | A provisional number, series `PRE`, before full registration |
| Unknown patient ID | Series `UNK`, for an unidentified patient (e.g. emergency); billing keeps only this number until the patient is registered |
| Unit code | 2–4 capital letters identifying a facility (unit); printed in every patient number. POH billing rules apply only in facilities with one |
| MLC | Medico-legal case; numbered per facility (`MlcSequence`) |
| Desk registration | POH's full front-desk registration on top of CARE's patient (registration columns, allergies, documents) |
| Quick registration | A short registration; the patient can finish it through a form link sent to them |
| Statutory flag / restricted patient | A clinician-raised confidentiality flag; the patient is shown as an alias (e.g. `PT-K7M3QA`) everywhere CARE shows a patient |
| Break-glass | Time-limited access to a restricted patient's identity, recorded per user (`BreakGlassAccess`) |
| Merge | Moving a duplicate (source) patient's records into the kept (target) record; the source is soft-deleted |
| Outreach event | A health camp (CAMP), patient education session (PES), CME or webinar |
| Camp mode | Capturing participants at an approved camp, by camp staff logged in to that event |
| Service heads H1–H7 | Billing categories of the POH tariff (`hmis/billing.py`) |
| Desk phone | A shared desk number that satisfies CARE's required phone but is not a patient contact |

UNKNOWN: definitions for PES, CME accreditation, payer types, entitlements and coupons beyond what the code names.

---

## 3. Roles (Access Control)

Gates are CARE permission codes checked through `AuthorizationController`, never role names. Codes POH relies
on include `can_create_patient`, `can_write_patient_obj`, `can_view_patient_obj`, `can_list_patients`,
`can_register_patient_at_facility_obj`, `can_create_encounter_obj`, `can_manage_outreach_event`,
`can_approve_outreach_event`, `can_capture_camp_participant`, `can_write_booking`, `can_read_lab_catalogue`.

- Merge authority: write access to both patients **and** `can_destroy_payment_reconciliation_in_facility` at
  the merge facility ("desk supervisor"); superusers always.
- Seeded roles (runtime data): Volunteer, Doctor, Nurse, Staff, Pharmacist, Administrator, Facility Admin,
  Admin, Camp Staff, plus the patient app server's two roles (`hmis/app_server.py`).
- Patients are never Django users: mobile app patients sign in by OTP into a `PatientAccount`.

UNKNOWN: the signed-off role-to-permission matrix for POH.

---

## 4. Lifecycle / State Transitions

**Outreach event:** `draft` → `pending_approval` → `approved` | `rejected`; `rejected` → edit → `draft`;
`approved` → `closed` | `cancelled`. Editing an approved event makes a new version that goes back to
`draft` and needs approval again; capture pauses until it is.

UNKNOWN: patient registration, appointment request and invoice lifecycles (CARE's own state machines apply).

---

## 5. Business Rules (core invariants — do not violate)

- **BR-1** IF a patient carries a statutory flag THEN every response showing that patient masks identity and
  contact fields, except to the flagging clinicians and users with unexpired break-glass access.
- **BR-2** IF patients are merged THEN a `PatientMerge` row with a snapshot of the source is written, so the
  merge can be reversed by hand.
- **BR-3** IF an outreach event is not `approved` THEN no participants may be captured against it, and only
  CAMP or PES events capture people.
- **BR-4** IF an approved outreach event is changed THEN it becomes a new version in `draft` that needs
  approval again.
- **BR-5** IF a patient has only an unknown-patient (`UNK`) number THEN billing keeps that number until the
  patient is registered with a UHID.
- **BR-6** IF a phone number is a desk phone THEN it is never treated or shown as the patient's contact.
- **BR-7** IF a billing rule in `hmis/billing_rules.py` is broken on a CARE charge item, invoice or payment in a
  facility with a unit code THEN CARE's own endpoint refuses it with a 400.
- **BR-8** IF a reminder or other message is sent by a Celery task THEN the row is claimed first, so it is
  never sent twice.

UNKNOWN: whether these are the signed-off invariants; the full rule sets live in `hmis_fe/docs/` and the KB.

---

## 6. Feature Catalog and Dependencies

Each feature has its own file in `docs/claude_usage/features/` (index: `features/README.md`).

| Feature | Depends On |
|---|---|
| Desk registration (incl. quick, newborn, ART couple) | patient numbers, documents, PIN directory |
| Emergency registration and conversion | patient numbers (UNK, UHID), MLC |
| Patient numbers (UHID / PRE / UNK) | facility unit code |
| Desk documents | S3 file storage |
| Patient merge | registration, documents, billing |
| Restriction and break-glass | CARE patient serialization hooks |
| Billing masters and rules | CARE billing, facility unit code |
| Lab catalogue | CARE activity / charge item definitions |
| PIN directory | data.gov.in (optional) |
| Outreach events and camps | registration, lab catalogue |
| Appointment request approvals | CARE scheduling, mobile appointments |
| API keys | — |
| Patient mobile API (auth, registration, appointments, profile photo) | CARE scheduling, patient numbers |
| Patient app server integration | API keys / app server roles |

---

## 7. Data Model

CARE's `Patient`, `Encounter`, `TokenBooking`, `ChargeItem`, `Invoice`, `PaymentReconciliation`, `FileUpload`
and `Facility` are the core. POH adds: patient numbers (`PatientNumberSequence`, `PatientIdentifier` rows
per series), `PatientDocument`, `ArtCouple`, `StatutoryFlag` / `BreakGlassAccess`, `PatientMerge`,
`LabTestRule`, `ApiKey`, `AppPatientLink`, mobile accounts and sessions, outreach events with tests, staff,
costs, logins, form templates, camp sessions and participants (`hmis/models.py`).

---

## 8. Integrations

| System | Direction | Notes |
|---|---|---|
| `hmis_fe` (staff UI) | inbound | the only staff client |
| Patient mobile app | inbound | `/api/hmis/mobile/api/v1/…`, own auth and envelope |
| Patient app server | inbound | API key + app-server roles; legacy `/api/care_emergency/` routes |
| AI service (`ai-service`) | inbound | calls CARE's HTTP API for patients, slots, bookings |
| S3 / MinIO | outbound | patient documents and photos, presigned URLs |
| SMS provider | outbound | appointment reminders (`care.utils.sms`) |
| data.gov.in | outbound | monthly PIN directory refresh; skipped without `DATA_GOV_IN_API_KEY` |

UNKNOWN: retry / timeout policy for SMS and data.gov.in; ABDM integration status.

---

## 9. Reference Example (Good)

Rule: BR-3 — an outreach event captures participants only while `approved`, and only for CAMP or PES.
Entity: `OutreachEvent { external_id, number, event_type (CAMP|PES|CME|WEB), facility, name, event_date, status, ... }`
(`hmis/models.py`, logic in `hmis/outreach.py`).

---

## Source of Truth Rule

If generated code conflicts with this document, this document takes precedence (subject to
`docs/claude_usage/ai_priority.md`). AI assistants must not invent business rules, data fields, workflows
or integrations that are not defined here. When something is missing, output `UNKNOWN: <detail>` instead
of guessing.
