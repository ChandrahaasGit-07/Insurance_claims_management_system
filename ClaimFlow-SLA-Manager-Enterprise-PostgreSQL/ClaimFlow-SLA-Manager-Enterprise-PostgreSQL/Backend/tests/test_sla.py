from datetime import datetime, timezone, timedelta

from app.repositories import postgres_repository as db
from app.services import sla_service


def test_initialize_claim_sla(monkeypatch):
    submitted = datetime(2026, 10, 2, 10, 0, tzinfo=timezone.utc)
    claim = {"claim_id": "CLM-TEST", "submitted_at": submitted.isoformat(), "status": "SUBMITTED"}

    monkeypatch.setattr(sla_service.db, "update", lambda *args, **kwargs: {**claim, **(args[3] if len(args) > 3 else {})})
    result = sla_service.initialize_claim_sla(claim)

    assert result["sla_started_at"] == submitted.isoformat()
    assert result["sla_deadline_at"].startswith("2026-10-09T10:00:00")
    assert result["sla_status"] == "ON_TRACK"


def test_escalation_adds_manager_window_and_notification(monkeypatch):
    now = datetime(2026, 10, 9, 10, 0, tzinfo=timezone.utc)
    claim = {
        "claim_id": "CLM-TEST",
        "claimant_user_id": "USR-C",
        "status": "UNDER_REVIEW",
        "submitted_at": (now - timedelta(days=7)).isoformat(),
        "sla_deadline_at": now.isoformat(),
        "sla_warning_at": (now - timedelta(days=1)).isoformat(),
        "sla_status": "AT_RISK",
        "sla_escalated": False,
        "assigned_officer_id": "USR-O",
    }
    stored = {}

    monkeypatch.setattr(sla_service, "_select_manager", lambda: {"user_id": "USR-M", "full_name": "Manager"})
    monkeypatch.setattr(sla_service.db, "update", lambda entity, key, value, changes: stored.update(changes) or {**claim, **stored})
    monkeypatch.setattr(sla_service.db, "insert", lambda *args, **kwargs: kwargs.get("record", {}))
    monkeypatch.setattr(sla_service, "create_notification", lambda *args, **kwargs: None)
    monkeypatch.setattr(sla_service, "_notify_claimant_escalation", lambda *args, **kwargs: None)

    result = sla_service.evaluate_claim_sla(claim, now)

    assert result["sla_escalated"] is True
    assert result["manager_id"] == "USR-M"
    deadline = datetime.fromisoformat(result["manager_deadline_at"])
    assert deadline == now + timedelta(days=3)
