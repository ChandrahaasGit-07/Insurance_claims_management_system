"""Temporary integration adapters for independent Module 2 development.

Member 3 can replace these functions with assignment_service.py,
claim_history_service.py, and notification_service.py while preserving signatures.
"""
from datetime import datetime, timezone
from uuid import uuid4

from app.constants import ACTIVE_OFFICER_WORKLOAD_STATUSES, NotificationType, UserRole
from app.services import json_db


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def record_history(claim_id: str, actor_id: str, status_from: str | None, status_to: str, remarks: str | None) -> dict:
    record = {
        "history_id": f"HIS-{uuid4().hex[:12].upper()}",
        "claim_id": claim_id,
        "updated_by_user_id": actor_id,
        "status_from": status_from,
        "status_to": status_to,
        "remarks": remarks,
        "changed_at": now_iso(),
    }
    return json_db.insert("claim_history", record)


def create_notification(user_id: str, claim_id: str | None, message: str) -> dict:
    record = {
        "notification_id": f"NOT-{uuid4().hex[:12].upper()}",
        "user_id": user_id,
        "claim_id": claim_id,
        "message": message,
        "is_read": False,
        "type": NotificationType.IN_APP.value,
        "created_at": now_iso(),
    }
    return json_db.insert("notifications", record)


def _active_claim_count(officer_id: str, claims: list[dict]) -> int:
    """Return the number of open claims currently held by an officer.

    SUBMITTED is the application's initial/in-progress state after claimant
    submission. UNDER_REVIEW and NEEDS_INFORMATION are also still active.
    APPROVED and REJECTED are deliberately excluded because they are final
    states and therefore no longer consume review workload.
    """
    return sum(
        1
        for claim in claims
        if claim.get("assigned_officer_id") == officer_id
        and claim.get("status") in ACTIVE_OFFICER_WORKLOAD_STATUSES
    )


def assign_lowest_workload_officer(claim_id: str) -> dict | None:
    """Assign a submitted claim to the active officer with the least workload.

    Workload is calculated from active claims only; completed claims
    (APPROVED/REJECTED) never count toward assignment. A stable user_id
    tiebreaker keeps assignments deterministic when officers have equal loads.
    """
    officers = json_db.find_many(
        "users",
        lambda user: user.get("role") == UserRole.CLAIMS_OFFICER.value
        and user.get("is_active", False),
    )
    if not officers:
        return None

    claims = json_db.read_all("claims")

    def score(officer: dict) -> tuple[int, str]:
        return _active_claim_count(officer["user_id"], claims), officer["user_id"]

    selected = min(officers, key=score)
    assigned_at = now_iso()
    json_db.update("claims", "claim_id", claim_id, {
        "assigned_officer_id": selected["user_id"],
        "assigned_at": assigned_at,
        "updated_at": assigned_at,
    })
    create_notification(
        selected["user_id"],
        claim_id,
        f"Claim {claim_id} was assigned to you.",
    )
    return selected
