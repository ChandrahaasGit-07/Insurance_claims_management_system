from typing import Annotated
from fastapi import APIRouter, Depends, status

from app.dependencies import get_current_claimant
from app.schemas.feedback import FeedbackCreateRequest, FeedbackResponse
from app.services.feedback_service import create_feedback

router = APIRouter(prefix="/claims", tags=["Claim Feedback - Module 2"])
CurrentClaimant = Annotated[dict, Depends(get_current_claimant)]


@router.post("/{claim_id}/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def submit_feedback(claim_id: str, payload: FeedbackCreateRequest, claimant: CurrentClaimant):
    return create_feedback(claim_id, payload, claimant)
