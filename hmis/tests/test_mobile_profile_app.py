"""The mobile app's own profile contract: saved addresses, the multipart photo
endpoint, and PATCH /users/me with the body the app's profile form sends."""

from unittest.mock import patch
from uuid import uuid4

from django.core.files.uploadedfile import SimpleUploadedFile
from model_bakery import baker
from rest_framework.test import APITestCase

from care.emr.models import FileUpload, Patient
from hmis.mobile_auth import start_session
from hmis.models import PatientAddress
from hmis.views.mobile_addresses import MAX_ADDRESSES

BASE = "/api/hmis/mobile/api/v1"
PHONE = "+919800005555"
# The start of a real JPEG (SOI + JFIF APP0).
JPEG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00" + (
    b"\x00" * 64
)
ADDRESS = {
    "label": "Home",
    "service_types": ["Medicine", "Home Care", "Sample"],
    "address_line1": "1 Test Street",
    "address_line2": "Near Test Park",
    "city": "Test City",
    "state": "Test State",
    "pincode": "110001",
    "is_default": False,
}


def signed_in(client, patient):
    _, tokens = start_session(patient, patient.phone_number)
    client.credentials(HTTP_AUTHORIZATION="Bearer " + tokens["access_token"])


class MobileAddressTests(APITestCase):
    def setUp(self):
        self.patient = baker.make(
            Patient, name="Test Patient", first_name="Test", phone_number=PHONE
        )
        signed_in(self.client, self.patient)

    def add(self, **fields):
        return self.client.post(
            f"{BASE}/addresses", {**ADDRESS, **fields}, format="json"
        )

    def test_add_list_update_delete(self):
        response = self.add()
        self.assertEqual(response.status_code, 201, response.data)
        first = response.data["data"]
        self.assertEqual(response.data["status"], "success")
        # The first address is the default even when not asked.
        self.assertTrue(first["is_default"])
        self.assertEqual(first["address_line2"], "Near Test Park")
        self.assertEqual(first["user_id"], str(self.patient.mobile_account.id))

        second = self.add(label="Office", address_line2="").data["data"]
        self.assertFalse(second["is_default"])
        self.assertIsNone(second["address_line2"])

        listed = self.client.get(f"{BASE}/addresses").data["data"]
        self.assertEqual([a["id"] for a in listed], [first["id"], second["id"]])

        response = self.client.put(
            f"{BASE}/addresses/{second['id']}",
            {**ADDRESS, "label": "Other", "city": "New City", "is_default": True},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["city"], "New City")
        self.assertTrue(response.data["data"]["is_default"])
        self.assertFalse(PatientAddress.objects.get(pk=first["id"]).is_default)

        response = self.client.delete(f"{BASE}/addresses/{second['id']}")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["data"]["id"], second["id"])
        self.assertEqual(PatientAddress.objects.filter(patient=self.patient).count(), 1)
        # The patient's own registration address is untouched.
        self.patient.refresh_from_db()
        self.assertFalse(self.patient.address)

    def test_set_default_keeps_one(self):
        a = self.add().data["data"]
        b = self.add(is_default=True).data["data"]
        self.assertFalse(PatientAddress.objects.get(pk=a["id"]).is_default)
        response = self.client.patch(f"{BASE}/addresses/{a['id']}/default/")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data["data"]["is_default"])
        self.assertEqual(
            PatientAddress.objects.filter(patient=self.patient, is_default=True)
            .values_list("pk", flat=True)
            .get(),
            PatientAddress.objects.get(pk=a["id"]).pk,
        )
        self.assertFalse(PatientAddress.objects.get(pk=b["id"]).is_default)

    def test_validation(self):
        for fields in (
            {"pincode": "011001"},
            {"pincode": "1100"},
            {"label": "Hostel"},
            {"service_types": []},
            {"service_types": ["Pizza"]},
            {"address_line1": "ab"},
            {"city": ""},
            {"unknown": 1},
        ):
            with self.subTest(fields=fields):
                response = self.add(**fields)
                self.assertEqual(response.status_code, 422, response.data)
                self.assertEqual(response.data["status"], "error")
                self.assertTrue(response.data["errors"])
        self.assertFalse(PatientAddress.objects.exists())

    def test_cap(self):
        for _ in range(MAX_ADDRESSES):
            self.assertEqual(self.add().status_code, 201)
        self.assertEqual(self.add().status_code, 422)

    def test_other_profiles_addresses_are_hidden(self):
        mine = self.add().data["data"]
        # Same phone, different patient: a separate profile.
        other = baker.make(
            Patient, name="Other Patient", first_name="Other", phone_number=PHONE
        )
        signed_in(self.client, other)
        self.assertEqual(self.client.get(f"{BASE}/addresses").data["data"], [])
        for method, path in (
            ("put", f"addresses/{mine['id']}"),
            ("delete", f"addresses/{mine['id']}"),
            ("patch", f"addresses/{mine['id']}/default"),
        ):
            with self.subTest(method=method):
                response = getattr(self.client, method)(
                    f"{BASE}/{path}", ADDRESS, format="json"
                )
                self.assertEqual(response.status_code, 404)
        self.assertEqual(
            self.client.delete(f"{BASE}/addresses/{uuid4()}").status_code, 404
        )

    def test_needs_token(self):
        self.client.credentials()
        response = self.client.get(f"{BASE}/addresses")
        self.assertEqual(response.status_code, 401)
        self.assertIn("WWW-Authenticate", response)


@patch(
    "care.emr.utils.file_manager.S3FilesManager.read_signed_url",
    lambda self, obj, duration=0: f"https://bucket.test/get/{obj.internal_name}",
)
class MobilePhotoUploadTests(APITestCase):
    def setUp(self):
        self.patient = baker.make(
            Patient, name="Test Patient", first_name="Test", phone_number=PHONE
        )
        signed_in(self.client, self.patient)

    def upload(self, content=JPEG, name="photo.jpg"):
        with patch("care.emr.utils.file_manager.S3FilesManager.put_object") as put:
            response = self.client.post(
                f"{BASE}/users/me/photo",
                {"file": SimpleUploadedFile(name, content, "image/jpeg")},
                format="multipart",
            )
        return response, put

    def test_upload_replace_and_delete(self):
        response, put = self.upload()
        self.assertEqual(response.status_code, 200, response.data)
        put.assert_called_once()
        self.assertEqual(put.call_args.kwargs["ContentType"], "image/jpeg")
        self.patient.refresh_from_db()
        first = FileUpload.objects.get(
            external_id=self.patient.meta["mobile_profile"]["photo_file_id"]
        )
        self.assertTrue(first.upload_completed)
        self.assertEqual(first.file_category, "profile_photo")
        self.assertEqual(
            response.data["data"]["profile_photo"],
            f"https://bucket.test/get/{first.internal_name}",
        )

        response, _ = self.upload()
        self.assertEqual(response.status_code, 200, response.data)
        first.refresh_from_db()
        self.assertTrue(first.is_archived)

        response = self.client.delete(f"{BASE}/users/me/photo")
        self.assertEqual(response.status_code, 200, response.data)
        self.assertIsNone(response.data["data"]["profile_photo"])

    def test_rejects_non_images_and_missing_file(self):
        response, put = self.upload(b"%PDF-1.4 not an image", "photo.jpg")
        self.assertEqual(response.status_code, 415, response.data)
        put.assert_not_called()
        response = self.client.post(f"{BASE}/users/me/photo", {}, format="multipart")
        self.assertEqual(response.status_code, 422, response.data)


class MobileProfileFormTests(APITestCase):
    """PATCH with what PatientProfileScreen.tsx sends: every field, as GET
    showed it, with gender as a display label."""

    def setUp(self):
        self.patient = baker.make(
            Patient,
            name="Asha Devi Test",
            first_name="Asha",
            middle_name="Devi",
            last_name="Test",
            gender="female",
            phone_number=PHONE,
        )
        signed_in(self.client, self.patient)

    def save(self, **fields):
        shown = self.client.get(f"{BASE}/users/me").data["data"]
        body = {
            "first_name": shown["first_name"],
            "last_name": shown["last_name"],
            "gender": shown["gender"],
            "city": "Test City",
            **fields,
        }
        return self.client.patch(f"{BASE}/users/me", body, format="json")

    def test_unchanged_name_and_gender_label_round_trip(self):
        response = self.save()
        self.assertEqual(response.status_code, 200, response.data)
        self.patient.refresh_from_db()
        self.assertEqual(
            (self.patient.first_name, self.patient.middle_name, self.patient.name),
            ("Asha", "Devi", "Asha Devi Test"),
        )
        self.assertEqual(self.patient.gender, "female")
        self.assertEqual(self.patient.city, "Test City")

    def test_edited_first_name_replaces_first_and_middle(self):
        response = self.save(first_name="Asha Rani", gender="Male")
        self.assertEqual(response.status_code, 200, response.data)
        self.patient.refresh_from_db()
        self.assertEqual(
            (self.patient.first_name, self.patient.middle_name, self.patient.name),
            ("Asha Rani", "", "Asha Rani Test"),
        )
        self.assertEqual(self.patient.gender, "male")

    def test_other_keeps_a_non_binary_value_and_is_refused_otherwise(self):
        self.assertEqual(self.save(gender="Other").status_code, 422)
        Patient.objects.filter(pk=self.patient.pk).update(gender="non_binary")
        response = self.save(gender="Other")
        self.assertEqual(response.status_code, 200, response.data)
        self.patient.refresh_from_db()
        self.assertEqual(self.patient.gender, "non_binary")
