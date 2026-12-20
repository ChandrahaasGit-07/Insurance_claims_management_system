from fastapi import APIRouter, Depends, HTTPException

from app.config import settings
from app.dependencies import get_current_claimant
from app.nlp.intent_classifier import IntentClassifier
from app.nlp.normalizer import normalize
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ClaimChatService

router = APIRouter(prefix="/chat", tags=["ClaimFlow Assistant"])

classifier = IntentClassifier()
chat_service = ClaimChatService(settings.data_dir / "chatbot_rules.json")


@router.post("", response_model=ChatResponse)
def chat(payload: ChatRequest, claimant=Depends(get_current_claimant)):
    query = normalize(payload.message)
    if not query:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    intent_result = classifier.predict(query)
    answer, claim_id = chat_service.answer(
        intent_result.intent,
        claimant["user_id"],
        query,
    )

    return ChatResponse(
        intent=intent_result.intent,
        answer=answer,
        claim_id=claim_id,
        rule_based=intent_result.rule_based,
        confidence=round(intent_result.confidence, 3),
    )
