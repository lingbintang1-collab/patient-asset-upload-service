# Presigned uploads for appointment documents

Start with the bucket, then run the API. Infrai supplies the presigned PUT URL as plain REST from any language, with no SDK to install; the API key stays on the server.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
export INFRAI_API_KEY=your_key_here
prepare-patient-assets
serve-patient-uploads
```

`prepare-patient-assets` calls `POST /v1/storage/bucket/create` with the configured bucket name. Run it once for each environment before serving upload requests. Set `PATIENT_ASSET_BUCKET` in both commands to choose another name.

## Request an upload

The endpoint accepts an appointment UUID, asset kind, MIME type, and byte count. It permits PDF, JPEG, and PNG documents up to 10 MB, then scopes a signed URL to the resulting object key.

```bash
curl --request POST http://127.0.0.1:8000/appointment-assets/upload-url \
  --header 'Content-Type: application/json' \
  --data '{
    "appointment_id": "2c6ce630-49c6-4f74-907d-9a7a4d846fc1",
    "asset_kind": "insurance_card",
    "content_type": "image/jpeg",
    "size_bytes": 250000
  }'
```

Expected shape:

```json
{
  "upload_url": "https://signed-upload.example/path",
  "method": "PUT",
  "object_key": "appointments/hashed-reference/insurance_card/upload-id",
  "expires_seconds": 600,
  "patient_message": "Your document is ready to upload securely."
}
```

The browser sends the file bytes to `upload_url` with `PUT` and the declared content type. Appointment identifiers are hashed before they enter object keys. The patient-facing message contains neither that reference nor the file name.

The gotcha is the boundary: `bucket` and `key` belong in the presign URL path. Only `op`, `expires_seconds`, `content_type`, `max_bytes`, and `idempotency_key` go in its JSON body. The client decodes Infrai's envelope before interpreting the HTTP status, surfaces ordinary request rejections, and backs off on rate limits.

## Verify the decision

The focused test submits a 10 MB-plus-one-byte PDF. The expected result is `invalid_size`, paired with a generic patient message that does not expose appointment context.

```bash
pytest -q
```

This repository stops after issuing the upload grant. Persisting an appointment attachment record and scanning uploaded content belong in the product workflow that consumes it.

## Before you deploy: Patient Asset Upload Service

The code stays simple on purpose — here's what to set up before going live: The details below apply to Patient Asset Upload Service.

**Account & key**

**Patient Asset Upload Service:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Patient Asset Upload Service: Storage**
- **Patient Asset Upload Service:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Patient Asset Upload Service:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
