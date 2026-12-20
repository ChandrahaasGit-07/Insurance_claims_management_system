import json
import re
from pathlib import Path

from app.repositories import postgres_repository as db


class ClaimChatService:
    """Rule/NLP chatbot service integrated with ClaimFlow's existing JSON data."""

    def __init__(self, rules_file: Path):
        self.rules = json.loads(rules_file.read_text(encoding="utf-8"))

    def get_claim(self, claim_id: str):
        return db.find_by_id("claims", "claim_id", claim_id)

    def find(self, user_id: str, claim_id: str | None = None):
        if claim_id:
            claim = self.get_claim(claim_id)
            if claim and claim.get("claimant_user_id") == user_id:
                return claim
            return None

        user_claims = db.find_many(
            "claims",
            lambda claim: claim.get("claimant_user_id") == user_id,
        )

        if len(user_claims) == 1:
            return user_claims[0]

        return None

    def cid(self, text: str):
        # Original chatbot IDs plus ClaimFlow IDs such as CLM-2026-0001.
        match = re.search(r"\bCLM-\d+(?:-\d+)?\b", text.upper())
        return match.group(0) if match else None

    @staticmethod
    def _payment_status(claim: dict) -> str:
        explicit = claim.get("payment_status")
        if explicit:
            return str(explicit)
        status = claim.get("status")
        if status == "APPROVED":
            return "Processing"
        if status == "REJECTED":
            return "Not applicable"
        return "Not yet approved"

    def answer(self, intent: str, user_id: str, text: str):
        claim_id = self.cid(text)

        if intent == "greeting":
            return ("Hello! How can I help you with your claim today?", None)

        if intent == "unknown":
            return (
                "I can help you with claim status, required documents, "
                "eligibility, next steps, and payment status.",
                None,
            )

        if intent == "claim_documents":
            documents = self.rules["documents"]
            answer = (
                "The standard claim documents are:\n"
                + "\n".join(f"• {document}" for document in documents)
            )
            return answer, None

        claim = self.find(user_id, claim_id)

        if intent == "claim_info":
            if not claim:
                return (
                    "Please provide your claim ID so I can show the claim information, "
                    "for example CLM-2026-0001.",
                    None,
                )

            status = str(claim.get("status", "UNKNOWN")).replace("_", " ").title()
            amount = claim.get("claimed_amount") or claim.get("claim_amount") or 0
            claim_type = claim.get("claim_type") or "Not specified"
            hospital = claim.get("hospital_name") or "Not specified"
            treatment_date = claim.get("treatment_date") or "Not specified"
            answer = (
                f"**Claim {claim['claim_id']}**\n"
                f"• Status: **{status}**\n"
                f"• Claim type: {claim_type}\n"
                f"• Amount: ₹{amount}\n"
                f"• Hospital: {hospital}\n"
                f"• Treatment date: {treatment_date}"
            )
            return answer, claim["claim_id"]

        if intent == "claim_status":
            if not claim:
                return (
                    "I could not identify an accessible claim. "
                    "Please provide your claim ID, for example CLM-2026-0001.",
                    None,
                )

            status = claim["status"]
            status_key = status.replace("_", " ").title()
            status_message = self.rules["status_messages"].get(
                status_key,
                "Your claim is currently being processed.",
            )
            answer = (
                f"Claim {claim['claim_id']} is currently "
                f"**{status_key}**.\n{status_message}"
            )
            return answer, claim["claim_id"]

        if intent == "claim_next_steps":
            if not claim:
                return (
                    "Please provide your claim ID so I can "
                    "check the next steps for your claim.",
                    None,
                )
            return self.rules["next_steps"], claim["claim_id"]

        if intent == "claim_payment":
            if not claim:
                return (
                    "Please provide your claim ID so I can "
                    "check the payment status.",
                    None,
                )
            answer = (
                f"Claim {claim['claim_id']} payment status: "
                f"**{self._payment_status(claim)}**."
            )
            return answer, claim["claim_id"]

        if intent == "claim_eligibility":
            if not claim:
                return (
                    "Eligibility depends on your policy coverage "
                    "and claim details. Please provide your claim ID "
                    "so I can check the applicable claim.",
                    None,
                )
            return (
                "Eligibility depends on the policy coverage "
                "and the details of your claim. Your claim "
                f"{claim['claim_id']} can be reviewed based "
                "on the applicable policy rules.",
                claim["claim_id"],
            )

        if intent == "claim_help":
            return (
                "I can help you with:\n"
                "• Claim status\n"
                "• Required documents\n"
                "• Claim eligibility\n"
                "• Next steps\n"
                "• Payment status\n\n"
                "For cases requiring human review, "
                "please contact the claims team.",
                claim["claim_id"] if claim else None,
            )

        return (
            "I can help you with claim status, required documents, "
            "eligibility, next steps, and payment status.",
            claim["claim_id"] if claim else None,
        )
