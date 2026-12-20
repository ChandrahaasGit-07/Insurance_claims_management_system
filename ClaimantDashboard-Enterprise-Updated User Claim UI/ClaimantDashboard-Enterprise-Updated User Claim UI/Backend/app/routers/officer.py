from datetime import datetime, timezone
import os

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.constants import ClaimStatus, UserRole
from app.dependencies import get_current_user
from app.services import json_db
from app.services.module2_integrations import create_notification, now_iso, record_history

router = APIRouter(prefix="/officer", tags=["Claims Officer"])


def _require_officer(current_user=Depends(get_current_user)):
    if current_user.get("role") != UserRole.CLAIMS_OFFICER.value:
        raise HTTPException(status_code=403, detail="This endpoint requires the CLAIMS_OFFICER role.")
    return current_user


class ClaimActionRequest(BaseModel):
    officer_name: str | None = None
    reason: str | None = None


def _normalize_claim(claim: dict) -> dict:
    claimant = json_db.find_by_id("users", "user_id", claim.get("claimant_user_id", "")) or {}
    status = str(claim.get("status", ""))
    officer_status = "NEEDS_INFO" if status == ClaimStatus.NEEDS_INFORMATION.value else status
    return {
        **claim,
        "claimant_name": claimant.get("full_name") or claim.get("claimant_name") or "Claimant",
        "claimant_email": claimant.get("email") or claim.get("claimant_email"),
        "phone": claimant.get("phone") or claim.get("phone"),
        "employee_id": claimant.get("user_id") or claim.get("employee_id"),
        "claim_type": claim.get("claim_type", ""),
        "claim_amount": claim.get("claimed_amount", 0),
        "status": officer_status,
        "submitted_on": claim.get("submitted_at") or claim.get("created_at"),
        "assigned_officer": claim.get("assigned_officer_id"),
        "address": claim.get("hospital_address"),
        "reason": claim.get("reason_for_claim"),
        "description": claim.get("treatment_details"),
        "history": [
            {
                "action": str(item.get("status_to", "")).lower().replace("_", " "),
                "officer": item.get("updated_by_user_id", "System"),
                "note": item.get("remarks") or "",
                "timestamp": item.get("changed_at"),
            }
            for item in json_db.find_many("claim_history", lambda item: item.get("claim_id") == claim.get("claim_id"))
        ],
    }


def _claims_for_officer(current_user: dict):
    records = json_db.find_many(
        "claims",
        lambda claim: claim.get("status") != ClaimStatus.DRAFT.value
    )
    records.sort(key=lambda item: item.get("submitted_at") or item.get("updated_at") or "", reverse=True)
    return [_normalize_claim(claim) for claim in records]


@router.get("/claims")
def list_claims(current_user=Depends(_require_officer)):
    return _claims_for_officer(current_user)


@router.get("/claims/summary")
def dashboard_summary(current_user=Depends(_require_officer)):
    claims = _claims_for_officer(current_user)
    status_counts = {
        "submitted": sum(1 for c in claims if c["status"] == "SUBMITTED"),
        "under_review": sum(1 for c in claims if c["status"] == "UNDER_REVIEW"),
        "needs_info": sum(1 for c in claims if c["status"] == "NEEDS_INFO"),
        "approved": sum(1 for c in claims if c["status"] == "APPROVED"),
        "rejected": sum(1 for c in claims if c["status"] == "REJECTED"),
    }
    total_amount = sum(float(c.get("claim_amount") or 0) for c in claims)
    assigned = sum(1 for c in claims if c.get("assigned_officer") == current_user["user_id"])
    return {
        "total_claims": len(claims),
        "total_amount": total_amount,
        "assigned_to_you": assigned,
        "status_counts": status_counts,
        "recent_claims": claims[:5],
        "metrics": {
            "total_claims": len(claims),
            "total_amount": total_amount,
            "assigned_to_you": assigned,
            "status_counts": status_counts,
        },
    }


@router.get("/claims/{claim_id}")
def get_claim(claim_id: str, current_user=Depends(_require_officer)):
    claim = json_db.find_by_id("claims", "claim_id", claim_id)
    if not claim or claim.get("status") == ClaimStatus.DRAFT.value:
        raise HTTPException(status_code=404, detail="Claim not found")
    return _normalize_claim(claim)


@router.get("/claims/{claim_id}/documents")
def get_documents(claim_id: str, current_user=Depends(_require_officer)):
    claim = json_db.find_by_id("claims", "claim_id", claim_id)
    if not claim or claim.get("status") == ClaimStatus.DRAFT.value:
        raise HTTPException(status_code=404, detail="Claim not found")
    documents = json_db.find_many("documents", lambda item: item.get("claim_id") == claim_id)
    return [
        {
            "name": item.get("original_file_name") or item.get("document_type", "Document"),
            "uploaded_on": (item.get("uploaded_at") or "")[:10],
            "size": f'{round(float(item.get("size_bytes", item.get("file_size", 0))) / 1024, 1)} KB' if item.get("size_bytes", item.get("file_size")) else "Verified",
            "document_id": item.get("document_id"),
            "document_type": item.get("document_type"),
            "mime_type": item.get("mime_type") or "application/octet-stream",
        }
        for item in documents
    ]


@router.get("/claims/{claim_id}/documents/{document_id}/view")
def view_document(claim_id: str, document_id: str, current_user=Depends(_require_officer)):
    """Stream a claim document to an authenticated claims officer."""
    claim = json_db.find_by_id("claims", "claim_id", claim_id)
    if not claim or claim.get("status") == ClaimStatus.DRAFT.value:
        raise HTTPException(status_code=404, detail="Claim not found")

    document = json_db.find_by_id("documents", "document_id", document_id)
    if not document or document.get("claim_id") != claim_id:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = document.get("file_path")
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Document file is unavailable")

    return FileResponse(
        path=file_path,
        media_type=document.get("mime_type") or "application/octet-stream",
        filename=document.get("original_file_name") or "claim-document",
        headers={"Content-Disposition": "inline"},
    )


def _update_status(claim_id: str, status: str, current_user: dict, reason: str | None = None):
    claim = json_db.find_by_id("claims", "claim_id", claim_id)
    if not claim or claim.get("status") == ClaimStatus.DRAFT.value:
        return None

    stored_status = ClaimStatus.NEEDS_INFORMATION.value if status == "NEEDS_INFO" else status
    now = now_iso()
    json_db.update("claims", "claim_id", claim_id, {
        "status": stored_status,
        "assigned_officer_id": current_user["user_id"],
        "reviewed_at": now if stored_status in {ClaimStatus.APPROVED.value, ClaimStatus.REJECTED.value} else claim.get("reviewed_at"),
        "updated_at": now,
        "remarks": reason or claim.get("remarks"),
    })
    record_history(
        claim_id,
        current_user["user_id"],
        claim.get("status"),
        stored_status,
        reason or "Reviewed by claims officer",
    )
    if claim.get("claimant_user_id"):
        message = {
            ClaimStatus.APPROVED.value: f"Claim {claim_id} was approved.",
            ClaimStatus.REJECTED.value: f"Claim {claim_id} was rejected.",
            ClaimStatus.NEEDS_INFORMATION.value: f"Additional information was requested for claim {claim_id}.",
        }[stored_status]
        create_notification(claim["claimant_user_id"], claim_id, message)
    return _normalize_claim(json_db.find_by_id("claims", "claim_id", claim_id))


@router.post("/claims/{claim_id}/approve")
def approve(claim_id: str, payload: ClaimActionRequest, current_user=Depends(_require_officer)):
    claim = _update_status(claim_id, ClaimStatus.APPROVED.value, current_user, payload.reason)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return {"message": "Claim approved", "claim": claim}


@router.post("/claims/{claim_id}/reject")
def reject(claim_id: str, payload: ClaimActionRequest, current_user=Depends(_require_officer)):
    if not payload.reason or not payload.reason.strip():
        raise HTTPException(status_code=400, detail="A rejection reason is required")
    claim = _update_status(claim_id, ClaimStatus.REJECTED.value, current_user, payload.reason)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return {"message": "Claim rejected", "claim": claim}


@router.post("/claims/{claim_id}/request-info")
def request_info(claim_id: str, payload: ClaimActionRequest, current_user=Depends(_require_officer)):
    if not payload.reason or not payload.reason.strip():
        raise HTTPException(status_code=400, detail="A reason for requesting information is required")
    claim = _update_status(claim_id, "NEEDS_INFO", current_user, payload.reason)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return {"message": "Additional info requested", "claim": claim}


@router.get("/notifications")
def notifications(current_user=Depends(_require_officer)):
    records = json_db.find_many(
        "notifications",
        lambda item: item.get("user_id") == current_user["user_id"]
    )
    records.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return [
        {
            "id": item.get("notification_id"),
            "message": item.get("message", ""),
            "claim_id": item.get("claim_id"),
            "type": "success" if "approved" in item.get("message", "").lower()
                    else "danger" if "rejected" in item.get("message", "").lower()
                    else "warning" if "information" in item.get("message", "").lower()
                    else "user",
            "timestamp": item.get("created_at"),
        }
        for item in records
    ]


@router.get("/profile")
def profile(current_user=Depends(_require_officer)):
    claims = _claims_for_officer(current_user)
    assigned = sum(1 for c in claims if c.get("assigned_officer") == current_user["user_id"])
    return {
        "name": current_user.get("full_name", "Claims Officer"),
        "role": "Claims Officer",
        "status": "active" if current_user.get("is_active") else "inactive",
        "employee_id": current_user.get("user_id"),
        "email": current_user.get("email"),
        "phone": current_user.get("phone"),
        "department": "Claims Operations",
        "location": "Hyderabad",
        "claims_handled": assigned,
        "sla_performance": "98%",
    }
