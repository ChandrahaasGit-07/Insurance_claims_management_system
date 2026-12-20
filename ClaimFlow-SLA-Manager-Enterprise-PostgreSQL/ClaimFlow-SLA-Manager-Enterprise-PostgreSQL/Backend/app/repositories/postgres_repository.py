"""PostgreSQL repository used by all ClaimFlow persistence operations.

This module intentionally exposes the same small CRUD surface that the former
JSON adapter exposed. That lets the existing business logic remain unchanged
while moving persistence to PostgreSQL.

Application flow:
    FastAPI router/controller -> existing service/business logic -> repository -> PostgreSQL
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Callable

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.inspection import inspect

from app.db.database import SessionLocal, initialize_database
from app.db.models import (
    Base,
    Claim,
    ClaimHistory,
    Document,
    Feedback,
    Notification,
    User,
)

ENTITY_MODELS = {
    "users": User,
    "claims": Claim,
    "documents": Document,
    "claim_history": ClaimHistory,
    "notifications": Notification,
    "feedback": Feedback,
}

ID_FIELDS = {
    "users": "user_id",
    "claims": "claim_id",
    "documents": "document_id",
    "claim_history": "history_id",
    "notifications": "notification_id",
    "feedback": "feedback_id",
}


def initialize() -> None:
    initialize_database()


def _model(entity: str):
    try:
        return ENTITY_MODELS[entity]
    except KeyError as exc:
        raise ValueError(f"Unknown PostgreSQL entity: {entity}") from exc


def _coerce(value: Any, column: Any) -> Any:
    if value is None:
        return None

    type_name = type(column.type).__name__.lower()
    if type_name == "date" and isinstance(value, str):
        return date.fromisoformat(value)
    if "datetime" in type_name and isinstance(value, str):
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed
    if "numeric" in type_name and isinstance(value, str):
        return Decimal(value)
    return value


def _row_to_dict(row: Any) -> dict[str, Any]:
    mapper = inspect(row.__class__)
    result: dict[str, Any] = {}

    for column in mapper.columns:
        if column.key == "extra_data":
            continue
        value = getattr(row, column.key)
        if isinstance(value, Decimal):
            value = format(value, ".2f")
        elif isinstance(value, (datetime, date)):
            value = value.isoformat()
        result[column.key] = value

    extra = getattr(row, "extra_data", None) or {}
    result.update(extra)
    return result


def _split_record(model: Any, record: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    columns = {column.key: column for column in inspect(model).columns}
    known: dict[str, Any] = {}
    extra: dict[str, Any] = {}

    for key, value in record.items():
        if key == "extra_data":
            if isinstance(value, dict):
                extra.update(value)
            continue
        if key in columns:
            known[key] = _coerce(value, columns[key])
        else:
            extra[key] = value

    return known, extra


def read_all(entity: str) -> list[dict[str, Any]]:
    model = _model(entity)
    with SessionLocal() as session:
        rows = session.scalars(select(model)).all()
        return [_row_to_dict(row) for row in rows]


def find_by_id(entity: str, id_field: str, id_value: str) -> dict[str, Any] | None:
    model = _model(entity)
    if id_field not in {column.key for column in inspect(model).columns}:
        raise ValueError(f"Unknown id field '{id_field}' for entity '{entity}'")

    with SessionLocal() as session:
        row = session.scalar(
            select(model).where(getattr(model, id_field) == id_value)
        )
        return _row_to_dict(row) if row else None


def find_many(entity: str, predicate: Callable[[dict[str, Any]], bool]) -> list[dict[str, Any]]:
    """Return records from PostgreSQL matching the existing business predicate.

    The predicate shape is retained for compatibility with the existing
    business logic. The source of truth is PostgreSQL; no JSON files are read.
    """
    return [record for record in read_all(entity) if predicate(record)]


def insert(entity: str, record: dict[str, Any]) -> dict[str, Any]:
    model = _model(entity)
    known, extra = _split_record(model, record)
    known["extra_data"] = extra

    with SessionLocal() as session:
        row = model(**known)
        session.add(row)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            raise
        session.refresh(row)
        return _row_to_dict(row)


def update(
    entity: str,
    id_field: str,
    id_value: str,
    changes: dict[str, Any],
) -> dict[str, Any] | None:
    model = _model(entity)
    columns = {column.key for column in inspect(model).columns}

    with SessionLocal() as session:
        row = session.scalar(
            select(model).where(getattr(model, id_field) == id_value)
        )
        if row is None:
            return None

        known, extra_changes = _split_record(model, changes)
        for key, value in known.items():
            setattr(row, key, value)

        existing_extra = getattr(row, "extra_data", None) or {}
        if extra_changes:
            setattr(row, "extra_data", {**existing_extra, **extra_changes})

        session.commit()
        session.refresh(row)
        return _row_to_dict(row)


def delete(entity: str, id_field: str, id_value: str) -> dict[str, Any] | None:
    model = _model(entity)

    with SessionLocal() as session:
        row = session.scalar(
            select(model).where(getattr(model, id_field) == id_value)
        )
        if row is None:
            return None
        result = _row_to_dict(row)
        session.delete(row)
        session.commit()
        return result


def find_user_by_email(email: str) -> dict[str, Any] | None:
    with SessionLocal() as session:
        row = session.scalar(
            select(User).where(User.email.ilike(email))
        )
        return _row_to_dict(row) if row else None


def find_user_by_id(user_id: str) -> dict[str, Any] | None:
    return find_by_id("users", "user_id", user_id)


def create_user(user: dict[str, Any]) -> dict[str, Any]:
    return insert("users", user)


def reset_all_data() -> None:
    """Development-only reset helper; does not delete uploaded files."""
    # Delete in dependency-safe order.
    with SessionLocal() as session:
        for model in (Feedback, Notification, ClaimHistory, Document, Claim, User):
            session.query(model).delete(synchronize_session=False)
        session.commit()
