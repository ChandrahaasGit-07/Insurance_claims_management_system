from uuid import uuid4

from app.constants import FINAL_STATUSES
from app.exceptions import access_denied, conflict, not_found
from app.schemas.feedback import FeedbackCreateRequest
from app.repositories import postgres_repository as db
from app.services.module2_integrations import now_iso


def create_feedback(claim_id: str, payload: FeedbackCreateRequest, claimant: dict) -> dict:
    claim = db.find_by_id("claims", "claim_id", claim_id)
    if not claim:
        raise not_found("Claim")
    if claim.get("claimant_user_id") != claimant["user_id"]:
        raise access_denied("You can submit feedback only for your own claim.")
    if claim.get("status") not in FINAL_STATUSES:
        raise conflict("FEEDBACK_NOT_ALLOWED", "Feedback is allowed only after approval or rejection.")
    existing = db.find_many("feedback", lambda item: item.get("claim_id") == claim_id)
    if existing:
        raise conflict("FEEDBACK_ALREADY_SUBMITTED", "Feedback has already been submitted for this claim.")
    record = {
        "feedback_id": f"FDB-{uuid4().hex[:12].upper()}",
        "user_id": claimant["user_id"],
        "claim_id": claim_id,
        "rating": payload.rating,
        "comments": payload.comments,
        "submitted_at": now_iso(),
    }
    return db.insert("feedback", record)
