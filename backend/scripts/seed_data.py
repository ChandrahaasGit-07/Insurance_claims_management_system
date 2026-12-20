from pathlib import Path
import json
import sys

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.config import settings
from app.services import json_db


def write(entity: str, records: list[dict]) -> None:
    path = settings.data_dir / json_db.ENTITY_FILES[entity]
    path.write_text(json.dumps(records, indent=2), encoding="utf-8")


def main() -> None:
    json_db.initialize()
    users = [
        {
            "user_id": "USR-CLAIMANT-001",
            "full_name": "Ravi Demo",
            "email": "ravi.user@claimflow.local",
            "phone": "9000000001",
            "password_hash": "MEMBER_1_WILL_REPLACE_WITH_REAL_HASH",
            "role": "CLAIMANT",
            "is_active": True,
            "created_at": "2026-09-20T00:00:00+00:00"
        },
        {
            "user_id": "USR-OFFICER-001",
            "full_name": "Priya Officer",
            "email": "priya.officer@claimflow.local",
            "phone": "9000000002",
            "password_hash": "MEMBER_1_WILL_REPLACE_WITH_REAL_HASH",
            "role": "CLAIMS_OFFICER",
            "is_active": True,
            "created_at": "2026-09-20T00:00:00+00:00"
        },
        {
            "user_id": "USR-OFFICER-002",
            "full_name": "Arun Officer",
            "email": "arun.officer@claimflow.local",
            "phone": "9000000003",
            "password_hash": "MEMBER_1_WILL_REPLACE_WITH_REAL_HASH",
            "role": "CLAIMS_OFFICER",
            "is_active": True,
            "created_at": "2026-09-20T00:00:00+00:00"
        }
    ]
    write("users", users)
    for entity in ["claims", "documents", "claim_history", "notifications", "feedback"]:
        write(entity, [])
    print(f"Seeded Module 2 data in {settings.data_dir}")
    print("Use request header: X-User-Id: USR-CLAIMANT-001")


if __name__ == "__main__":
    main()
