from pathlib import Path
import sys

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.config import settings
from app.services import json_db


def main() -> None:
    """Reset the development JSON store to empty records.

    No users, claims, officers, or notifications are seeded. Create accounts
    through the application registration flow instead.
    """
    json_db.initialize()
    for filename in json_db.ENTITY_FILES.values():
        (settings.data_dir / filename).write_text("[]", encoding="utf-8")
    print(f"Development data reset in {settings.data_dir}")
    print("Register a Claimant or Claims Officer from the application UI.")


if __name__ == "__main__":
    main()
