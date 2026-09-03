from patient_assets.upload_policy import MAX_UPLOAD_BYTES, decide_upload


def test_rejects_oversized_appointment_document_without_sensitive_context() -> None:
    decision = decide_upload("application/pdf", MAX_UPLOAD_BYTES + 1)

    assert decision.accepted is False
    assert decision.reason == "invalid_size"
    assert decision.patient_message == "Choose a file between 1 byte and 10 MB."
    assert "appointment" not in decision.patient_message.lower()


def test_accepts_patient_safe_image_upload() -> None:
    decision = decide_upload("image/jpeg", 250_000)

    assert decision.accepted is True
    assert decision.reason is None
    assert decision.patient_message == "Your document is ready to upload securely."
