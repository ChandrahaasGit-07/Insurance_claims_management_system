from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_current_user
from app.constants import ClaimStatus, UserRole
from app.repositories import postgres_repository as db
from app.ai.document_intelligence import analyze_claim_documents

router = APIRouter(prefix="/officer", tags=["Claims Officer AI"])


def _require_officer(current_user=Depends(get_current_user)):
    if current_user.get("role") != UserRole.CLAIMS_OFFICER.value:
        raise HTTPException(status_code=403, detail="This endpoint requires the CLAIMS_OFFICER role.")
    return current_user


@router.get("/claims/{claim_id}/ai-analysis")
def analyze_claim(
    claim_id: str,
    current_user=Depends(_require_officer),
):
    """Run document intelligence for one submitted claim.

    This endpoint deliberately runs on demand from the officer dashboard so AI
    processing cannot break the existing claimant upload/submission workflow.
    """
    claim = db.find_by_id("claims", "claim_id", claim_id)
    if not claim or claim.get("status") == ClaimStatus.DRAFT.value:
        raise HTTPException(status_code=404, detail="Claim not found")

    documents = db.find_many(
        "documents",
        lambda item: item.get("claim_id") == claim_id,
    )
    analysis = analyze_claim_documents(claim, documents)

    status = claim.get("status")
    analysis["claim_summary"] = {
        "claim_type": claim.get("claim_type"),
        "hospital_name": claim.get("hospital_name"),
        "treatment_date": claim.get("treatment_date"),
        "claimed_amount": claim.get("claimed_amount"),
        "status": status,
    }
    analysis["requested_by"] = current_user.get("user_id")
    return analysis
