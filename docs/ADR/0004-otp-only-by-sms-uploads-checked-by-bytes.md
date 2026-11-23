# ADR-0004 — OTPs are always random and only sent by SMS; POH uploads are type-checked from their bytes, up to 10 MB

- **Status:** Proposed
- **Date:** 2026-11-12
- **Owner:** POH HMIS backend team

## Context
Outside `IS_PRODUCTION`, with `USE_SMS=False`, every patient OTP was the fixed code `456123`, and the mobile
`send_otp` response returned it. The deployed dev box ran `config.settings.deployment` (where `IS_PRODUCTION` is
False) with `USE_SMS=False`, so anyone could sign in as any patient by phone number. Separately, POH uploads
trusted the client's Content-Type and used a 5 MB limit; the developer asked for 10 MB, with the profile picture
images only and ID capture documents also allowing PDF.

## Decision
- **OTP:** `send_otp` always generates a random code and texts it. With `USE_SMS=False` it fails closed:
  `503 OTP_SMS_NOT_CONFIGURED`, nothing stored. The code never appears in a response. Local development uses
  the console SMS backend with `USE_SMS=True` (the code is printed to the server console). OTP endpoints are also
  rate-limited per client IP (`OTP_CLIENT_THROTTLE_RATE`, default 60/hour).
- **Uploads:** `hmis/uploads.py` is the one check, with the type detected from the file's bytes (libmagic) and a
  limit of `HMIS_MAX_UPLOAD_MB` (default 10). Documents (ID capture and other desk documents, camp consent
  forms) may be JPEG, PNG, WebP or PDF; photos (the mobile profile photo, a camp participant's photo) only
  JPEG, PNG or WebP. Errors are `413 UPLOAD_TOO_LARGE`, `415 UPLOAD_TYPE_NOT_ALLOWED`,
  `UPLOAD_EMPTY`. The stored file records the detected type.

## Alternatives considered
- **Keep the fixed code but gate it on `DEBUG`.** Rejected by the developer: "change to real time otp".
- **Images only for every upload.** Rejected by the developer: ID capture needs PDF; only the profile picture is
  images only.

## Consequences
- A box without SMS configured can't do OTP sign-in at all; that is intended.
- The mobile profile photo is still uploaded with a presigned PUT that S3 can't size-limit; the size and real
  type are checked when the photo is saved, and a bad upload is deleted. A presigned POST with
  `content-length-range` would stop it at S3 but needs a mobile app change (follow-up).
- Upstream CARE's own file uploads keep `MAX_FILE_UPLOAD_SIZE` and `ALLOWED_MIME_TYPES`.
