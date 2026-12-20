import os
from pathlib import Path

os.environ["DEV_AUTH_BYPASS"] = "true"

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.services import json_db


@pytest.fixture(autouse=True)
def isolated_data(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "data_dir", tmp_path / "data")
    monkeypatch.setattr(settings, "upload_dir", tmp_path / "uploads")
    settings.data_dir.mkdir(parents=True)
    settings.upload_dir.mkdir(parents=True)
    json_db.initialize()
    json_db.insert("users", {
        "user_id": "USR-CLAIMANT-001", "full_name": "Ravi Demo",
        "email": "ravi@example.com", "role": "CLAIMANT", "is_active": True,
    })
    json_db.insert("users", {
        "user_id": "USR-OFFICER-001", "full_name": "Officer One",
        "email": "officer@example.com", "role": "CLAIMS_OFFICER", "is_active": True,
    })
    yield


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def headers():
    return {"X-User-Id": "USR-CLAIMANT-001"}


@pytest.fixture
def draft_payload():
    return {
        "claim_type": "HOSPITALIZATION",
        "reason_for_claim": "Hospital treatment and recovery",
        "hospital_name": "ABC Hospital",
        "hospital_address": "Chennai Main Road",
        "pincode": "600001",
        "treatment_date": "2026-09-10",
        "treatment_details": "Hospitalization for treatment",
        "claimed_amount": "50000.00",
    }
