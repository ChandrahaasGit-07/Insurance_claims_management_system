# ClaimFlow MVP - Module 2 Backend

This package implements Member 2's claimant workflow:

- Create and edit a DRAFT claim
- Upload, download, and delete documents
- Rule-based validation
- Exact duplicate screening
- Submit a valid claim
- Temporary lowest-workload officer assignment adapter
- Claimant claim list and complete detail view
- Claim history retrieval
- Respond to NEEDS_INFORMATION
- Submit final-state feedback

## Run locally

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python scripts\seed_data.py
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

For Module 2 independent testing, click **Authorize** is not required. Add this header to requests:

```text
X-User-Id: USR-CLAIMANT-001
```

When Member 1 integrates JWT authentication, replace the development branch in
`app/dependencies.py` with the shared `get_current_claimant` dependency.

## Required upload sequence

1. POST `/api/v1/claims` to create a DRAFT and receive `claim_id`.
2. POST required documents to `/api/v1/claims/{claim_id}/documents`.
3. POST `/api/v1/claims/{claim_id}/validate`.
4. POST `/api/v1/claims/{claim_id}/submit`.

## Run tests

```powershell
pytest -q
```

## Integration boundaries

`module2_integrations.py` is a temporary standalone adapter. Member 3 can replace
its history, assignment, and notification functions while preserving their signatures.
