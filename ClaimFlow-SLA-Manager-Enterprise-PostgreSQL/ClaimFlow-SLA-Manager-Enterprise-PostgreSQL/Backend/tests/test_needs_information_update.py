from app.constants import ClaimStatus, UserRole
from app.services import claim_service
from app.repositories import postgres_repository as db


def _claim(status=ClaimStatus.NEEDS_INFORMATION.value):
    return {
        "claim_id": "CLM-2026-0001",
        "claimant_user_id": "USR-CLAIMANT",
        "claim_type": "HOSPITALIZATION",
        "reason_for_claim": "Hospitalization",
        "hospital_name": "ApolloCare Hospital",
        "hospital_address": "Hyderabad",
        "pincode": "500001",
        "treatment_date": "2026-09-20",
        "treatment_details": "Hospital treatment",
        "claimed_amount": "45000.00",
        "status": status,
        "assigned_officer_id": "USR-OFFICER-1",
        "assigned_at": "2026-09-20T10:00:00+00:00",
        "remarks": "Claim amount does not match the hospital bill.",
        "submitted_at": "2026-09-20T10:00:00+00:00",
        "updated_at": "2026-09-20T10:00:00+00:00",
    }


def test_needs_information_claim_can_be_updated(monkeypatch):
    claim = _claim()
    monkeypatch.setattr(claim_service, "_owned_claim", lambda *args: claim)
    updated = {}
    monkeypatch.setattr(
        db, "update",
        lambda entity, id_field, id_value, changes: updated.update(changes) or {**claim, **changes},
    )

    result = claim_service.update_draft(
        claim["claim_id"],
        claim_service.ClaimUpdateRequest(claimed_amount="40000.00"),
        {"user_id": "USR-CLAIMANT"},
    )

    assert result["claimed_amount"] == "40000.00"
    assert "updated_at" in updated


def test_needs_information_resubmission_keeps_existing_officer(monkeypatch):
    claim = _claim()
    monkeypatch.setattr(claim_service, "_owned_claim", lambda *args: claim)
    monkeypatch.setattr(claim_service, "validate_claim", lambda _: {"valid": True})
    updates = []
    monkeypatch.setattr(
        db, "update",
        lambda entity, id_field, id_value, changes: updates.append(changes) or {**claim, **changes},
    )
    history = []
    monkeypatch.setattr(claim_service, "record_history", lambda *args: history.append(args))
    notifications = []
    monkeypatch.setattr(claim_service, "create_notification", lambda *args: notifications.append(args))
    monkeypatch.setattr(db, "find_many", lambda entity, predicate: [] if entity == "documents" else [])
    monkeypatch.setattr(claim_service, "_claim_or_404", lambda _: {**claim, "status": ClaimStatus.SUBMITTED.value})

    result = claim_service.submit_claim(claim["claim_id"], {"user_id": "USR-CLAIMANT"})

    assert result["status"] == ClaimStatus.SUBMITTED.value
    assert result["assigned_officer_id"] == "USR-OFFICER-1"
    assert len(history) == 1
    assert history[0][2] == ClaimStatus.NEEDS_INFORMATION.value
    assert history[0][3] == ClaimStatus.SUBMITTED.value
    # One notification goes to the existing officer and one to the claimant.
    assert any(item[0] == "USR-OFFICER-1" for item in notifications)
    assert any(item[0] == "USR-CLAIMANT" for item in notifications)


def test_non_editable_statuses_are_rejected(monkeypatch):
    for status in [
        ClaimStatus.SUBMITTED.value,
        ClaimStatus.UNDER_REVIEW.value,
        ClaimStatus.APPROVED.value,
        ClaimStatus.REJECTED.value,
    ]:
        claim = _claim(status=status)
        monkeypatch.setattr(claim_service, "_owned_claim", lambda *args, c=claim: c)
        try:
            claim_service.update_draft(
                claim["claim_id"],
                claim_service.ClaimUpdateRequest(claimed_amount="40000.00"),
                {"user_id": "USR-CLAIMANT"},
            )
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 409
        else:
            raise AssertionError(f"{status} claims must not be editable")
