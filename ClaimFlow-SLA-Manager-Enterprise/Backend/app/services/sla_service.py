"""SLA monitoring and escalation services for ClaimFlow.

SLA is intentionally implemented as an operational layer around the existing
claim lifecycle. Existing ClaimStatus values and AI processing are unchanged.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from app.config import settings
from app.constants import ClaimStatus, UserRole
from app.services import json_db
from app.services.module2_integrations import create_notification, now_iso
from app.services.email_service import EmailDeliveryError, send_email


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    except (TypeError, ValueError):
        return None


def _manager_candidates() -> list[dict[str, Any]]:
    return json_db.find_many(
        "users",
        lambda user: user.get("role") == UserRole.CLAIM_MANAGER.value and user.get("is_active", True)
    )


def _select_manager() -> dict[str, Any] | None:
    managers = _manager_candidates()
    if not managers:
        return None
    escalated = json_db.read_all("claims")
    counts = {
        manager["user_id"]: sum(
            1 for claim in escalated
            if claim.get("manager_id") == manager["user_id"]
            and claim.get("sla_escalated_at")
            and claim.get("status") not in {ClaimStatus.APPROVED.value, ClaimStatus.REJECTED.value}
        )
        for manager in managers
    }
    return min(managers, key=lambda manager: counts.get(manager["user_id"], 0))


def _build_escalation_email(claim: dict[str, Any], claimant: dict[str, Any]) -> tuple[str, str]:
    name = (claimant.get("full_name") or "Sir / Mam").strip() or "Sir / Mam"
    claim_id = claim.get("claim_id", "Claim")
    deadline = claim.get("manager_deadline_at") or "within 3 days"
    subject = f"Claim Escalated to Claim Manager - {claim_id}"
    body = f"""Hi {name},

Your insurance claim has been escalated to a Claim Manager because it reached the configured 7-day processing SLA without a final decision.

Claim Details
-------------
Claim ID: {claim_id}
Claim Type: {claim.get('claim_type', 'N/A')}
Hospital: {claim.get('hospital_name', 'N/A')}
Claim Amount: {claim.get('claimed_amount', 'N/A')}

What happens next
-----------------
Your claim is now under Claim Manager review. An additional 3-day management review window has been provided to finalize the claim.

Manager review deadline:
{deadline}

You do not need to submit the claim again. You can continue to track the claim status in ClaimFlow.

Thank you,
ClaimFlow Claims Team
"""
    return subject, body


def initialize_claim_sla(claim: dict[str, Any]) -> dict[str, Any]:
    """Attach SLA metadata to a newly submitted claim without changing its status."""
    if not claim.get("submitted_at"):
        return claim
    submitted = _parse_iso(claim["submitted_at"])
    if not submitted:
        return claim

    existing_deadline = _parse_iso(claim.get("sla_deadline_at"))
    if existing_deadline:
        return claim

    deadline = submitted + timedelta(days=settings.sla_days)
    warning = deadline - timedelta(hours=settings.sla_warning_hours)
    changes = {
        "sla_started_at": claim["submitted_at"],
        "sla_deadline_at": deadline.isoformat(),
        "sla_warning_at": warning.isoformat(),
        "sla_status": "ON_TRACK",
        "sla_escalated": False,
        "manager_id": None,
        "sla_escalated_at": None,
        "manager_deadline_at": None,
    }
    json_db.update("claims", "claim_id", claim["claim_id"], changes)
    return {**claim, **changes}


def _notify_claimant_escalation(claim: dict[str, Any], manager: dict[str, Any] | None) -> None:
    claimant_id = claim.get("claimant_user_id")
    if not claimant_id:
        return
    manager_name = (manager or {}).get("full_name") or "Claim Manager"
    message = (
        f"Claim {claim.get('claim_id')} has been escalated to {manager_name} because "
        f"the 7-day processing SLA was reached. An additional 3 days have been provided "
        f"for finalization."
    )
    create_notification(claimant_id, claim.get("claim_id"), message)

    claimant = json_db.find_by_id("users", "user_id", claimant_id) or {}
    email = claimant.get("email")
    if email:
        # Build the email after manager_deadline_at has been persisted.
        subject, body = _build_escalation_email(claim, claimant)
        try:
            send_email(email, subject, body)
        except EmailDeliveryError:
            # In-app notification remains the source of truth when SMTP is unavailable.
            pass


def evaluate_claim_sla(claim: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    """Evaluate one active claim and escalate it when its insurer SLA is breached."""
    if claim.get("status") in {ClaimStatus.DRAFT.value, ClaimStatus.APPROVED.value, ClaimStatus.REJECTED.value}:
        return claim

    if not claim.get("submitted_at"):
        return claim

    claim = initialize_claim_sla(claim)
    now = now or datetime.now(timezone.utc)

    # A claim already escalated uses the separate 3-day manager window.
    if claim.get("sla_escalated"):
        manager_deadline = _parse_iso(claim.get("manager_deadline_at"))
        if manager_deadline and now >= manager_deadline and claim.get("sla_status") != "MANAGER_SLA_BREACHED":
            updated = json_db.update("claims", "claim_id", claim["claim_id"], {
                "sla_status": "MANAGER_SLA_BREACHED",
                "updated_at": now_iso(),
            })
            return updated or claim
        return claim

    deadline = _parse_iso(claim.get("sla_deadline_at"))
    warning_at = _parse_iso(claim.get("sla_warning_at"))
    if not deadline:
        return claim

    if now >= deadline:
        manager = _select_manager()
        manager_id = manager.get("user_id") if manager else None
        manager_deadline = now + timedelta(days=settings.manager_sla_days)
        changes = {
            "sla_status": "ESCALATED",
            "sla_escalated": True,
            "sla_escalated_at": now.isoformat(),
            "manager_id": manager_id,
            "manager_deadline_at": manager_deadline.isoformat(),
            "updated_at": now_iso(),
        }
        updated = json_db.update("claims", "claim_id", claim["claim_id"], changes) or {**claim, **changes}

        # The escalation is recorded separately from the existing claim status.
        json_db.insert("claim_history", {
            "history_id": f"SLA-{claim['claim_id']}-{int(now.timestamp())}",
            "claim_id": claim["claim_id"],
            "updated_by_user_id": "SYSTEM",
            "status_from": claim.get("status"),
            "status_to": claim.get("status"),
            "remarks": (
                "SLA breached. Claim escalated to Claim Manager."
                if manager_id
                else "SLA breached. No active Claim Manager was available; escalation is pending assignment."
            ),
            "changed_at": now.isoformat(),
            "event_type": "SLA_ESCALATION",
        })

        if manager_id:
            create_notification(
                manager_id,
                claim["claim_id"],
                f"SLA escalation: claim {claim['claim_id']} requires Claim Manager review.",
            )
        _notify_claimant_escalation(updated, manager)
        return updated

    if warning_at and now >= warning_at:
        if claim.get("sla_status") != "AT_RISK":
            updated = json_db.update("claims", "claim_id", claim["claim_id"], {
                "sla_status": "AT_RISK",
                "updated_at": now_iso(),
            })
            if claim.get("assigned_officer_id"):
                create_notification(
                    claim["assigned_officer_id"],
                    claim["claim_id"],
                    f"SLA warning: claim {claim['claim_id']} is approaching its processing deadline.",
                )
            return updated or claim

    return claim


def evaluate_all_active_claims() -> int:
    count = 0
    for claim in json_db.read_all("claims"):
        if claim.get("status") in {ClaimStatus.DRAFT.value, ClaimStatus.APPROVED.value, ClaimStatus.REJECTED.value}:
            continue
        before = bool(claim.get("sla_escalated"))
        evaluate_claim_sla(claim)
        after = bool((json_db.find_by_id("claims", "claim_id", claim.get("claim_id", "")) or {}).get("sla_escalated"))
        if not before and after:
            count += 1
    return count


def get_sla_view(claim: dict[str, Any]) -> dict[str, Any]:
    evaluated = evaluate_claim_sla(claim)
    now = datetime.now(timezone.utc)
    deadline = _parse_iso(evaluated.get("manager_deadline_at") if evaluated.get("sla_escalated") else evaluated.get("sla_deadline_at"))
    start = _parse_iso(evaluated.get("sla_escalated_at") if evaluated.get("sla_escalated") else evaluated.get("sla_started_at"))
    remaining_seconds = max(0, int((deadline - now).total_seconds())) if deadline else None
    return {
        "sla_status": evaluated.get("sla_status", "NOT_STARTED"),
        "sla_started_at": evaluated.get("sla_started_at"),
        "sla_deadline_at": evaluated.get("sla_deadline_at"),
        "sla_warning_at": evaluated.get("sla_warning_at"),
        "sla_escalated": bool(evaluated.get("sla_escalated")),
        "sla_escalated_at": evaluated.get("sla_escalated_at"),
        "manager_id": evaluated.get("manager_id"),
        "manager_deadline_at": evaluated.get("manager_deadline_at"),
        "sla_active_deadline_at": deadline.isoformat() if deadline else None,
        "sla_remaining_seconds": remaining_seconds,
        "sla_window_days": settings.manager_sla_days if evaluated.get("sla_escalated") else settings.sla_days,
        "sla_elapsed_seconds": max(0, int((now - start).total_seconds())) if start else None,
    }
