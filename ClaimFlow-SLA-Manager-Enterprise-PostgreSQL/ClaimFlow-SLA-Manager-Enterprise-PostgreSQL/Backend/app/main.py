from contextlib import asynccontextmanager
import threading
import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import claims, feedback, health, chat, ai
from app.routers.auth import router as auth_router
from app.routers.officer import router as officer_router
from app.routers.manager import router as manager_router
from app.routers.users import router as users_router
from app.repositories import postgres_repository as db
from app.services.sla_service import evaluate_all_active_claims


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.initialize()
    stop_event = threading.Event()

    def sla_worker():
        # Operational SLA monitor. It does not mutate the existing claim status
        # or AI outputs; it only maintains SLA metadata/escalation events.
        while not stop_event.is_set():
            try:
                evaluate_all_active_claims()
            except Exception as exc:
                # Keep the API alive if one monitoring cycle encounters bad data.
                print(f"[SLA monitor] {exc}")
            stop_event.wait(max(10, settings.sla_worker_interval_seconds))

    worker = threading.Thread(target=sla_worker, name="claimflow-sla-monitor", daemon=True)
    worker.start()
    try:
        yield
    finally:
        stop_event.set()
        worker.join(timeout=2)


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
app.include_router(manager_router, prefix=settings.api_prefix)
app.include_router(chat.router, prefix=settings.api_prefix)
app.include_router(ai.router, prefix=settings.api_prefix)


@app.get("/health")
def health_check():
    return {"status": "healthy"}
