from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"application/pdf", "image/jpeg", "image/png"}


class AssetKind(StrEnum):
    INSURANCE_CARD = "insurance_card"
    REFERRAL_DOCUMENT = "referral_document"
    CLINICIAN_ATTACHMENT = "clinician_attachment"


@dataclass(frozen=True)
class UploadDecision:
    accepted: bool
    reason: str | None
    patient_message: str


def decide_upload(content_type: str, size_bytes: int) -> UploadDecision:
    if content_type not in ALLOWED_CONTENT_TYPES:
        return UploadDecision(
            accepted=False,
            reason="unsupported_content_type",
            patient_message="Choose a PDF, JPEG, or PNG file.",
        )
    if size_bytes <= 0 or size_bytes > MAX_UPLOAD_BYTES:
        return UploadDecision(
            accepted=False,
            reason="invalid_size",
            patient_message="Choose a file between 1 byte and 10 MB.",
        )
    return UploadDecision(
        accepted=True,
        reason=None,
        patient_message="Your document is ready to upload securely.",
    )
