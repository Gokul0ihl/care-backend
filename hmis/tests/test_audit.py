from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework import status

from care.utils.tests.base import CareAPITestBase
from hmis.models import AuditEvent, PatientDocument

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 64


@mock.patch("care.emr.utils.file_manager.S3FilesManager.delete_object")
@mock.patch("care.emr.utils.file_manager.S3FilesManager.put_object")
class AuditTrailTests(CareAPITestBase):
    def setUp(self):
        super().setUp()
        self.user = self.create_super_user()
        self.client.force_authenticate(user=self.user)

    def upload(self, content=JPEG):
        return self.client.post(
            reverse("desk-documents"),
            {
                "file": SimpleUploadedFile("card.jpg", content, "image/jpeg"),
                "category": "payer_card",
                "side": "front",
                "capture_method": "photographed",
            },
            format="multipart",
        )

    def test_successful_write_records_who_what_and_which_record(
        self, put_object, delete_object
    ):
        response = self.upload()
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        event = AuditEvent.objects.get()
        self.assertEqual(event.actor, self.user)
        self.assertEqual(event.actor_label, self.user.username)
        self.assertEqual(event.action, "DocumentView.post")
        self.assertEqual(event.entity_type, "documents")
        self.assertEqual(event.status_code, 200)

    def test_failed_write_and_reads_record_nothing(self, put_object, delete_object):
        self.assertEqual(self.upload(content=b"not an image").status_code, 415)
        patient = self.create_patient(phone_number="+919800000099")
        self.client.get(reverse("desk-documents"), {"patient": patient.external_id})
        self.assertFalse(AuditEvent.objects.exists())

    def test_staged_delete_is_recorded_with_the_document_id(
        self, put_object, delete_object
    ):
        document_id = self.upload().data["id"]
        response = self.client.delete(
            reverse("desk-staged-document", args=[document_id])
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        event = AuditEvent.objects.latest("id")
        self.assertEqual(event.action, "StagedDocumentView.delete")
        self.assertEqual(event.entity_id, document_id)
        self.assertFalse(PatientDocument.objects.filter(deleted=False).exists())

    def test_audit_failure_never_breaks_the_action(self, put_object, delete_object):
        with mock.patch(
            "hmis.audit.AuditEvent.objects.create", side_effect=RuntimeError("down")
        ):
            response = self.upload()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(PatientDocument.objects.exists())

    def test_rows_cannot_be_edited_or_deleted(self, put_object, delete_object):
        self.upload()
        event = AuditEvent.objects.get()
        event.action = "something else"
        with self.assertRaises(ValueError):
            event.save()
        with self.assertRaises(ValueError):
            event.delete()
