from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.constants import ClaimStatus, UserRole
from app.dependencies import get_current_user
from app.services import json_db
from app.services.module2_integrations import create_notification, now_iso, record_history
from app.services.sla_service import evaluate_all_active_claims, get_sla_view
from app.services.email_service import EmailDeliveryError, build_claim_decision_email, send_email

router = APIRouter(prefix="/manager", tags=["Claim Manager"])


def _require_manager(current_user=Depends(get_current_user)):
    if current_user.get("role") != UserRole.CLAIM_MANAGER.value:
        raise HTTPException(status_code=403, detail="This endpoint requires the CLAIM_MANAGER role.")
    return current_user


class ManagerActionRequest(BaseModel):
    reason: str | None = None


def _normalize(claim: dict) -> dict:
    claimant = json_db.find_by_id("users", "user_id", claim.get("claimant_user_id", "")) or {}
    manager = json_db.find_by_id("users", "user_id", claim.get("manager_id", "")) or {}
    return {
        **claim,
        "claimant_name": claimant.get("full_name", "Claimant"),
        "claimant_email": claimant.get("email"),
        "manager_name": manager.get("full_name") if manager else None,
        "sla": get_sla_view(claim),
    }


def _active_claims(current_user: dict):
    evaluate_all_active_claims()
    claims = json_db.find_many(
        "claims",
        lambda claim: bool(claim.get("sla_escalated"))
        and claim.get("manager_id") == current_user["user_id"]
        and claim.get("status") not in {ClaimStatus.APPROVED.value, ClaimStatus.REJECTED.value},
    )
    claims.sort(key=lambda c: c.get("manager_deadline_at") or "")
    return claims


@router.get("/dashboard")
def dashboard(current_user=Depends(_require_manager)):
    claims = _active_claims(current_user)
    all_claims = json_db.read_all("claims")
    escalated = [c for c in all_claims if c.get("sla_escalated") and c.get("manager_id") == current_user["user_id"]]
    return {
        "manager": {
            "user_id": current_user["user_id"],
            "name": current_user.get("full_name", "Claim Manager"),
            "email": current_user.get("email"),
        },
        "metrics": {
            "total_escalated": len(escalated),
            "active_escalated": len(claims),
            "manager_sla_breached": sum(
                1 for c in claims if c.get("sla_status") == "MANAGER_SLA_BREACHED"
            ),
            "resolved_after_escalation": sum(
                1 for c in escalated if c.get("status") in {ClaimStatus.APPROVED.value, ClaimStatus.REJECTED.value}
            ),
            "total_claim_amount": sum(float(c.get("claimed_amount") or 0) for c in claims),
        },
        "claims": [_normalize(c) for c in claims],
    }


@router.get("/claims")
def claims(current_user=Depends(_require_manager)):
    return [_normalize(c) for c in _active_claims(current_user)]


@router.get("/claims/{claim_id}")
def claim_detail(claim_id: str, current_user=Depends(_require_manager)):
    evaluate_all_active_claims()
    claim = json_db.find_by_id("claims", "claim_id", claim_id)
    if not claim or not claim.get("sla_escalated"):
        raise HTTPException(status_code=404, detail="Escalated claim not found")
    return _normalize(claim)


def _resolve(claim_id: str, status: str, manager: dict, reason: str | None):
    claim = json_db.find_by_id("claims", "claim_id", claim_id)
    if not claim or not claim.get("sla_escalated"):
        raise HTTPException(status_code=404, detail="Escalated claim not found")
    if claim.get("status") in {ClaimStatus.APPROVED.value, ClaimStatus.REJECTED.value}:
        raise HTTPException(status_code=409, detail="Claim has already been finalized.")

    if status == ClaimStatus.REJECTED.value and not reason:
        raise HTTPException(status_code=400, detail="A rejection reason is required.")

    now = now_iso()
    json_db.update("claims", "claim_id", claim_id, {
        "status": status,
        "manager_reviewed_at": now,
        "reviewed_at": now,
        "updated_at": now,
        "remarks": reason or claim.get("remarks"),
    })
    record_history(
        claim_id,
        manager["user_id"],
        claim.get("status"),
        status,
        reason or "Finalized by Claim Manager after SLA escalation.",
    )

    claimant = json_db.find_by_id("users", "user_id", claim.get("claimant_user_id", "")) or {}
    if claimant.get("user_id"):
        msg = f"Claim {claim_id} was {status.lower()} by the Claim Manager after SLA escalation."
        create_notification(claimant["user_id"], claim_id, msg)
        if claimant.get("email"):
            updated = json_db.find_by_id("claims", "claim_id", claim_id) or claim
            subject, body = build_claim_decision_email(updated, claimant, status, reason)
            try:
                send_email(claimant["email"], subject, body)
            except EmailDeliveryError:
                pass

    return _normalize(json_db.find_by_id("claims", "claim_id", claim_id))


@router.post("/claims/{claim_id}/approve")
def approve(claim_id: str, payload: ManagerActionRequest, current_user=Depends(_require_manager)):
    return {"message": "Claim approved by Claim Manager.", "claim": _resolve(claim_id, ClaimStatus.APPROVED.value, current_user, payload.reason)}


@router.post("/claims/{claim_id}/reject")
def reject(claim_id: str, payload: ManagerActionRequest, current_user=Depends(_require_manager)):
    return {"message": "Claim rejected by Claim Manager.", "claim": _resolve(claim_id, ClaimStatus.REJECTED.value, current_user, payload.reason)}


@router.get("/profile")
def profile(current_user=Depends(_require_manager)):
    return {
        "name": current_user.get("full_name", "Claim Manager"),
        "role": "Claim Manager",
        "employee_id": current_user.get("user_id"),
        "email": current_user.get("email"),
        "status": "active" if current_user.get("is_active") else "inactive",
    }
