from app.config import settings
from app.services.email_service import build_information_request_email, send_email


def test_information_request_email_contains_claim_details_and_reason():
    subject, body = build_information_request_email(
        {
            "claim_id": "CLM-2026-0001",
            "claim_type": "HOSPITALIZATION",
            "hospital_name": "ApolloCare Hospital",
            "treatment_date": "2026-09-20",
            "claimed_amount": "45000.00",
        },
        {"full_name": "Chandrahaas", "email": "chandrahaas@example.com"},
        "Claim amount does not match the hospital bill. Please upload the correct bill.",
    )

    assert subject == "Document Mismatch, required some more information"
    assert "Hi Chandrahaas," in body
    assert "CLM-2026-0001" in body
    assert "ApolloCare Hospital" in body
    assert "45000.00" in body
    assert "Claim amount does not match the hospital bill." in body
    assert "Please provide the correct documents" in body


def test_send_email_does_not_connect_when_disabled(monkeypatch):
    monkeypatch.setattr(settings, "email_enabled", False)
    result = send_email("claimant@example.com", "Subject", "Body")
    assert result["sent"] is False
    assert result["status"] == "NOT_CONFIGURED"


def test_claim_submission_email_contains_claim_details_and_documents():
    from app.services.email_service import build_claim_submitted_email

    subject, body = build_claim_submitted_email(
        {
            "claim_id": "CLM-2026-0099",
            "claim_type": "HOSPITALIZATION",
            "hospital_name": "ApolloCare Hospital",
            "hospital_address": "Hyderabad",
            "treatment_date": "2026-09-28",
            "claimed_amount": "75000.00",
            "reason_for_claim": "Hospitalization",
            "treatment_details": "Medical treatment",
            "status": "SUBMITTED",
        },
        {"full_name": "Srilekha", "email": "srilekha@example.com"},
        [
            {"document_type": "HOSPITAL_BILL", "original_file_name": "hospital_bill.pdf"},
            {"document_type": "MEDICAL_REPORT", "original_file_name": "medical_report.pdf"},
        ],
    )

    assert subject == "Claim Submitted Successfully - CLM-2026-0099"
    assert "Hi Srilekha," in body
    assert "within 1 week" in body
    assert "CLM-2026-0099" in body
    assert "75000.00" in body
    assert "Hospital Bill - hospital_bill.pdf" in body
    assert "Medical Report - medical_report.pdf" in body


def test_claim_approved_email_is_clear():
    from app.services.email_service import build_claim_decision_email

    subject, body = build_claim_decision_email(
        {"claim_id": "CLM-2026-0100", "claim_type": "OUTPATIENT", "hospital_name": "City Hospital", "treatment_date": "2026-09-29", "claimed_amount": "12000.00"},
        {"full_name": "Test User"},
        "APPROVED",
        "All submitted documents were verified.",
    )

    assert subject == "Claim Accepted - CLM-2026-0100"
    assert "has been accepted" in body
    assert "All submitted documents were verified." in body


def test_claim_rejected_email_is_clear():
    from app.services.email_service import build_claim_decision_email

    subject, body = build_claim_decision_email(
        {"claim_id": "CLM-2026-0101", "claim_type": "ACCIDENT", "hospital_name": "City Hospital", "treatment_date": "2026-09-29", "claimed_amount": "12000.00"},
        {"full_name": "Test User"},
        "REJECTED",
        "The submitted claim amount could not be verified.",
    )

    assert subject == "Claim Rejected - CLM-2026-0101"
    assert "has been rejected" in body
    assert "The submitted claim amount could not be verified." in body
