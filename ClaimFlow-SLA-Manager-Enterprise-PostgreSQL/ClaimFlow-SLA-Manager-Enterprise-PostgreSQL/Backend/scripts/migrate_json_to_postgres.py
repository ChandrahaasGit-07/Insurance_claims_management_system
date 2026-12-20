"""One-time migration from the old JSON data snapshot to PostgreSQL.

Run from Backend after PostgreSQL is configured:
    python scripts/migrate_json_to_postgres.py

By default the script does not delete existing PostgreSQL rows. Use --reset
to clear ClaimFlow relational data before importing the snapshot.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.config import settings
from app.repositories import postgres_repository as db


ENTITIES = (
    "users",
    "claims",
    "documents",
    "claim_history",
    "notifications",
    "feedback",
)


def load_json(entity: str) -> list[dict]:
    path = BACKEND / "migration_source" / f"{entity}.json"
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, list):
        raise ValueError(f"{path} must contain a JSON array")
    return value


def normalize_document_path(document: dict) -> dict:
    """Make legacy Windows paths portable in the current project."""
    claim_id = document.get("claim_id")
    stored_name = document.get("stored_file_name")
    if claim_id and stored_name:
        document["file_path"] = str(
            (settings.upload_dir / claim_id / stored_name).resolve()
        )
    return document


def main(reset: bool = False) -> None:
    db.initialize()

    if reset:
        db.reset_all_data()

    imported = {}
    for entity in ENTITIES:
        records = load_json(entity)
        if entity == "documents":
            records = [normalize_document_path(r) for r in records]

        count = 0
        for record in records:
            identifier = db.ID_FIELDS[entity]
            existing = db.find_by_id(entity, identifier, record.get(identifier))
            if existing:
                continue
            db.insert(entity, record)
            count += 1
        imported[entity] = count

    print("Migration complete.")
    for entity, count in imported.items():
        print(f"  {entity}: {count} inserted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing ClaimFlow PostgreSQL rows before importing.",
    )
    args = parser.parse_args()
    main(reset=args.reset)
