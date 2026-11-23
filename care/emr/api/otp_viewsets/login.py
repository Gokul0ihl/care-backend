import logging
import secrets
import string
from datetime import timedelta

from django.conf import settings
from django.db.models import Sum
from drf_spectacular.utils import extend_schema
from pydantic import BaseModel, Field, field_validator
from rest_framework.decorators import action
from rest_framework.exceptions import Throttled, ValidationError
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle

from care.emr.api.viewsets.base import EMRBaseViewSet
from care.emr.locks.otp import OTPSendLock, OTPVerifyLock
from care.emr.resources.patient.hooks import patient_phone_allowed
from care.facility.models.patient import MobileOTP
from care.utils import sms
from care.utils.models.validators import mobile_validator
from care.utils.time_util import care_now
from config.errors import ServiceUnavailableError
from config.patient_otp_token import PatientToken

logger = logging.getLogger(__name__)


class OTPSmsNotConfiguredError(ServiceUnavailableError):
    error_code = "OTP_SMS_NOT_CONFIGURED"
    default_detail = "OTP sign-in is not available: SMS is not configured"


class OTPSmsFailedError(ServiceUnavailableError):
    error_code = "OTP_SMS_FAILED"
    default_detail = "Error while sending OTP. Contact admin."


class OTPClientThrottle(AnonRateThrottle):
    """Per client IP, across every phone number, on top of the per-number
    limits in send_otp/check_otp: stops one client texting OTPs to many
    numbers (SMS pumping) or guessing across them. Generous, because patients
    on mobile data share carrier IPs. None turns it off (tests)."""

    scope = "otp_client"

    def get_rate(self):
        return settings.OTP_CLIENT_THROTTLE_RATE


def generate_otp(size):
    return "".join(secrets.choice(string.digits) for _ in range(size))


class BaseOTPType:
    @classmethod
    def render_content(cls, otp: str) -> str:
        raise NotImplementedError

    @classmethod
    def send_window(cls) -> timedelta:
        raise NotImplementedError

    @classmethod
    def max_sends(cls) -> int:
        raise NotImplementedError


class LoginOTP(BaseOTPType):
    @classmethod
    def render_content(cls, otp: str) -> str:
        return settings.OTP_SMS_LOGIN_CONTENT.format(otp=otp)

    @classmethod
    def send_window(cls) -> timedelta:
        return timedelta(minutes=settings.OTP_SEND_WINDOW_MINUTES)

    @classmethod
    def max_sends(cls) -> int:
        return settings.OTP_MAX_SENDS_PER_WINDOW


class OTPRequestBaseSpec(BaseModel):
    phone_number: str

    @field_validator("phone_number")
    @classmethod
    def validate_phone_number(cls, value):
        try:
            mobile_validator(value)
        except Exception as e:
            msg = "Invalid phone number"
            raise ValueError(msg) from e
        if not patient_phone_allowed(value):
            raise ValueError(
                "A shared desk number cannot be used for patient OTP login"
            )
        return value


class OTPLoginSpec(OTPRequestBaseSpec):
    otp: str = Field(min_length=settings.OTP_LENGTH, max_length=settings.OTP_LENGTH)


def failure_count(phone_number: str) -> int:
    since = care_now() - timedelta(minutes=settings.OTP_LOCKOUT_MINUTES)
    total = MobileOTP.objects.filter(
        phone_number=phone_number,
        modified_date__gte=since,
        failed_attempts__gt=0,
    ).aggregate(total=Sum("failed_attempts"))["total"]
    return total or 0


def send_otp(phone_number, otp_type: type[BaseOTPType]):
    with OTPSendLock(phone_number):
        if failure_count(phone_number) >= settings.OTP_MAX_FAILURES:
            raise Throttled(detail="Too many failed login attempts. Try again later.")

        sent_otps = MobileOTP.objects.filter(
            created_date__gte=care_now() - otp_type.send_window(),
            phone_number=phone_number,
        )
        if sent_otps.count() >= otp_type.max_sends():
            raise ValidationError({"phone_number": "Max Retries has exceeded"})

        # Every OTP is random and texted. Without SMS no code can reach the
        # patient, so sending fails closed instead of falling back to a
        # fixed code anyone could use.
        if not settings.USE_SMS:
            raise OTPSmsNotConfiguredError
        otp_value = generate_otp(settings.OTP_LENGTH)
        try:
            sms.send_text_message(
                content=otp_type.render_content(otp_value),
                recipients=[phone_number],
            )
        except Exception as e:
            # The backend's error, not the message: it can hold the number.
            logger.error("OTP SMS send failed: %s", type(e).__name__)
            raise OTPSmsFailedError from e

        # disable all other existing otp before creating a new one
        MobileOTP.objects.filter(phone_number=phone_number, is_used=False).update(
            is_used=True
        )
        MobileOTP.objects.create(phone_number=phone_number, otp=otp_value)


def check_otp(phone_number, otp):
    """Marks the latest code for the number used if it matches. Otherwise
    counts the failure and raises. The mobile app's verify_otp
    (hmis/views/mobile.py) shares this, so limits and lockout are the same."""
    expired = False
    with OTPVerifyLock(phone_number):
        if failure_count(phone_number) >= settings.OTP_MAX_FAILURES:
            raise Throttled(detail="Too many failed login attempts. Try again later.")

        otp_object = (
            MobileOTP.objects.filter(
                phone_number=phone_number,
                is_used=False,
                created_date__gte=care_now()
                - timedelta(minutes=settings.OTP_VALIDITY_MINUTES),
            )
            .order_by("-created_date")
            .first()
        )

        if otp_object:
            if otp_object.otp == otp:
                otp_object.is_used = True
                otp_object.save(update_fields=["is_used", "modified_date"])
                return
            otp_object.failed_attempts += 1
            if otp_object.failed_attempts >= settings.OTP_MAX_VERIFY_ATTEMPTS:
                otp_object.is_used = True
                expired = True
            otp_object.save(
                update_fields=["failed_attempts", "is_used", "modified_date"]
            )

    if expired:
        raise ValidationError(
            {"otp": "Too many wrong attempts. Please request a new OTP."}
        )
    raise ValidationError({"otp": "Invalid OTP"})


class OTPLoginView(EMRBaseViewSet):
    authentication_classes = []
    permission_classes = []
    throttle_classes = [OTPClientThrottle]

    @extend_schema(
        request=OTPRequestBaseSpec,
    )
    @action(detail=False, methods=["POST"])
    def send(self, request):
        data = OTPRequestBaseSpec(**request.data)
        send_otp(data.phone_number, otp_type=LoginOTP)
        return Response({"otp": "generated"})

    @extend_schema(
        request=OTPLoginSpec,
    )
    @action(detail=False, methods=["POST"])
    def login(self, request):
        data = OTPLoginSpec(**request.data)
        check_otp(data.phone_number, data.otp)
        token = PatientToken()
        token["phone_number"] = data.phone_number
        return Response({"access": str(token)})
