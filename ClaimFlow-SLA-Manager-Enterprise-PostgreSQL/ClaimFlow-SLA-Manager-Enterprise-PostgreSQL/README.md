# ClaimFlow Combined — Claimant + Claims Officer

This project combines the ClaimFlow claimant application and the Claim Officer dashboard into one React + FastAPI application.

## Data flow

There is one FastAPI backend backed by PostgreSQL. The old JSON snapshot is retained only for one-time migration.

- Users register through the ClaimFlow UI as either **Claimant** or **Claims Officer**.
- Login returns a JWT and the logged-in user's role.
- Claimants can create, save, upload documents, validate, and submit claims.
- On submission, the existing assignment logic selects an active claims officer with the lowest workload.
- Claims officers log in with their own account and see submitted claims from PostgreSQL.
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

The original claimant claim creation, validation, document, submission, assignment, history, and authentication services are retained. The officer dashboard is integrated through `Backend/app/routers/officer.py`, and all operational persistence now goes through the PostgreSQL repository. The source officer UI is retained under `Frontend/src/officer/`.

For this development MVP, role selection is available during registration. In a production deployment, officer-role creation should normally be restricted to an administrator/identity provider.

## AI Document Intelligence

The integrated ClaimFlow version includes an on-demand AI analysis endpoint for claims officers:

`GET /api/v1/officer/claims/{claim_id}/ai-analysis`

The AI layer is lightweight and fully local. It does **not** use pretrained models or download model weights from Hugging Face.

- **Document classification:** TF-IDF similarity against local document profiles plus keyword evidence.
- **Data extraction:** local NLP-style label detection, regular expressions, date parsing, and amount parsing.
- **Document validation:** claim/document field comparisons, document completeness checks, and cross-document consistency checks.
- **OCR:** intentionally not included in this MVP; image-only/scanned documents are reported as needing OCR.

The AI layer is separated from the existing authentication, claim lifecycle, document upload, assignment, and deterministic workflow validation. AI results are officer-facing review signals and do not automatically approve or reject claims.

## Email Notification – Request Information

When a Claims Officer selects **Request Information** and submits a reason, ClaimFlow:

1. Moves the claim to `NEEDS_INFORMATION`.
2. Keeps the existing in-app claimant notification.
3. Looks up the claimant's registered email address.
4. Sends an email with subject **Document Mismatch, required some more information**.
5. Includes the claim ID, claim type, hospital, treatment date, claim amount, and the officer's requested information/reason.

### SMTP configuration

The implementation uses Python's standard SMTP library. No additional email SDK is required.

Set these values in `Backend/.env` for a real SMTP provider:

```env
EMAIL_ENABLED=true
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=your-smtp-username
SMTP_PASSWORD=your-smtp-password
EMAIL_FROM=claims@your-company.com
SMTP_USE_SSL=false
SMTP_USE_STARTTLS=true
SMTP_TIMEOUT_SECONDS=15
```

For providers that require SSL from connection start (for example an SMTP SSL endpoint), use:

```env
SMTP_USE_SSL=true
SMTP_USE_STARTTLS=false
```

Keep SMTP credentials out of Git and do not commit production passwords or API keys.

If `EMAIL_ENABLED=false`, the application remains usable for local development and reports `NOT_CONFIGURED` for the email step rather than pretending an email was sent.


## SLA Handling and Claim Manager escalation

ClaimFlow now includes a separate SLA operations layer. It does not change the
existing ClaimStatus lifecycle or AI decision signals.

Default configuration:
- Claim processing SLA: 7 days from submission.
- SLA warning: 24 hours before the deadline.
- Escalation: when the 7-day deadline is reached and the claim is not finalized.
- Claim Manager review window after escalation: 3 additional days.

When a claim is escalated:
1. The system assigns it to an active Claim Manager.
2. The claimant receives an in-app notification and, when SMTP is configured, an email.
3. The claimant message explains that the original 7-day SLA was reached and an additional 3 days are provided for finalization.
4. The Claim Manager sees the claim in `/manager` and can finalize it.
5. The original claim status remains unchanged; SLA state is tracked separately for operational reporting.

For a quick demo, register a user as **Claim Manager**. In production, manager-role creation should be restricted to an administrator/enterprise identity provider.


## Persistence architecture

```text
FastAPI Router / Controller
          |
          v
Existing Service / Business Logic
          |
          v
app/repositories/postgres_repository.py
          |
          v
SQLAlchemy ORM
          |
          v
PostgreSQL (view/manage with pgAdmin)
```

The business rules and API routes are intentionally preserved. The persistence implementation behind them has changed from JSON file CRUD to PostgreSQL CRUD.
