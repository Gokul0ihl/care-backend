"""The patient mobile app's routes, at /api/hmis/mobile/. They keep the app's
own auth paths and envelope. Appointment routes use the HMIS UUID contract
documented in docs/mobile-appointments.md in the frontend repo. A trailing
slash is accepted too."""

from django.urls import re_path

from hmis.views.mobile import (
    FcmTokenView,
    LogoutView,
    MeView,
    PhotoView,
    ProfilePhotoUploadView,
    RefreshView,
    SendOtpView,
    VerifyOtpView,
)
from hmis.views.mobile_addresses import (
    AddressDefaultView,
    AddressDetailView,
    AddressListView,
)
from hmis.views.mobile_appointments import (
    MobileAppointmentCancelView,
    MobileAppointmentDetailView,
    MobileAppointmentDoctorsView,
    MobileAppointmentFacilitiesView,
    MobileAppointmentListCreateView,
    MobileAppointmentRescheduleView,
    MobileAppointmentSlotsView,
)
from hmis.views.mobile_registration import (
    CompleteRegistrationView,
    RegistrationFacilitiesView,
)


def route(path, view, name):
    return re_path(rf"^api/v1/{path}/?$", view.as_view(), name=name)


urlpatterns = [
    route(
        "appointments/facilities",
        MobileAppointmentFacilitiesView,
        "mobile-appointment-facilities",
    ),
    route(
        r"appointments/facilities/(?P<facility_id>[0-9a-f-]{36})/doctors",
        MobileAppointmentDoctorsView,
        "mobile-appointment-doctors",
    ),
    route(
        r"appointments/facilities/(?P<facility_id>[0-9a-f-]{36})/doctors/(?P<doctor_id>[0-9a-f-]{36})/slots",
        MobileAppointmentSlotsView,
        "mobile-appointment-slots",
    ),
    route("appointments", MobileAppointmentListCreateView, "mobile-appointments"),
    route(
        r"appointments/(?P<booking_id>[0-9a-f-]{36})",
        MobileAppointmentDetailView,
        "mobile-appointment-detail",
    ),
    route(
        r"appointments/(?P<booking_id>[0-9a-f-]{36})/cancel",
        MobileAppointmentCancelView,
        "mobile-appointment-cancel",
    ),
    route(
        r"appointments/(?P<booking_id>[0-9a-f-]{36})/reschedule",
        MobileAppointmentRescheduleView,
        "mobile-appointment-reschedule",
    ),
    route(
        "auth/registration/facilities",
        RegistrationFacilitiesView,
        "mobile-registration-facilities",
    ),
    route(
        "auth/login/complete_registration",
        CompleteRegistrationView,
        "mobile-complete-registration",
    ),
    route("auth/login/send_otp", SendOtpView, "mobile-send-otp"),
    route("auth/login/verify_otp", VerifyOtpView, "mobile-verify-otp"),
    route("auth/refresh", RefreshView, "mobile-refresh"),
    route("auth/logout", LogoutView, "mobile-logout"),
    route("users/me", MeView, "mobile-me"),
    route("users/me/fcm-token", FcmTokenView, "mobile-fcm-token"),
    route("users/me/profile-photo", ProfilePhotoUploadView, "mobile-profile-photo"),
    route("users/me/photo", PhotoView, "mobile-photo"),
    route("addresses", AddressListView, "mobile-addresses"),
    route(
        r"addresses/(?P<address_id>[0-9a-f-]{36})",
        AddressDetailView,
        "mobile-address-detail",
    ),
    route(
        r"addresses/(?P<address_id>[0-9a-f-]{36})/default",
        AddressDefaultView,
        "mobile-address-default",
    ),
]
