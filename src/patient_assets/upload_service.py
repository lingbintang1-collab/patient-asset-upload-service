from __future__ import annotations

import hashlib
import os
import uuid

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .infrai_storage import InfraiError, InfraiStorage
from .upload_policy import AssetKind, decide_upload

BUCKET = os.environ.get("PATIENT_ASSET_BUCKET", "patient-appointment-assets")


class UploadRequest(BaseModel):
    appointment_id: uuid.UUID
    asset_kind: AssetKind
    content_type: str
    size_bytes: int = Field(gt=0)


class UploadGrant(BaseModel):
    upload_url: str
    method: str
    object_key: str
    expires_seconds: int
    patient_message: str


app = FastAPI(title="Patient asset upload service")


def storage_client() -> InfraiStorage:
    return InfraiStorage()


@app.post("/appointment-assets/upload-url", response_model=UploadGrant)
def issue_upload_url(request: UploadRequest) -> UploadGrant:
    decision = decide_upload(request.content_type, request.size_bytes)
    if not decision.accepted:
        raise HTTPException(
            status_code=422,
            detail={"reason": decision.reason, "patient_message": decision.patient_message},
        )

    appointment_ref = hashlib.sha256(request.appointment_id.bytes).hexdigest()[:20]
    upload_id = uuid.uuid4()
    object_key = f"appointments/{appointment_ref}/{request.asset_kind.value}/{upload_id}"
    try:
        signed = storage_client().presign_put(
            BUCKET,
            object_key,
            content_type=request.content_type,
            max_bytes=request.size_bytes,
            idempotency_key=str(upload_id),
        )
    except InfraiError as exc:
        client_status = exc.status_code if 400 <= exc.status_code < 500 else 502
        raise HTTPException(
            status_code=client_status,
            detail={"code": exc.code, "message": str(exc)},
        ) from exc

    return UploadGrant(
        upload_url=str(signed["url"]),
        method="PUT",
        object_key=object_key,
        expires_seconds=600,
        patient_message=decision.patient_message,
    )


def run() -> None:
    uvicorn.run("patient_assets.upload_service:app", host="127.0.0.1", port=8000)
