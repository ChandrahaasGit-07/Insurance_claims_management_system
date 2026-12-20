from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import claims, feedback, health
from app.services import json_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    json_db.initialize()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Standalone Module 2 backend for claimant claims, documents, validation, submission, history, information response, and feedback.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix=settings.api_prefix)
app.include_router(claims.router, prefix=settings.api_prefix)
app.include_router(feedback.router, prefix=settings.api_prefix)
