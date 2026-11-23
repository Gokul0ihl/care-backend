"""The patient's saved addresses in the mobile app (addressesApi.ts), scoped to
the patient behind the access token. See docs/mobile-app-login.md in the
frontend repo.

    GET    api/v1/addresses               list, default first
    POST   api/v1/addresses               add
    PUT    api/v1/addresses/<id>          replace
    DELETE api/v1/addresses/<id>          remove (returns the removed address)
    PATCH  api/v1/addresses/<id>/default  make it the default
"""

from django.db import transaction
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError

from care.emr.models import Patient
from hmis.mobile_registration import StrictSerializer, validated
from hmis.models import PatientAddress
from hmis.views.mobile import MobileView, ok

# Bounds a patient's address book; the app never needs more.
MAX_ADDRESSES = 20


class AddressFields(StrictSerializer):
    label = serializers.ChoiceField(choices=PatientAddress.LABELS)
    service_types = serializers.ListField(
        child=serializers.ChoiceField(choices=PatientAddress.SERVICE_TYPES),
        allow_empty=False,
        max_length=len(PatientAddress.SERVICE_TYPES),
    )
    address_line1 = serializers.CharField(min_length=3, max_length=500)
    address_line2 = serializers.CharField(
        max_length=500, required=False, allow_blank=True, allow_null=True
    )
    city = serializers.CharField(min_length=2, max_length=100)
    state = serializers.CharField(min_length=2, max_length=100)
    pincode = serializers.RegexField(
        r"^[1-9][0-9]{5}$",
        error_messages={"invalid": "Enter a valid 6-digit pincode."},
    )
    is_default = serializers.BooleanField(required=False, default=False)

    def validate_service_types(self, value):
        # Keep the app's order, drop repeats.
        return list(dict.fromkeys(value))

    def validate_address_line2(self, value):
        return value or ""


def address_data(address, account_id):
    return {
        "id": str(address.id),
        "user_id": str(account_id),
        "label": address.label,
        "service_types": address.service_types,
        "address_line1": address.address_line1,
        "address_line2": address.address_line2 or None,
        "city": address.city,
        "state": address.state,
        "pincode": address.pincode,
        "is_default": address.is_default,
    }


def lock_patient(principal):
    """Serialises address-book writes for one patient, so the one-default rule
    can't race."""
    Patient.objects.select_for_update().filter(pk=principal.patient.pk).first()


def own_address(principal, address_id):
    address = PatientAddress.objects.filter(
        pk=address_id, patient=principal.patient
    ).first()
    if address is None:
        raise NotFound("Address not found.")
    return address


def make_default(address):
    PatientAddress.objects.filter(patient=address.patient_id, is_default=True).exclude(
        pk=address.pk
    ).update(is_default=False)
    address.is_default = True


class AddressListView(MobileView):
    def get(self, request):
        addresses = PatientAddress.objects.filter(patient=request.user.patient)
        return ok([address_data(a, request.user.account.id) for a in addresses])

    def post(self, request):
        data = validated(AddressFields, request.data)
        with transaction.atomic():
            lock_patient(request.user)
            existing = PatientAddress.objects.filter(patient=request.user.patient)
            count = existing.count()
            if count >= MAX_ADDRESSES:
                raise ValidationError(
                    {"address": f"You can save up to {MAX_ADDRESSES} addresses."}
                )
            address = PatientAddress(
                patient=request.user.patient,
                **{k: v for k, v in data.items() if k != "is_default"},
            )
            # The first address is the default whatever was asked.
            if data["is_default"] or count == 0:
                make_default(address)
            address.save()
        return ok(
            address_data(address, request.user.account.id),
            "Address added",
            status.HTTP_201_CREATED,
        )


class AddressDetailView(MobileView):
    def put(self, request, address_id):
        data = validated(AddressFields, request.data)
        with transaction.atomic():
            lock_patient(request.user)
            address = own_address(request.user, address_id)
            for field, value in data.items():
                if field != "is_default":
                    setattr(address, field, value)
            if data["is_default"]:
                make_default(address)
            elif address.is_default:
                # Turning the switch off just leaves no default.
                address.is_default = False
            address.save()
        return ok(address_data(address, request.user.account.id), "Address updated")

    def delete(self, request, address_id):
        with transaction.atomic():
            lock_patient(request.user)
            address = own_address(request.user, address_id)
            removed = address_data(address, request.user.account.id)
            address.delete()
        return ok(removed, "Address removed")


class AddressDefaultView(MobileView):
    def patch(self, request, address_id):
        with transaction.atomic():
            lock_patient(request.user)
            address = own_address(request.user, address_id)
            make_default(address)
            address.save()
        return ok(address_data(address, request.user.account.id), "Default address set")
