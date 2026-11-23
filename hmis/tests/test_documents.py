from unittest import mock

from care.emr.models import FileUpload
from care.utils.tests.base import CareAPITestBase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from rest_framework import status

from hmis.models import PatientDocument

JPEG = b"\xff\xd8\xff\xe0" + b"0" * 64


@mock.patch("care.emr.utils.file_manager.S3FilesManager.delete_object")
@mock.patch("care.emr.utils.file_manager.S3FilesManager.put_object")
class DocumentTests(CareAPITestBase):
    def setUp(self):
        super().setUp()
        self.user = self.create_super_user()
        self.patient = self.create_patient(phone_number="+919812345678")
        self.client.force_authenticate(user=self.user)

    def upload(self, content_type="image/jpeg", file=None, **data):
        body = {
            "file": file
            or SimpleUploadedFile("card.jpg", JPEG, content_type=content_type),
            "category": "payer_card",
            "side": "front",
            "capture_method": "photographed",
            **data,
        }
        return self.client.post(reverse("desk-documents"), body, format="multipart")

    def test_upload_is_staged_without_a_patient(self, put_object, delete_object):
        response = self.upload()
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        document = PatientDocument.objects.get(external_id=response.data["id"])
        self.assertIsNone(document.patient)
        self.assertEqual(document.file.file_type, "patient")
        self.assertEqual(document.file.associating_id, "")
        self.assertTrue(document.file.upload_completed)
        self.assertEqual(document.file.name, "Payer card (Front)")
        put_object.assert_called_once()

    def test_upload_to_a_patient_and_list(self, put_object, delete_object):
        response = self.upload(patient=str(self.patient.external_id), side="back")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        listed = self.client.get(
            reverse("desk-documents"), {"patient": str(self.patient.external_id)}
        )
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual([x["side"] for x in listed.data], ["back"])
        self.assertTrue(listed.data[0]["read_signed_url"])
        file = FileUpload.objects.get()
        self.assertEqual(file.associating_id, str(self.patient.external_id))

    def test_source_and_date_are_kept(self, put_object, delete_object):
        response = self.upload(source="AIIMS Delhi", document_date="2026-01-15")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        document = PatientDocument.objects.get()
        self.assertEqual(document.source, "AIIMS Delhi")
        self.assertEqual(str(document.document_date), "2026-01-15")
        self.assertEqual(response.data["source"], "AIIMS Delhi")
        # Blank optional fields fall back to their defaults.
        response = self.upload(source="", document_date="")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertIsNone(response.data["document_date"])

    def test_named_document_of_a_design_category(self, put_object, delete_object):
        response = self.upload(
            category="discharge_summary",
            side="single",
            name="  Discharge summary — 26/10/2026 ",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["category"], "discharge_summary")
        self.assertEqual(response.data["name"], "Discharge summary — 26/10/2026")
        response = self.upload(name="x" * 101)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_document_date_cannot_be_in_the_future(self, put_object, delete_object):
        response = self.upload(document_date="2999-01-01")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("cannot be in the future", str(response.data))

    def test_accepts_a_pdf_id_capture(self, put_object, delete_object):
        response = self.upload(
            file=SimpleUploadedFile("id.pdf", b"%PDF-1.4\n%fake", "application/pdf")
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        document = PatientDocument.objects.get()
        self.assertEqual(document.file.meta["mime_type"], "application/pdf")

    def test_rejects_files_that_are_not_images_or_pdfs(
        self, put_object, delete_object
    ):
        # The bytes decide, not the Content-Type the client claims.
        for name, content, content_type in (
            ("fake.jpg", b"<html><script>alert(1)</script>", "image/jpeg"),
            ("fake.pdf", b"MZ\x90\x00 not a pdf", "application/pdf"),
        ):
            with self.subTest(name=name):
                response = self.upload(
                    file=SimpleUploadedFile(name, content, content_type)
                )
                self.assertEqual(
                    response.status_code, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
                )
                self.assertEqual(response.data["error_code"], "UPLOAD_TYPE_NOT_ALLOWED")
                self.assertEqual(
                    response.data["message"], "Upload a JPEG, PNG, WebP image or a PDF"
                )
        self.assertFalse(PatientDocument.objects.exists())

    @override_settings(HMIS_MAX_UPLOAD_MB=1)
    def test_rejects_images_over_the_size_limit(self, put_object, delete_object):
        big = JPEG + b"0" * (1024 * 1024)
        response = self.upload(file=SimpleUploadedFile("big.jpg", big, "image/jpeg"))
        self.assertEqual(response.status_code, status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        self.assertEqual(response.data["error_code"], "UPLOAD_TOO_LARGE")
        self.assertEqual(response.data["status_code"], 413)
        self.assertFalse(PatientDocument.objects.exists())

    def test_stores_the_detected_type_not_the_claimed_one(
        self, put_object, delete_object
    ):
        response = self.upload(content_type="text/plain")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        document = PatientDocument.objects.get()
        self.assertEqual(document.file.meta["mime_type"], "image/jpeg")

    def test_rejects_unknown_choices(self, put_object, delete_object):
        response = self.upload(side="top")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(PatientDocument.objects.exists())

    def test_only_the_uploader_removes_a_staged_document(
        self, put_object, delete_object
    ):
        document_id = self.upload().data["id"]
        url = reverse("desk-staged-document", args=[document_id])
        self.client.force_authenticate(user=self.create_super_user())
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)
        self.client.force_authenticate(user=self.user)
        self.assertEqual(
            self.client.delete(url).status_code, status.HTTP_204_NO_CONTENT
        )
        self.assertFalse(PatientDocument.objects.exists())
        self.assertFalse(FileUpload.objects.exists())
        delete_object.assert_called_once()

    def test_staging_needs_patient_create_access(self, put_object, delete_object):
        self.client.force_authenticate(user=self.create_user())
        self.assertEqual(self.upload().status_code, status.HTTP_403_FORBIDDEN)
