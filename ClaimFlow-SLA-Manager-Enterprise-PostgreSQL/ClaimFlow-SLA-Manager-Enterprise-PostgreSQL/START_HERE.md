# START HERE

1. Open two terminals.
2. Start FastAPI from `Backend`.
3. Start Vite from `Frontend`.
4. Open `http://localhost:5173`.

Register two accounts for an end-to-end test:
- one as **Claimant**
- one as **Claims Officer**

Then:
1. Login as claimant.
2. Raise and save a claim as draft.
3. Upload the required documents.
4. Validate and submit the claim.
5. Logout.
6. Login as claims officer.
7. Open the submitted claim and use Approve, Reject, or Request Information.
8. Logout.
9. Login again as claimant and verify the claim status/history/notification.

All of these operations use the same PostgreSQL-backed backend. No Module 2 mock claims are seeded.

## Email notifications (Use Case 4)

ClaimFlow uses the existing Python `smtplib` email service. No additional mail package is required.

Copy `Backend/.env.example` to `Backend/.env` (or edit the existing `.env`) and configure a real SMTP mailbox:

```env
EMAIL_ENABLED=true
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-16-character-app-password
EMAIL_FROM=your-email@gmail.com
SMTP_USE_SSL=false
SMTP_USE_STARTTLS=true
SMTP_TIMEOUT_SECONDS=15
```

For Gmail, use a Google **App Password** rather than the normal account password when the account has 2-Step Verification enabled.

Use Case 4 sends:
- **Claim submitted:** confirmation, update-within-1-week message, claim details, and submitted document list.
- **Claim accepted:** clear acceptance email with claim details and officer remarks.
- **Claim rejected:** clear rejection email with claim details and officer remarks/reason.
- **Information requested:** the existing Use Case 2/3 mismatch-information email with the officer's requested information.

If SMTP is not configured, the claim/status change is still persisted and the API returns an `email_status` of `NOT_CONFIGURED` or `FAILED` so delivery is not falsely reported as successful.


## SLA Handling

The application monitors active submitted claims against a 7-day SLA. Twenty-four
hours before the deadline, the claim becomes `AT_RISK`. At the deadline, the
system escalates it to a Claim Manager and starts a separate 3-day manager review
window. The claimant receives an in-app notification and an email when SMTP is
configured.

To test the manager dashboard:
1. Register as **Claim Manager** or use an enterprise-provisioned manager account.
2. Login and open `/manager`.
3. For a fast local demo, temporarily set `SLA_DAYS` to a small value in `Backend/.env`
   (for example `SLA_DAYS=1`) and restart FastAPI. Do not use that value for production.

## PostgreSQL persistence

The application now uses PostgreSQL as the source of truth for users, claims,
document metadata, claim history, notifications, and feedback. Configure
`DATABASE_URL` in `Backend/.env`. See `Backend/database/README.md` and
`Backend/database/schema.sql` for pgAdmin setup. The old JSON snapshot is kept
only under `Backend/migration_source/` for one-time migration.
