import json
import os
import threading
from pathlib import Path
from typing import Any, Callable

from app.config import settings

_LOCK = threading.RLock()
ENTITY_FILES = {
    "users": "users.json",
    "claims": "claims.json",
    "documents": "documents.json",
    "claim_history": "claim_history.json",
    "notifications": "notifications.json",
    "feedback": "feedback.json",
}


def initialize() -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    for filename in ENTITY_FILES.values():
        path = settings.data_dir / filename
        if not path.exists():
            _atomic_write(path, [])


def _path(entity: str) -> Path:
    if entity not in ENTITY_FILES:
        raise ValueError(f"Unknown JSON entity: {entity}")
    return settings.data_dir / ENTITY_FILES[entity]


def _read(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8") as handle:
            value = json.load(handle)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON in {path}") from exc
    if not isinstance(value, list):
        raise RuntimeError(f"Expected a JSON array in {path}")
    return value


def _atomic_write(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(records, handle, indent=2, ensure_ascii=False)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def read_all(entity: str) -> list[dict[str, Any]]:
    initialize()
    with _LOCK:
        return _read(_path(entity))


def find_by_id(entity: str, id_field: str, id_value: str) -> dict[str, Any] | None:
    return next((r for r in read_all(entity) if r.get(id_field) == id_value), None)


def find_many(entity: str, predicate: Callable[[dict[str, Any]], bool]) -> list[dict[str, Any]]:
    return [r for r in read_all(entity) if predicate(r)]


def insert(entity: str, record: dict[str, Any]) -> dict[str, Any]:
    initialize()
    with _LOCK:
        path = _path(entity)
        records = _read(path)
        records.append(record)
        _atomic_write(path, records)
    return record


def update(entity: str, id_field: str, id_value: str, changes: dict[str, Any]) -> dict[str, Any] | None:
    initialize()
    with _LOCK:
        path = _path(entity)
        records = _read(path)
        for index, record in enumerate(records):
            if record.get(id_field) == id_value:
                records[index] = {**record, **changes}
                _atomic_write(path, records)
                return records[index]
    return None


def delete(entity: str, id_field: str, id_value: str) -> dict[str, Any] | None:
    initialize()
    with _LOCK:
        path = _path(entity)
        records = _read(path)
        for index, record in enumerate(records):
            if record.get(id_field) == id_value:
                removed = records.pop(index)
                _atomic_write(path, records)
                return removed
    return None


# Authentication module compatibility helpers.
def find_user_by_email(email: str):
    users = read_all("users")
    for user in users:
        if user.get("email", "").lower() == email.lower():
            return user
    return None


def find_user_by_id(user_id: str):
    return find_by_id("users", "user_id", user_id)


def create_user(user: dict) -> dict:
    return insert("users", user)
