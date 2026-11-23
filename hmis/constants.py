from django.db import models


class TriageChoices(models.TextChoices):
    red = "red", "Red - Immediate"
    yellow = "yellow", "Yellow - Urgent"
    green = "green", "Green - Delayed"
    black = "black", "Black - Deceased on Arrival"


# Care's Encounter.priority has no "deceased on arrival" value, so Black keeps
# the encounter at emergency priority and the triage itself is Encounter.triage.
TRIAGE_PRIORITY = {
    TriageChoices.red: "emergency",
    TriageChoices.yellow: "urgent",
    TriageChoices.green: "routine",
    TriageChoices.black: "emergency",
}

MLC_NATURES = [
    "Road accident",
    "Assault",
    "Burn",
    "Poisoning",
    "Suicide attempt",
    "Bite",
    "Sexual assault",
    "Fall",
]

# Emergency quick registration (v11 §7.1). Stored as plain text columns.
CHIEF_COMPLAINTS = [
    "Chest pain",
    "Breathlessness",
    "Trauma - road traffic",
    "Fall",
    "Burns",
    "Poisoning",
    "Assault",
    "Seizure",
    "Unconscious",
    "Bleeding",
    "Labour",
    "Other",
]

ARRIVAL_MODES = [
    "Walked in",
    "POH ambulance",
    "108 ambulance",
    "Police",
    "Transfer from another hospital",
]


# Front-desk registration (POH Front Desk v11 prototype, v12.1 rules). Stored as
# plain text columns; the specs check each value against these lists.
REGISTRATION_TYPES = ["DOM", "TPA", "CORP", "STAFF", "GOVT", "INT", "NRI", "CPL"]
INTERNATIONAL_TYPES = ["INT", "NRI"]
TITLES = ["Mr", "Master", "Ms", "Mrs", "Dr", "Mx"]
MARITAL_STATUSES = ["married", "single", "divorced", "widowed", "separated"]
GUARDIAN_RELATIONSHIPS = ["S/O", "D/O", "Ward of"]
# Who a phone number belongs to (main mobile and WhatsApp). "Parent" and
# "Relative" stay valid for main mobiles registered before the full list.
PHONE_OWNERS = [
    "Self",
    "Father",
    "Mother",
    "Spouse",
    "Son",
    "Daughter",
    "Brother",
    "Sister",
    "Guardian",
    "Friend",
    "Other",
]
# The patient has no phone of their own: they are filed under the desk number.
NO_PHONE = "No phone"
MOBILE_OWNERS = [*PHONE_OWNERS, "Parent", "Relative", NO_PHONE]
# The alternative mobile's owner: the forms offer Self, Spouse, Son/Daughter,
# Parent and Relative; the older values stay valid for records saved before.
ALTERNATE_PHONE_OWNERS = [*PHONE_OWNERS, "Son/Daughter", "Parent", "Relative"]
NATIONALITY_CATEGORIES = ["Indian resident", "NRI", "OCI-PIO", "Foreign", "Refugee"]
IDENTITY_CARD_TYPES = [
    "aadhaar",
    "pan",
    "passport",
    "voter_id",
    "driving_license",
    "nrega",
    "birth_certificate",
    "oci_card",
    "unhcr_card",
]
ABHA_STATUSES = ["has", "create", "declined", "not_now"]
VISA_TYPES = [
    "Medical (MED)",
    "Medical attendant (MED-X)",
    "e-Medical",
    "Tourist",
    "Business",
    "Employment",
    "Student",
    "OCI — visa-free",
    "Nepal / Bhutan",
]
# No visa to date or attach: OCI card holders and Nepal / Bhutan citizens.
VISA_EXEMPT = ["OCI — visa-free", "Nepal / Bhutan", "Not required"]
# Values saved before the v15 list; still accepted so old records stay valid.
LEGACY_VISA_TYPES = ["Medical", "Medical attendant", "Not required"]
FRRO_C_FORM = [
    "Auto-file within 24 h",
    "Already filed by hotel",
    "Not required (OCI / Nepal / Bhutan)",
]
ALLERGY_STATUSES = ["nka", "has", "unable"]
ALLERGY_SEVERITIES = ["mild", "moderate", "severe", "life_threatening"]
ASSISTANCE_NEEDS = [
    "Wheelchair",
    "Stretcher",
    "Hearing impairment",
    "Visual impairment",
    "Speech impairment",
    "Attendant required",
    "Pacemaker / implant",
]
PREGNANCY_STATUSES = ["not_pregnant", "pregnant", "unknown"]
STAFF_CATEGORIES = [
    "Doctor",
    "Nurse",
    "Paramedical",
    "Administration",
    "Support staff",
    "Other",
]
# Staff payer names: the employee themselves, or a family member they cover.
STAFF_SELF = "POH staff — self"
STAFF_DEPENDANT = "POH staff — dependant"
STAFF_PAYERS = [STAFF_SELF, STAFF_DEPENDANT]
PAYER_TYPES = [
    "Self",
    "Corporate",
    "Insurance/TPA",
    "Govt scheme",
    "Staff",
    "International",
]
# The payer types each registration type allows. A payer-named type (TPA, CORP,
# STAFF, GOVT) has only its own payer. International and NRI patients have no
# Indian government scheme or staff payer; a domestic patient has no
# international sponsor.
DOMESTIC_PAYER_TYPES = ["Self", "Corporate", "Insurance/TPA", "Govt scheme", "Staff"]
INTERNATIONAL_PAYER_TYPES = ["Self", "Corporate", "Insurance/TPA", "International"]
REGISTRATION_PAYER_TYPES = {
    "DOM": DOMESTIC_PAYER_TYPES,
    "CPL": DOMESTIC_PAYER_TYPES,
    "TPA": ["Insurance/TPA"],
    "CORP": ["Corporate"],
    "STAFF": ["Staff"],
    "GOVT": ["Govt scheme"],
    "INT": INTERNATIONAL_PAYER_TYPES,
    "NRI": INTERNATIONAL_PAYER_TYPES,
}

# A PM-JAY (Ayushman Bharat) card has no validity date.
PMJAY = "Ayushman Bharat — PM-JAY"

# The government schemes a patient can register under (payer type "Govt scheme").
GOVT_SCHEMES = ["CGHS", "ECHS", "ESIC", "DGEHS", PMJAY]

RELIGIONS = [
    "Hindu",
    "Muslim",
    "Christian",
    "Sikh",
    "Buddhist",
    "Jain",
    "Parsi",
    "Jewish",
    "Other",
    "Prefer not to say",
]
# v12.1 M06: the 22 Eighth Schedule languages, English and foreign languages.
EIGHTH_SCHEDULE_LANGUAGES = [
    "Assamese",
    "Bengali",
    "Bodo",
    "Dogri",
    "Gujarati",
    "Hindi",
    "Kannada",
    "Kashmiri",
    "Konkani",
    "Maithili",
    "Malayalam",
    "Manipuri",
    "Marathi",
    "Nepali",
    "Odia",
    "Punjabi",
    "Sanskrit",
    "Santali",
    "Sindhi",
    "Tamil",
    "Telugu",
    "Urdu",
]
FOREIGN_LANGUAGES = [
    "Arabic",
    "Dari",
    "French",
    "Pashto",
    "Russian",
    "Swahili",
    "Uzbek",
    "Other",
]
LANGUAGES = ["English", *EIGHTH_SCHEDULE_LANGUAGES, *FOREIGN_LANGUAGES]
CONSENT_GIVERS = ["The patient", "Spouse", "Parent", "Guardian", "Next of kin"]
CONSENT_METHODS = ["Signature", "Scanned form", "Thumb impression"]
COMMUNICATION_CHANNELS = ["WhatsApp", "SMS", "Phone call", "IVR", "Email"]
PROMOTION_PURPOSES = [
    "Health tips",
    "Newsletters",
    "Camps",
    "Offers & promotions",
    "News & updates",
]

# Counter-entered sources only. Digital arrival must come from its own flow,
# never from a receptionist choosing it during desk registration (D38/R28).
DESK_ARRIVAL_SOURCES = [
    "Walk-in",
    "Our own doctor",
    "Outside doctor",
    "Another hospital",
    "Health camp",
    "Corporate tie-up",
    "Call centre",
    "Insurance network",
    "Ambulance / police",
]


# How the patient will be seen. The appointment fields themselves live on Care's
# TokenBooking (care/emr/resources/scheduling/slot/appointment.py); quick
# registration uses this list too.
class ConsultationTypes(models.TextChoices):
    in_person = "in_person", "In person"
    video = "video", "Video consultation"
    home_visit = "home_visit", "Home visit"


# Patient numbers (v12.1 identifier scheme). Each series is a Care identifier
# config this app maintains, so staff can't edit the values.
class PatientNumberSeries(models.TextChoices):
    uhid = "POH", "UHID"
    pre_registration = "PRE", "Pre-registration reference"
    unknown = "UNK", "Unknown patient ID"


PATIENT_NUMBER_SYSTEMS = {
    PatientNumberSeries.uhid: "care_emergency/uhid",
    PatientNumberSeries.pre_registration: "care_emergency/pre-registration",
    PatientNumberSeries.unknown: "care_emergency/unknown-patient",
}

# Unit codes are printed in every number, e.g. LN in POH-LN-0010294.
UNIT_CODE_PATTERN = r"^[A-Z]{2,4}$"


# Front-desk documents (v12.1 D37, D43). The file is a Care FileUpload of the
# patient; PatientDocument records what it is, which side and how it was captured.
class DocumentCategories(models.TextChoices):
    government_id = "government_id", "Government ID"
    payer_card = "payer_card", "Payer card"
    passport = "passport", "Passport"
    visa = "visa", "Visa"
    marriage_certificate = "marriage_certificate", "Marriage certificate"
    previous_prescription = "previous_prescription", "Previous prescription"
    referral_letter = "referral_letter", "Referral letter"
    diagnostic_report = "diagnostic_report", "Diagnostic report"
    discharge_summary = "discharge_summary", "Discharge summary"
    c_form = "c_form", "C-Form (FRRO)"
    corporate_letter = "corporate_letter", "Corporate authorisation letter"
    birth_notification = "birth_notification", "Birth notification"
    camp_card = "camp_card", "Camp card"
    # Signed consent to merge two records of the same patient.
    merge_consent = "merge_consent", "Merge consent"
    other = "other", "Other"


class DocumentSides(models.TextChoices):
    front = "front", "Front"
    back = "back", "Back"
    single = "single", "Single page"


class CaptureMethods(models.TextChoices):
    photographed = "photographed", "Photographed"
    scanned = "scanned", "Scanned"
    uploaded = "uploaded", "Uploaded"


# Care's own categories for the FileUpload behind each document.
DOCUMENT_FILE_CATEGORY = {
    DocumentCategories.government_id: "identity_proof",
    DocumentCategories.passport: "identity_proof",
    DocumentCategories.visa: "identity_proof",
    DocumentCategories.merge_consent: "consent_attachment",
}


# IVF / ART couples (v12.1 D45, R51, R52; ART Act 2021 s.21(g)).
ART_WOMAN_AGES = (21, 50)
ART_MAN_AGES = (21, 55)
# Newborn registration (born at the facility).
DELIVERY_TYPES = [
    "Normal vaginal",
    "Assisted vaginal",
    "Breech",
    "Elective caesarean",
    "Emergency caesarean",
]
NEWBORN_GENDERS = ["male", "female", "other"]
NEWBORN_MAX_BABIES = 4
NEWBORN_GESTATION_WEEKS = (22, 44)
NEWBORN_WEIGHT_GRAMS = (300, 6000)
NEWBORN_LENGTH_CM = (20, 70)
NEWBORN_HEAD_CM = (15, 50)
# How long after birth a baby can still be registered as a newborn.
NEWBORN_REGISTRATION_DAYS = 28


# Statutory confidentiality (v12.1 D30, R32; MTP, POCSO, HIV, MHCA). Raised by
# the treating clinician, never at the counter; masks the patient everywhere.
class StatutoryCategories(models.TextChoices):
    mtp = "mtp", "MTP"
    pocso = "pocso", "POCSO"
    hiv = "hiv", "HIV"
    mental_health = "mental_health", "Mental health"
    sexual_assault = "sexual_assault", "Sexual assault"
    substance_use = "substance_use", "Substance use"


# PT- + 6 characters without the look-alikes 0, O, 1 and I.
ALIAS_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
BREAK_GLASS_HOURS = 1

# Quick registration (phone booking): how long the full-form link stays open.
QUICK_FORM_LINK_DAYS = 7

# The patient app's server (docs/app-server.md). One service account acts for
# the app. Its facility role lets it register patients and book at every
# facility, but not list patients or other people's bookings. The patient role
# is attached to each patient the app registers (Care's PatientUser), so it
# reads and edits those patients only.
APP_SERVER_USERNAME = "poh-app-server"
APP_SERVER_ROLE = "App server"
APP_SERVER_PERMISSIONS = [
    "can_create_patient",
    "can_read_facility",
    "can_view_facility_organization",
    "can_read_healthcare_service",
    "can_list_schedule",
    "can_list_booking",
    "can_write_booking",
    "can_reschedule_booking",
]
APP_PATIENT_ROLE = "App server patient"
APP_PATIENT_PERMISSIONS = ["can_list_patients", "can_write_patient"]


# The IHL config portal (Adminconfigportal/portal-api, docs in hmis_fe/docs/api-keys.md).
# It calls each client's backend with an API key that acts as this service
# account, which has no roles, and whose key scope only reaches the admin paths.
PLATFORM_USERNAME = "ihl-platform"
PLATFORM_ADMIN_PATH_PREFIX = "/api/hmis/admin/"


class ApiKeyScopes(models.TextChoices):
    full = "full", "Full: everything its user may do"
    platform_admin = "platform_admin", "IHL portal: /api/hmis/admin/ only"


# --- OPD: vitals station and visit stages (docs/opd-vitals-to-rx.md) -------


class OpdStage(models.TextChoices):
    """Where an outpatient visit is. Care's Token only knows created → in
    progress → fulfilled for one doctor's queue; the stages are ours."""

    waiting_vitals = "waiting_vitals", "Waiting for vitals"
    at_vitals = "at_vitals", "At the vitals station"
    waiting_doctor = "waiting_doctor", "Waiting for the doctor"
    with_doctor = "with_doctor", "With the doctor"
    done = "done", "Done"
    left = "left", "Left without being seen"


class OpdStationStatus(models.TextChoices):
    """OPD02: what the nurse on a vitals station is doing."""

    available = "available", "Available"
    lunch = "lunch", "Lunch break"
    emergency = "emergency", "Called to Emergency"
    ipd = "ipd", "Called to IPD"
    doctor_cabin = "doctor_cabin", "In a doctor's cabin"
    away = "away", "Away"


class VitalsSource(models.TextChoices):
    """OPD06: where a reading came from. Stored in Observation.method."""

    manual = "manual", "Manual"
    pod = "pod", "Health pod"
    device = "device", "Device"
    voice = "voice", "Spoken"
    wearable = "wearable", "Wearable"


class OpdVitalsStatus(models.TextChoices):
    current = "current", "Current"
    corrected = "corrected", "Corrected"
