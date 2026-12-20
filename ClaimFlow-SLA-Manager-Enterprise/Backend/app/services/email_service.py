"""Email delivery service for ClaimFlow.

Uses Python's standard SMTP library so the project does not need an external
email SDK. SMTP settings are supplied through environment variables.
"""
from email.message import EmailMessage
import smtplib
import ssl

from app.config import settings


class EmailDeliveryError(RuntimeError):
    """Raised when an email cannot be delivered."""


def _configured() -> bool:
    return bool(settings.email_enabled and settings.smtp_host and settings.email_from)


def send_email(to_email: str, subject: str, body: str) -> dict:
    """Send a plain-text email through the configured SMTP server.

    Returns delivery metadata. If email delivery is disabled, no external
    connection is attempted; this keeps local development safe until SMTP
    credentials are configured.
    """
    if not to_email:
        raise EmailDeliveryError("Claimant email address is missing.")

    if not _configured():
        return {
            "sent": False,
            "status": "NOT_CONFIGURED",
            "message": "Email delivery is not configured. Set EMAIL_ENABLED and SMTP settings in .env.",
        }

    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = to_email
    message["Subject"] = subject
    message.set_content(body)

    try:
        if settings.smtp_use_ssl:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, context=context, timeout=settings.smtp_timeout_seconds) as server:
                if settings.smtp_username:
                    server.login(settings.smtp_username, settings.smtp_password or "")
                server.send_message(message)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=settings.smtp_timeout_seconds) as server:
                server.ehlo()
                if settings.smtp_use_starttls:
                    context = ssl.create_default_context()
                    server.starttls(context=context)
                    server.ehlo()
                if settings.smtp_username:
                    server.login(settings.smtp_username, settings.smtp_password or "")
                server.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        raise EmailDeliveryError(f"Unable to send email: {exc}") from exc

    return {"sent": True, "status": "SENT", "message": "Email sent successfully."}


def build_information_request_email(claim: dict, claimant: dict, reason: str) -> tuple[str, str]:
    """Build the claimant-facing email for a document/information mismatch."""
    subject = "Document Mismatch, required some more information"
    claimant_name = (claimant.get("full_name") or "Sir / Mam").strip()
    greeting_name = claimant_name if claimant_name else "Sir / Mam"

    body = f"""Hi {greeting_name},

We are reviewing your insurance claim and need some additional information because a mismatch or missing information was identified during document verification.

Claim Details
-------------
Claim ID: {claim.get('claim_id', 'N/A')}
Claim Type: {claim.get('claim_type', 'N/A')}
Hospital: {claim.get('hospital_name', 'N/A')}
Treatment Date: {claim.get('treatment_date', 'N/A')}
Claim Amount: {claim.get('claimed_amount', 'N/A')}

Reason for this email
---------------------
{reason.strip()}

Please provide the correct documents or the missing information mentioned above so that our Claims Officer can continue reviewing your claim.

You can update the claim and upload the required documents through the ClaimFlow application.

Thank you,
ClaimFlow Claims Team
"""
    return subject, body

def _claim_document_lines(claim: dict, documents: list[dict] | None = None) -> str:
    documents = documents or []
    if not documents:
        return "No documents were recorded for this claim."
    lines = []
    for index, document in enumerate(documents, 1):
        document_type = document.get("document_type") or "DOCUMENT"
        file_name = document.get("original_file_name") or document.get("stored_file_name") or "Uploaded document"
        lines.append(f"{index}. {document_type.replace('_', ' ').title()} - {file_name}")
    return "\n".join(lines)


def build_claim_submitted_email(
    claim: dict,
    claimant: dict,
    documents: list[dict] | None = None,
    is_resubmission: bool = False,
) -> tuple[str, str]:
    """Build the claimant email confirming successful claim submission."""
    name = (claimant.get("full_name") or "Sir / Mam").strip() or "Sir / Mam"
    subject = (
        f"Claim Updated and Resubmitted Successfully - {claim.get('claim_id', 'Claim')}"
        if is_resubmission
        else f"Claim Submitted Successfully - {claim.get('claim_id', 'Claim')}"
    )
    opening = (
        "Your corrected claim has been updated and resubmitted successfully. "
        if is_resubmission
        else "Your claim has been submitted successfully. "
    )
    body = f"""Hi {name},

{opening}Our Claims Team will review it and provide an update within 1 week.

Claim Details
-------------
Claim ID: {claim.get('claim_id', 'N/A')}
Claim Type: {claim.get('claim_type', 'N/A')}
Hospital: {claim.get('hospital_name', 'N/A')}
Hospital Address: {claim.get('hospital_address', 'N/A')}
Treatment Date: {claim.get('treatment_date', 'N/A')}
Claim Amount: {claim.get('claimed_amount', 'N/A')}
Reason for Claim: {claim.get('reason_for_claim', 'N/A')}
Treatment Details: {claim.get('treatment_details', 'N/A')}
Status: {claim.get('status', 'SUBMITTED')}

Documents Submitted
--------------------
{_claim_document_lines(claim, documents)}

Please keep this email for your records. You can use Claim ID {claim.get('claim_id', 'N/A')} for future communication regarding your claim.

Thank you,
ClaimFlow Claims Team
"""
    return subject, body


def build_claim_decision_email(
    claim: dict,
    claimant: dict,
    decision: str,
    reason: str | None = None,
) -> tuple[str, str]:
    """Build the claimant email for an APPROVED or REJECTED claim."""
    name = (claimant.get("full_name") or "Sir / Mam").strip() or "Sir / Mam"
    normalized = decision.upper()
    if normalized == "APPROVED":
        subject = f"Claim Accepted - {claim.get('claim_id', 'Claim')}"
        message = "We are pleased to inform you that your claim has been accepted after review."
        next_step = "Please keep this email for your records. Our team will contact you if any further action is required."
    else:
        subject = f"Claim Rejected - {claim.get('claim_id', 'Claim')}"
        message = "We regret to inform you that your claim has been rejected after review."
        next_step = "If you believe this decision requires clarification, please contact the ClaimFlow Claims Team with your Claim ID."

    reason_block = reason.strip() if reason and reason.strip() else "No additional remarks were provided."
    body = f"""Hi {name},

{message}

Claim Details
-------------
Claim ID: {claim.get('claim_id', 'N/A')}
Claim Type: {claim.get('claim_type', 'N/A')}
Hospital: {claim.get('hospital_name', 'N/A')}
Treatment Date: {claim.get('treatment_date', 'N/A')}
Claim Amount: {claim.get('claimed_amount', 'N/A')}
Status: {normalized}

Claims Officer Remarks
----------------------
{reason_block}

{next_step}

Thank you,
ClaimFlow Claims Team
"""
    return subject, body

