import json
import re
from pathlib import Path


class ClaimService:

    def __init__(self, claims_file: Path, rules_file: Path):
        self.claims = json.loads(
            claims_file.read_text(encoding="utf-8")
        )

        self.rules = json.loads(
            rules_file.read_text(encoding="utf-8")
        )

    def get_claim(self, claim_id):
        return next(
            (
                claim
                for claim in self.claims
                if claim["claim_id"].upper() == claim_id.upper()
            ),
            None
        )

    def find(self, username, claim_id=None):

        # If user provides a claim ID
        if claim_id:
            claim = self.get_claim(claim_id)

            # User can access only their own claim.
            # Admin can access any claim.
            if claim and (
                claim["owner"] == username
                or username == "admin"
            ):
                return claim

            return None

        # Find user's claims
        user_claims = [
            claim
            for claim in self.claims
            if claim["owner"] == username
        ]

        # If user has only one claim, return it automatically
        if len(user_claims) == 1:
            return user_claims[0]

        # If multiple claims exist, ask for claim ID
        return None

    def cid(self, text):
        match = re.search(
            r"\bCLM-\d+\b",
            text.upper()
        )

        return match.group(0) if match else None

    def answer(self, intent, username, text):

        # Extract claim ID if present
        claim_id = self.cid(text)

        # -----------------------------------------
        # GREETING
        # -----------------------------------------
        if intent == "greeting":
            return (
                "Hello! How can I help you with your claim today?",
                None
            )

        # -----------------------------------------
        # UNKNOWN MESSAGE
        # -----------------------------------------
        if intent == "unknown":
            return (
                "I can help you with claim status, "
                "required documents, eligibility, "
                "next steps, and payment status.",
                None
            )

        # -----------------------------------------
        # CLAIM DOCUMENTS
        # -----------------------------------------
        if intent == "claim_documents":

            documents = self.rules["documents"]

            answer = (
                "The standard claim documents are:\n"
                + "\n".join(
                    f"• {document}"
                    for document in documents
                )
            )

            return answer, None

        # -----------------------------------------
        # FIND CLAIM
        # -----------------------------------------
        claim = self.find(
            username,
            claim_id
        )

        # -----------------------------------------
        # CLAIM STATUS
        # -----------------------------------------
        if intent == "claim_status":

            if not claim:
                return (
                    "I could not identify an accessible claim. "
                    "Please provide your claim ID, for example CLM-1001.",
                    None
                )

            status = claim["status"]

            status_message = self.rules[
                "status_messages"
            ].get(
                status,
                "Your claim is currently being processed."
            )

            answer = (
                f"Claim {claim['claim_id']} is currently "
                f"**{status}**.\n"
                f"{status_message}"
            )

            return answer, claim["claim_id"]

        # -----------------------------------------
        # CLAIM NEXT STEPS
        # -----------------------------------------
        if intent == "claim_next_steps":

            if not claim:
                return (
                    "Please provide your claim ID so I can "
                    "check the next steps for your claim.",
                    None
                )

            return (
                self.rules["next_steps"],
                claim["claim_id"]
            )

        # -----------------------------------------
        # CLAIM PAYMENT
        # -----------------------------------------
        if intent == "claim_payment":

            if not claim:
                return (
                    "Please provide your claim ID so I can "
                    "check the payment status.",
                    None
                )

            answer = (
                f"Claim {claim['claim_id']} payment status: "
                f"**{claim['payment_status']}**."
            )

            return answer, claim["claim_id"]

        # -----------------------------------------
        # CLAIM ELIGIBILITY
        # -----------------------------------------
        if intent == "claim_eligibility":

            if not claim:
                return (
                    "Eligibility depends on your policy coverage "
                    "and claim details. Please provide your claim ID "
                    "so I can check the applicable claim.",
                    None
                )

            return (
                "Eligibility depends on the policy coverage "
                "and the details of your claim. Your claim "
                f"{claim['claim_id']} can be reviewed based "
                "on the applicable policy rules.",
                claim["claim_id"]
            )

        # -----------------------------------------
        # CLAIM HELP
        # -----------------------------------------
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
                claim["claim_id"] if claim else None
            )

        # -----------------------------------------
        # DEFAULT RESPONSE
        # -----------------------------------------
        return (
            "I can help you with claim status, "
            "required documents, eligibility, "
            "next steps, and payment status.",
            claim["claim_id"] if claim else None
        )