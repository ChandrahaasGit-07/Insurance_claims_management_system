from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)


class ChatResponse(BaseModel):
    intent: str
    answer: str
    claim_id: str | None = None
    claim: dict | None = None
    rule_based: bool = True
    confidence: float
