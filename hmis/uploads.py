"""The one place that decides which files the desk, the camps and the mobile
app may upload, up to HMIS_MAX_UPLOAD_MB:

- documents (ID capture and other desk documents, camp consent forms):
  JPEG, PNG, WebP or PDF
- photos (the mobile profile photo, a camp participant's photo): images only

The type is read from the file's own bytes, not the client's Content-Type,
which the browser or app sets and anyone can fake.
"""

import magic
from django.conf import settings

from config.errors import AppError

# MIME type -> file extension.
IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
DOCUMENT_TYPES = {**IMAGE_TYPES, "application/pdf": "pdf"}
IMAGE_TYPES_MESSAGE = "Upload a JPEG, PNG or WebP image"
DOCUMENT_TYPES_MESSAGE = "Upload a JPEG, PNG, WebP image or a PDF"
# Enough of the header for libmagic to tell these formats apart.
SNIFF_BYTES = 2048


class UploadTooLargeError(AppError):
    error_code = "UPLOAD_TOO_LARGE"
    status_code = 413


class UploadEmptyError(AppError):
    error_code = "UPLOAD_EMPTY"
    default_detail = "The file is empty"


class UploadTypeNotAllowedError(AppError):
    error_code = "UPLOAD_TYPE_NOT_ALLOWED"
    status_code = 415
    default_detail = IMAGE_TYPES_MESSAGE


def max_upload_bytes():
    return settings.HMIS_MAX_UPLOAD_MB * 1024 * 1024


def too_large():
    return UploadTooLargeError(f"Files can be up to {settings.HMIS_MAX_UPLOAD_MB} MB")


def check_size(size):
    if size <= 0:
        raise UploadEmptyError
    if size > max_upload_bytes():
        raise too_large()


def sniff_type(head, allowed=IMAGE_TYPES):
    """The MIME type of these leading bytes if it is one of allowed, else
    None."""
    detected = magic.from_buffer(head, mime=True)
    return detected if detected in allowed else None


def validate_upload(upload, allowed, message):
    """Checks a multipart upload is non-empty, within the size limit and of an
    allowed type, and returns its real MIME type."""
    check_size(upload.size)
    head = upload.read(SNIFF_BYTES)
    upload.seek(0)
    mime_type = sniff_type(head, allowed)
    if mime_type is None:
        raise UploadTypeNotAllowedError(message)
    return mime_type


def validate_image_upload(upload):
    return validate_upload(upload, IMAGE_TYPES, IMAGE_TYPES_MESSAGE)


def validate_document_upload(upload):
    return validate_upload(upload, DOCUMENT_TYPES, DOCUMENT_TYPES_MESSAGE)
