from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import claims, feedback, health, chat
from app.routers.auth import router as auth_router
from app.routers.officer import router as officer_router
from app.routers.users import router as users_router
from app.services import json_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    json_db.initialize()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="ClaimFlow authentication and claimant claim-management API.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(users_router, prefix=settings.api_prefix)
app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(claims.router, prefix=settings.api_prefix)
app.include_router(feedback.router, prefix=settings.api_prefix)
app.include_router(officer_router, prefix=settings.api_prefix)
app.include_router(chat.router, prefix=settings.api_prefix)


@app.get("/health")
def health_check():
    return {"status": "healthy"}
