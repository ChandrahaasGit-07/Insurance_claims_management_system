# PostgreSQL / pgAdmin setup

1. Install PostgreSQL and open pgAdmin.
2. Create a database named `claimflow`.
3. In pgAdmin, open **Query Tool** for `claimflow` and optionally execute `schema.sql`.
   The FastAPI application will also create missing tables automatically.
4. Copy `Backend/.env.example` to `Backend/.env`.
5. Set `DATABASE_URL`, for example:
   `postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/claimflow`
6. From the `Backend` directory run:
   `python -m pip install -r requirements.txt`
7. If you want to migrate the JSON snapshot that came with the old project:
   `python scripts/migrate_json_to_postgres.py --reset`
8. Start FastAPI:
   `uvicorn app.main:app --reload`

## Important

- PostgreSQL is now the application source of truth for users, claims, documents metadata, claim history, notifications, and feedback.
- Uploaded PDF/JPG/PNG bytes remain under `Backend/uploads` so the existing upload/view/AI flow is unchanged. PostgreSQL stores their metadata and filesystem path.
- `migration_source/` contains the old JSON snapshot only for one-time migration/backup. The running application never reads those files.
- `data/chatbot_rules.json` is static chatbot configuration, not operational claim/user storage.
