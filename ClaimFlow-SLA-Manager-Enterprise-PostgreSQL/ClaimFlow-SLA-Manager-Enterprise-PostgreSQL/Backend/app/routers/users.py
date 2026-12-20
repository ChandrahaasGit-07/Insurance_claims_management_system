from fastapi import APIRouter, Depends

from app.dependencies import get_current_user
from app.schemas.user import UserResponse
from app.repositories import postgres_repository as db


router = APIRouter(
    prefix="/users",
    tags=["Users"]
)


@router.get(
    "/me",
    response_model=UserResponse
)
def get_my_profile(
    current_user=Depends(get_current_user)
):
    return current_user

@router.get("/notifications")
def get_my_notifications(current_user=Depends(get_current_user)):
    records = db.find_many(
        "notifications",
        lambda item: item.get("user_id") == current_user["user_id"]
    )
    records.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return records
