# ClaimFlow Combined — Claimant + Claims Officer

This project combines the ClaimFlow claimant application and the Claim Officer dashboard into one React + FastAPI application.

## Data flow

There is one backend and one JSON data store. Mock claimant/claim records from the two source modules are not used.

- Users register through the ClaimFlow UI as either **Claimant** or **Claims Officer**.
- Login returns a JWT and the logged-in user's role.
- Claimants can create, save, upload documents, validate, and submit claims.
- On submission, the existing assignment logic selects an active claims officer with the lowest workload.
- Claims officers log in with their own account and see submitted claims from the same `claims.json`.
- Officer decisions update that same claim record, so the claimant immediately sees the updated status/history.
- Officer actions also create notifications for the claimant.

## Run backend

```powershell
cd Backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend: http://127.0.0.1:8000

## Run frontend

```powershell
cd Frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## User flow

### Claimant
Register as Claimant -> Login -> Dashboard -> Raise Claim -> Save Draft -> Upload required documents -> Validate -> Submit.

### Claims Officer
Register as Claims Officer -> Login -> Claims Office Dashboard -> Open a submitted claim -> Review documents/details -> Approve / Reject / Request Information.

## Important

The original claimant claim creation, validation, document, submission, assignment, history, and authentication services are retained. The officer dashboard is integrated through `Backend/app/routers/officer.py`, which is an API adapter over the same existing JSON data/services. The source officer UI is retained under `Frontend/src/officer/`.

For this development MVP, role selection is available during registration. In a production deployment, officer-role creation should normally be restricted to an administrator/identity provider.
