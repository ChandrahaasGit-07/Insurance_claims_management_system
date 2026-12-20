from fastapi import APIRouter,Depends,HTTPException
from ..auth import authenticate,create_token,current_user
from ..config import get_settings
from ..models import *
from ..nlp.intent_classifier import IntentClassifier
from ..nlp.normalizer import normalize
from ..services.claim_service import ClaimService
r=APIRouter(prefix="/api/v1"); s=get_settings(); classifier=IntentClassifier(); claims=ClaimService(s.claims_file,s.rules_file)
@r.get("/health")
def health(): return {"status":"ok","service":s.app_name}
@r.post("/auth/login",response_model=TokenResponse)
def login(x:LoginRequest):
    u=authenticate(x.username,x.password)
    if not u: raise HTTPException(401,"Invalid username or password")
    return TokenResponse(access_token=create_token(u),username=u["username"],role=u["role"])
@r.post("/chat",response_model=ChatResponse)
def chat(x:ChatRequest,u=Depends(current_user)):
    q=normalize(x.message)
    if not q: raise HTTPException(400,"Message cannot be empty")
    i=classifier.predict(q); answer,cid=claims.answer(i.intent,u["username"],q)
    return ChatResponse(intent=i.intent,answer=answer,claim_id=cid,rule_based=i.rule_based,confidence=round(i.confidence,3))
