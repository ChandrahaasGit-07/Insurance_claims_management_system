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

All of these operations use the same backend JSON data files. No Module 2 mock claims are seeded.
