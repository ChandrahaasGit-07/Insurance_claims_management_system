from pathlib import Path
import sys

BACKEND = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND))

from app.repositories import postgres_repository as db


def main() -> None:
    """Reset development PostgreSQL data.

    Uploaded files are deliberately not deleted because they are filesystem
    artifacts rather than relational records.
    """
    db.initialize()
    db.reset_all_data()
    print("ClaimFlow PostgreSQL data reset successfully.")
    print("Register a Claimant or Claims Officer from the application UI.")


if __name__ == "__main__":
    main()
