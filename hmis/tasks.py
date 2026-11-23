import logging

from celery import Celery, current_app, shared_task
from celery.schedules import crontab
from django.utils import timezone

from care.emr.models import TokenBooking
from care.utils.sms import send_text_message
from care.utils.time_util import care_now
from hmis.constants import NO_PHONE
from hmis.contact import is_desk_phone
from hmis.pincodes import refresh_from_api

logger = logging.getLogger(__name__)


@shared_task
def send_appointment_reminders():
    """Texts phone-booked patients whose reminder is due and whose booking is
    still open. Each reminder is claimed before sending, so a second worker
    run never sends it twice."""
    due = TokenBooking.objects.filter(
        reminder_due_at__lte=care_now(),
        reminder_sent_at__isnull=True,
        status="booked",
        token_slot__start_datetime__gt=care_now(),
    ).select_related("patient", "token_slot__resource__facility")
    for booking in due:
        claimed = TokenBooking.objects.filter(
            pk=booking.pk, reminder_sent_at__isnull=True
        ).update(reminder_sent_at=care_now())
        if not claimed:
            continue
        if (
            is_desk_phone(booking.patient.phone_number)
            or booking.patient.mobile_owner == NO_PHONE
        ):
            continue
        start = timezone.localtime(booking.token_slot.start_datetime)
        doctor = booking.token_slot.resource.user
        with_doctor = f" with {doctor.get_full_name()}" if doctor else ""
        facility = booking.token_slot.resource.facility
        send_text_message(
            content=(
                f"Reminder: appointment {booking.appointment_number}{with_doctor} "
                f"at {facility.name}, {start:%d %b %Y %I:%M %p}."
            ),
            recipients=booking.patient.phone_number,
            fail_silently=True,
        )


@shared_task
def expire_app_appointment_requests():
    from hmis.appointment_approvals import expire_pending_bookings

    return expire_pending_bookings()


@shared_task
def refresh_pincode_directory():
    """Reloads India Post's PIN directory from data.gov.in. Skipped until
    DATA_GOV_IN_API_KEY is set; a failed download keeps the old table."""
    count = refresh_from_api()
    if count is None:
        logger.info("PIN directory refresh skipped: DATA_GOV_IN_API_KEY is not set")
    else:
        logger.info("PIN directory refreshed: %s post offices", count)


@shared_task
def remove_stale_profile_photo_uploads():
    from hmis.profile_photo import remove_stale_uploads

    return remove_stale_uploads()


@current_app.on_after_finalize.connect
def setup_periodic_tasks(sender: Celery, **kwargs):
    sender.add_periodic_task(
        5 * 60, send_appointment_reminders.s(), name="send_appointment_reminders"
    )
    sender.add_periodic_task(
        60, expire_app_appointment_requests.s(), name="expire_app_appointment_requests"
    )
    # data.gov.in publishes the directory monthly ("till last month").
    sender.add_periodic_task(
        crontab(day_of_month=5, hour=3, minute=0),
        refresh_pincode_directory.s(),
        name="refresh_pincode_directory",
    )
    sender.add_periodic_task(
        crontab(hour=2, minute=30),
        remove_stale_profile_photo_uploads.s(),
        name="remove_stale_profile_photo_uploads",
    )
