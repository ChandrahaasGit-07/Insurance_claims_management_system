from app.constants import ClaimStatus, UserRole
from app.services import json_db
from app.services.module2_integrations import assign_lowest_workload_officer


def _officer(user_id: str, name: str) -> dict:
    return {
        "user_id": user_id,
        "full_name": name,
        "email": f"{user_id.lower()}@example.com",
        "role": UserRole.CLAIMS_OFFICER.value,
        "is_active": True,
    }


def _claim(claim_id: str, officer_id: str, status: str) -> dict:
    return {
        "claim_id": claim_id,
        "claimant_user_id": "USR-CLAIMANT",
        "assigned_officer_id": officer_id,
        "status": status,
    }


def test_assignment_uses_only_active_claims(monkeypatch):
    officers = [
        _officer("USR-OFFICER-1", "Officer 1"),
        _officer("USR-OFFICER-2", "Officer 2"),
    ]
    claims = [
        # Officer 1: 3 active + 1 approved.
        _claim("CLM-1", "USR-OFFICER-1", ClaimStatus.SUBMITTED.value),
        _claim("CLM-2", "USR-OFFICER-1", ClaimStatus.UNDER_REVIEW.value),
        _claim("CLM-3", "USR-OFFICER-1", ClaimStatus.NEEDS_INFORMATION.value),
        _claim("CLM-4", "USR-OFFICER-1", ClaimStatus.APPROVED.value),
        # Officer 2: 2 active + 2 approved + 1 rejected.
        _claim("CLM-5", "USR-OFFICER-2", ClaimStatus.SUBMITTED.value),
        _claim("CLM-6", "USR-OFFICER-2", ClaimStatus.UNDER_REVIEW.value),
        _claim("CLM-7", "USR-OFFICER-2", ClaimStatus.APPROVED.value),
        _claim("CLM-8", "USR-OFFICER-2", ClaimStatus.APPROVED.value),
        _claim("CLM-9", "USR-OFFICER-2", ClaimStatus.REJECTED.value),
        # The new claim is already SUBMITTED when assignment runs.
        _claim("CLM-NEW", "USR-CLAIMANT", ClaimStatus.SUBMITTED.value),
    ]

    monkeypatch.setattr(json_db, "find_many", lambda entity, predicate: [
        item for item in (officers if entity == "users" else claims) if predicate(item)
    ])
    monkeypatch.setattr(json_db, "read_all", lambda entity: claims if entity == "claims" else officers)
    updated = {}
    monkeypatch.setattr(
        json_db,
        "update",
        lambda entity, id_field, id_value, changes: updated.update(changes) or {"claim_id": id_value, **changes},
    )
    monkeypatch.setattr(
        "app.services.module2_integrations.create_notification",
        lambda *args, **kwargs: None,
    )

    selected = assign_lowest_workload_officer("CLM-NEW")

    assert selected["user_id"] == "USR-OFFICER-2"
    assert updated["assigned_officer_id"] == "USR-OFFICER-2"
    assert "assigned_at" in updated
    assert "updated_at" in updated


def test_final_claims_do_not_count_as_active_workload(monkeypatch):
    officers = [
        _officer("USR-A", "Officer A"),
        _officer("USR-B", "Officer B"),
    ]
    claims = [
        _claim("A-1", "USR-A", ClaimStatus.APPROVED.value),
        _claim("A-2", "USR-A", ClaimStatus.REJECTED.value),
        _claim("A-3", "USR-A", ClaimStatus.APPROVED.value),
        _claim("B-1", "USR-B", ClaimStatus.SUBMITTED.value),
        _claim("B-2", "USR-B", ClaimStatus.UNDER_REVIEW.value),
        _claim("NEW", "USR-CLAIMANT", ClaimStatus.SUBMITTED.value),
    ]

    monkeypatch.setattr(json_db, "find_many", lambda entity, predicate: [
        item for item in (officers if entity == "users" else claims) if predicate(item)
    ])
    monkeypatch.setattr(json_db, "read_all", lambda entity: claims if entity == "claims" else officers)
    monkeypatch.setattr(json_db, "update", lambda *args, **kwargs: {})
    monkeypatch.setattr(
        "app.services.module2_integrations.create_notification",
        lambda *args, **kwargs: None,
    )

    selected = assign_lowest_workload_officer("NEW")

    assert selected["user_id"] == "USR-A"
