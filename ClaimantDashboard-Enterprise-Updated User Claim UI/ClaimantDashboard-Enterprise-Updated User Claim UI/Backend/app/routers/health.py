from fastapi import APIRouter
from app.config import settings

router = APIRouter(tags=["Health"])


@router.get("/health")
def health():
    return {"status": "ok", "application": settings.app_name, "module": "Module 2 - Claimant Claims"}
