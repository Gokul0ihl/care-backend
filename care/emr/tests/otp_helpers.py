from unittest import mock

from care.facility.models.patient import MobileOTP


class TextedOTPMixin:
    """OTP tests with SMS on and the SMS backend stubbed at its seam: OTPs
    are random, so a test reads the code that was texted with latest_otp.
    Use with override_settings(USE_SMS=True)."""

    def setUp(self):
        super().setUp()
        patcher = mock.patch("care.utils.sms.send_text_message")
        self.sent_sms = patcher.start()
        self.addCleanup(patcher.stop)

    def latest_otp(self, phone_number=None):
        phone_number = phone_number or self.PHONE
        otp = (
            MobileOTP.objects.filter(phone_number=phone_number)
            .order_by("-created_date")
            .first()
        )
        # No code was issued for the number: any code must then be refused.
        return otp.otp if otp else "000000"
