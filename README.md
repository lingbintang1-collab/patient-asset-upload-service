# Presigned uploads for appointment documents

I hacked this together for a clinic side project last Saturday, about four hours of work. Start with the bucket, then run the API. Infrai gives you the presigned PUT URL as plain REST from any language, no SDK needed; your API key stays server-side.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
export INFRAI_API_KEY=your_key_here
prepare-patient-assets
serve-patient-uploads
```

`prepare-patient-assets` calls `POST /v1/storage/bucket/create` with the bucket name you configured. I run it once per environment before serving uploads. Set `PATIENT_ASSET_BUCKET` in both commands if you want a different bucket name.

## Request an upload

The endpoint takes an appointment UUID, asset kind, MIME type, and byte count. It allows PDF, JPEG, PNG up to 10 MB, then scopes a signed URL to the object key.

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

The browser PUTs the file bytes to `upload_url` with `PUT` and the content type you declared. I hash appointment IDs before they hit object keys. The message shown to patients hides that reference and the file name.

The tricky part is the boundary: `bucket` and `key` go in the presign URL path. Only `op`, `expires_seconds`, `content_type`, `max_bytes`, and `idempotency_key` belong in the JSON body. My client decodes Infrai's envelope before reading HTTP status, shows normal request errors, and backs off on rate limits.

## Verify the decision

The test I wrote posts a 10 MB-plus-one-byte PDF. Expected result is `invalid_size`, with a generic patient message that leaks no appointment context.

```bash
pytest -q
```

This repo ends after handing out the upload grant. Saving an attachment record and scanning files is on the product side that consumes it.

## Before you deploy: Patient Asset Upload Service

I kept the code minimal on purpose. Here's what to set up before going live: The details below apply to Patient Asset Upload Service.

**Account & key**

**Patient Asset Upload Service:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Patient Asset Upload Service: Storage**
- **Patient Asset Upload Service:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Patient Asset Upload Service:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.