from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status

from app.config import ACCESS_TOKEN_EXPIRE_MINUTES
from app.constants import UserRole
from app.schemas.user import (
    UserRegisterRequest,
    UserLoginRequest,
    UserResponse,
    LoginResponse
)
from app.security import (
    hash_password,
    verify_password,
    create_access_token
)
from app.repositories.postgres_repository import (
    find_user_by_email,
    create_user
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register(user_data: UserRegisterRequest):

    existing_user = find_user_by_email(
        user_data.email
    )

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )

    new_user = {
        "user_id": f"USR-{uuid4().hex[:8].upper()}",
        "full_name": user_data.full_name,
        "email": user_data.email,
        "password_hash": hash_password(
            user_data.password
        ),
        "role": user_data.role.value,
        "phone": user_data.phone,
        "is_active": True,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
    }

    create_user(new_user)

    return new_user


@router.post(
    "/login",
    response_model=LoginResponse
)
def login(user_data: UserLoginRequest):

    user = find_user_by_email(
        user_data.email
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if not user["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive"
        )

    password_valid = verify_password(
        user_data.password,
        user["password_hash"]
    )

    if not password_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    token = create_access_token(
        user_id=user["user_id"],
        role=user["role"]
    )

    user_response = UserResponse(
        user_id=user["user_id"],
        full_name=user["full_name"],
        email=user["email"],
        role=user["role"],
        phone=user.get("phone"),
        is_active=user["is_active"]
    )

    return LoginResponse(
        access_token=token,
        token_type="bearer",
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=user_response
    )