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


def assign_lowest_workload_officer(claim_id: str) -> dict | None:
    officers = json_db.find_many(
        "users",
        lambda user: user.get("role") == UserRole.CLAIMS_OFFICER.value and user.get("is_active", False),
    )
    if not officers:
        return None

    claims = json_db.read_all("claims")
    def score(officer: dict) -> tuple[int, str]:
        active = sum(
            1 for claim in claims
            if claim.get("assigned_officer_id") == officer["user_id"]
            and claim.get("status") in ACTIVE_OFFICER_WORKLOAD_STATUSES
        )
        return active, officer["user_id"]

    selected = min(officers, key=score)
    assigned_at = now_iso()
    json_db.update("claims", "claim_id", claim_id, {
        "assigned_officer_id": selected["user_id"],
        "assigned_at": assigned_at,
        "updated_at": assigned_at,
    })
    create_notification(selected["user_id"], claim_id, f"Claim {claim_id} was assigned to you.")
    return selected
