"""Front-desk registration: create and edit."""

from django.db import transaction
from django.http import Http404
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from care.emr.api.viewsets.patient import PatientViewSet
from care.emr.locks.billing import PatientCreateLock
from care.emr.models import Patient
from care.emr.resources.patient.spec import PatientRetrieveSpec
from care.utils.shortcuts import get_object_or_404
from care.utils.time_util import care_now
from hmis.billing import sync_billing_tags
from hmis.constants import (
    NO_PHONE,
    PatientNumberSeries,
)
from hmis.contact import is_desk_phone
from hmis.duplicates import find_matches
from hmis.models import (
    ArtCouple,
    CampParticipant,
    PatientDocument,
    PatientEventActions,
    PatientEventChannels,
    RegistrationAllergy,
)
from hmis.patient_events import changed_fields, field_snapshot, record_patient_event
from hmis.restricted import can_see_identity, is_restricted
from hmis.serializers import (
    serialize_registration,
    serialize_restricted_registration,
)
from hmis.services import (
    attach_documents,
    emergency_desk_phone,
    emergency_encounters,
    issue_patient_number,
    missing_documents,
    patient_number,
    staged_documents,
    unit_code,
)
from hmis.specs import (
    DeskRegisterSpec,
    DeskRegistrationUpdateSpec,
    RegistrationMatchSpec,
)
from hmis.views.base import (
    EmergencyAPIView,
    can,
    care_view,
    get_facility,
    visible_patients,
)
from hmis.vip import (
    VIP_REVEAL_DENIED,
    can_reveal_vip,
    is_masked_vip,
    log_reveal,
    vip_code,
)


def registration_columns(registration):
    """Desk registration column values (on Patient) from a RegistrationSpec.
    Phone numbers are optional; the columns keep "" for none."""
    details = registration.model_dump(exclude={"allergies"})
    return {
        key: "" if value is None and key.endswith(("_number", "_phone")) else value
        for key, value in details.items()
    }


DESK_PATIENT_RELATED = ("registration_facility", "vip_flagged_by", "registered_by")


def save_desk_registration(
    patient, details, user, facility, allergies=(), *, replace_allergies=False
):
    """Writes the desk registration columns onto the patient, after Care's own
    create or update so Care's save can't overwrite them (update_fields).
    The first desk write registers the patient: registered_at, registered_by
    and registration_facility are set then and kept on later edits. Then the
    allergies, and the payer tags (billing.sync_billing_tags)."""
    for key, value in details.items():
        setattr(patient, key, value)
    fields = [*details, "vip_flagged_by", "updated_by", "modified_date"]
    if patient.registered_at is None:
        patient.registered_at = care_now()
        patient.registered_by = user
        patient.registration_facility = facility
        fields += ["registered_at", "registered_by", "registration_facility"]
    # Whoever first flagged the VIP stays recorded while the flag is on.
    if not details.get("is_vip"):
        patient.vip_flagged_by = None
    elif patient.vip_flagged_by is None:
        patient.vip_flagged_by = user
    patient.updated_by = user
    patient.save(update_fields=fields)
    if replace_allergies:
        patient.desk_allergies.all().delete()
    RegistrationAllergy.objects.bulk_create(
        RegistrationAllergy(patient=patient, **allergy.model_dump())
        for allergy in allergies
    )
    sync_billing_tags(patient)


def desk_patient(patient_id):
    """The patient with what serialize_registration reads, from the database
    (after Care's save)."""
    return (
        Patient.objects.select_related(*DESK_PATIENT_RELATED)
        .prefetch_related("desk_allergies")
        .get(external_id=patient_id)
    )


def apply_desk_phone(user, facility, mobile_owner, patient_body):
    """A patient with no phone is filed under the facility's desk number,
    which takes registration access at that facility on create and edit
    alike; the desk number typed in as the patient's own is refused."""
    if mobile_owner == NO_PHONE:
        if not can("can_register_patient_at_facility_obj", user, facility):
            raise PermissionDenied("You do not have access to this facility")
        patient_body["phone_number"] = emergency_desk_phone(facility)
    elif is_desk_phone(patient_body.get("phone_number")):
        raise ValidationError("Select No phone instead of entering the desk number")


class RegistrationView(EmergencyAPIView):
    """Front-desk registration: creates the Care patient, writes its desk
    registration columns, an IVF partner and the desk documents in one
    transaction."""

    def post(self, request):
        spec = DeskRegisterSpec.model_validate(request.data)
        facility = get_facility(spec.facility) if spec.facility else None
        details = registration_columns(spec.registration)
        patient_body = dict(spec.patient)
        apply_desk_phone(
            request.user, facility, spec.registration.mobile_owner, patient_body
        )
        couple = spec.couple
        partner = couple.partner if couple else None
        if set(spec.documents) & set(partner.documents if partner else []):
            raise ValidationError("A document can't belong to both partners")

        if facility:
            unit_code(facility)

        with transaction.atomic():
            documents = staged_documents(request.user, spec.documents)
            partner_documents = (
                staged_documents(request.user, partner.documents) if partner else []
            )
            missing = missing_documents(
                spec.registration, documents, couple, partner_documents
            )
            if missing:
                err = f"Upload {', '.join(missing)}"
                raise ValidationError(err)
            series = (
                PatientNumberSeries.pre_registration
                if spec.pre_registration
                else PatientNumberSeries.uhid
            )
            patient_data = care_view(PatientViewSet, request, "create").handle_create(
                patient_body
            )
            patient = Patient.objects.get(external_id=patient_data["id"])
            if facility:
                issue_patient_number(patient, facility, series)
                patient_data = PatientRetrieveSpec.serialize(patient).to_json()
            patient = Patient.objects.get(id=patient.id)
            save_desk_registration(
                patient,
                details,
                request.user,
                facility,
                spec.registration.allergies,
            )
            attach_documents(documents, patient)
            if couple:
                self.register_couple(
                    request, spec, patient, facility, series, partner_documents
                )
            record_patient_event(
                patient,
                PatientEventActions.registered,
                PatientEventChannels.desk,
                request.user,
                facility,
                details={"pre_registration": spec.pre_registration},
            )
            patient_data = PatientRetrieveSpec.serialize(patient).to_json()
            registration = serialize_registration(desk_patient(patient.external_id))

        return Response({"patient": patient_data, "registration": registration})

    def register_couple(self, request, spec, woman, facility, series, documents):
        """The partner becomes his own Care patient, at the woman's address."""
        couple = spec.couple
        partner_patient = None
        if couple.partner:
            partner = couple.partner
            # Care holds one patient-create lock until commit, so a second
            # create in the same transaction would be refused. Its job is
            # identifier uniqueness checks, and the partner has no
            # staff-entered identifiers.
            PatientCreateLock().release()
            data = care_view(PatientViewSet, request, "create").handle_create(
                {
                    "name": partner.name,
                    "gender": "male",
                    "date_of_birth": partner.date_of_birth.isoformat(),
                    "phone_number": partner.phone_number,
                    "address": spec.patient.get("address"),
                    "permanent_address": spec.patient.get("permanent_address"),
                    "pincode": spec.patient.get("pincode"),
                    "geo_organization": spec.patient.get("geo_organization"),
                }
            )
            partner_patient = Patient.objects.get(external_id=data["id"])
            if facility:
                issue_patient_number(partner_patient, facility, series)
            attach_documents(documents, partner_patient)
            record_patient_event(
                partner_patient,
                PatientEventActions.registered,
                PatientEventChannels.ivf_partner,
                request.user,
                facility,
                details={"pre_registration": spec.pre_registration},
            )
        ArtCouple.objects.create(
            woman=woman,
            partner=partner_patient,
            facility=facility,
            single_woman=couple.single_woman,
            art_consent=couple.art_consent,
            partner_identity_card_type=couple.partner.identity_card_type
            if couple.partner
            else "",
            partner_identity_number_last4=couple.partner.identity_number_last4
            if couple.partner
            else "",
            partner_abha_number=couple.partner.abha_number if couple.partner else "",
            partner_abha_address=couple.partner.abha_address if couple.partner else "",
            created_by=request.user,
            updated_by=request.user,
        )


class PatientRegistrationView(EmergencyAPIView):
    def get(self, request, patient_id):
        patient = get_object_or_404(
            visible_patients(request.user)
            .select_related(*DESK_PATIENT_RELATED)
            .prefetch_related("desk_allergies"),
            external_id=patient_id,
        )
        if not can("can_view_patient_obj", request.user, patient):
            raise PermissionDenied("You do not have permission to view this patient")
        # A camp pre-registration (outreach.create_camp_patient) has the desk
        # columns already, so the desk's edit form opens with them.
        if patient.registered_at is None and not patient.camp_patient_id:
            # The frontend reads 404 as "not registered at the desk".
            raise Http404("This patient has no desk registration")
        if is_restricted(patient) and not can_see_identity(request.user, patient):
            return Response(serialize_restricted_registration(patient))
        data = serialize_registration(patient)
        if is_masked_vip(patient):
            # The edit form needs the name parts, so opening it is a logged
            # reveal (VIP access only); every other view gets the VIP code
            # (hmis.vip).
            if request.query_params.get("reveal") == "edit":
                if not can_reveal_vip(request.user):
                    raise PermissionDenied(VIP_REVEAL_DENIED)
                log_reveal(patient, request.user, "edit")
            else:
                data = mask_vip_registration(data, patient)
        return Response(data)

    def put(self, request, patient_id):
        """Edits a registered patient with the registration form: Care's own
        patient update, then the desk columns (registering a patient the desk
        hasn't, e.g. one registered elsewhere first). The UHID is kept."""
        patient = get_object_or_404(
            visible_patients(request.user), external_id=patient_id
        )
        if not can("can_write_patient_obj", request.user, patient):
            raise PermissionDenied("You do not have permission to edit this patient")
        if is_restricted(patient) and not can_see_identity(request.user, patient):
            raise PermissionDenied("This patient's record is restricted")
        # The edit form carries the name, which only VIP access may see.
        if is_masked_vip(patient) and not can_reveal_vip(request.user):
            raise PermissionDenied(VIP_REVEAL_DENIED)
        if (
            emergency_encounters()
            .filter(patient=patient, converted_at__isnull=True)
            .exists()
        ):
            raise ValidationError("Complete the patient's emergency registration first")
        spec = DeskRegistrationUpdateSpec.model_validate(request.data)
        facility = get_facility(spec.facility) if spec.facility else None
        details = registration_columns(spec.registration)
        patient_body = dict(spec.patient)
        apply_desk_phone(
            request.user, facility, spec.registration.mobile_owner, patient_body
        )

        with transaction.atomic():
            before = field_snapshot(patient)
            first_registration = patient.registered_at is None
            documents = staged_documents(request.user, spec.documents)
            existing = list(PatientDocument.objects.filter(patient=patient))
            missing = missing_documents(spec.registration, existing + documents)
            if missing:
                err = f"Upload {', '.join(missing)}"
                raise ValidationError(err)
            care_view(
                PatientViewSet, request, "update", external_id=str(patient_id)
            ).handle_update(patient, patient_body)
            patient = Patient.objects.get(id=patient.id)
            save_desk_registration(
                patient,
                details,
                request.user,
                facility,
                spec.registration.allergies,
                replace_allergies=True,
            )
            attach_documents(documents, patient)
            had_uhid = patient_number(patient, PatientNumberSeries.uhid) is not None
            if spec.convert_to_uhid:
                issue_patient_number(patient, facility)
                # A camp capture counts as registered once they have a UHID.
                CampParticipant.objects.filter(patient=patient, status="open").update(
                    status="registered"
                )
            patient.refresh_from_db()
            details = {"fields": changed_fields(before, field_snapshot(patient))}
            if documents:
                details["documents_added"] = len(documents)
            if spec.convert_to_uhid and not had_uhid:
                details["uhid_issued"] = True
            record_patient_event(
                patient,
                PatientEventActions.registered
                if first_registration
                else PatientEventActions.registration_updated,
                PatientEventChannels.desk,
                request.user,
                facility or patient.registration_facility,
                details=details,
            )
            patient_data = PatientRetrieveSpec.serialize(patient).to_json()
            registration = serialize_registration(desk_patient(patient.external_id))

        return Response({"patient": patient_data, "registration": registration})


def mask_vip_registration(data, patient):
    """A VIP's desk record without their name: the VIP code is the first name."""
    return {
        **data,
        "first_name": vip_code(patient),
        "middle_name": "",
        "last_name": "",
        "vip_code": vip_code(patient),
    }


class VipRevealView(EmergencyAPIView):
    """Shows a VIP's name to the staff member who asks, and logs that they did
    (D29). Only a user whose role has can_reveal_vip_name may reveal it;
    superusers don't bypass it."""

    def post(self, request, patient_id):
        patient = get_object_or_404(
            visible_patients(request.user), external_id=patient_id
        )
        if not can("can_view_patient_obj", request.user, patient):
            raise PermissionDenied("You do not have permission to view this patient")
        if is_restricted(patient) and not can_see_identity(request.user, patient):
            raise PermissionDenied("This patient's record is restricted")
        if not patient.is_vip:
            raise ValidationError("This patient isn't a VIP")
        if not can_reveal_vip(request.user):
            raise PermissionDenied(VIP_REVEAL_DENIED)
        log_reveal(patient, request.user, "reveal")
        return Response({"name": patient.name, "vip_code": vip_code(patient)})


class RegistrationMatchView(EmergencyAPIView):
    """Existing patients the person being registered may already be: same
    mobile, same ID, or same name and birth (hmis.duplicates). The desk asks
    before saving; it never blocks registration."""

    def post(self, request):
        spec = RegistrationMatchSpec.model_validate(request.data)
        return Response({"results": find_matches(request.user, spec)})
