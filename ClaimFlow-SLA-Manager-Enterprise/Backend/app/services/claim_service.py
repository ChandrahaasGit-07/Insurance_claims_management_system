from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.constants import CLAIM_TYPES, ClaimStatus, DocumentType
from app.exceptions import access_denied, bad_request, conflict, not_found
from app.schemas.claim import ClaimCreateRequest, ClaimUpdateRequest, InformationResponseRequest
from app.services import json_db
from app.services.file_service import remove_file
from app.services.module2_integrations import (
    assign_lowest_workload_officer,
    create_notification,
    now_iso,
    record_history,
)
from app.services.validation_service import validate_claim
from app.services.email_service import EmailDeliveryError, build_claim_submitted_email, send_email
from app.services.sla_service import initialize_claim_sla, get_sla_view


def _claim_or_404(claim_id: str) -> dict:
    claim = json_db.find_by_id("claims", "claim_id", claim_id)
    if not claim:
        raise not_found("Claim")
    return claim


def _owned_claim(claim_id: str, claimant_id: str) -> dict:
    claim = _claim_or_404(claim_id)
    if claim.get("claimant_user_id") != claimant_id:
        raise access_denied("You can access only your own claims.")
    return claim


def _serialize(value):
    if isinstance(value, Decimal):
        return format(value, ".2f")
    if isinstance(value, date):
        return value.isoformat()
    return value


def _generate_claim_id() -> str:
    year = datetime.now(timezone.utc).year
    existing = json_db.read_all("claims")
    numbers = []
    prefix = f"CLM-{year}-"
    for claim in existing:
        claim_id = str(claim.get("claim_id", ""))
        if claim_id.startswith(prefix):
            try:
                numbers.append(int(claim_id.rsplit("-", 1)[1]))
            except ValueError:
                pass
    return f"{prefix}{max(numbers, default=0) + 1:04d}"


def create_draft(payload: ClaimCreateRequest, claimant: dict) -> dict:
    if payload.claim_type not in CLAIM_TYPES:
        raise bad_request("INVALID_CLAIM_TYPE", f"Supported claim types: {', '.join(sorted(CLAIM_TYPES))}.")
    if payload.treatment_date > date.today():
        raise bad_request("FUTURE_TREATMENT_DATE", "Treatment date cannot be in the future.")

    now = now_iso()
    values = {key: _serialize(value) for key, value in payload.model_dump().items()}
    record = {
        "claim_id": _generate_claim_id(),
        "claimant_user_id": claimant["user_id"],
        **values,
        "status": ClaimStatus.DRAFT.value,
        "assigned_officer_id": None,
        "remarks": None,
        "created_at": now,
        "submitted_at": None,
        "assigned_at": None,
        "reviewed_at": None,
        "updated_at": now,
    }
    return json_db.insert("claims", record)


def update_draft(claim_id: str, payload: ClaimUpdateRequest, claimant: dict) -> dict:
    claim = _owned_claim(claim_id, claimant["user_id"])
    if claim["status"] not in {ClaimStatus.DRAFT.value, ClaimStatus.NEEDS_INFORMATION.value}:
        raise conflict(
            "CLAIM_NOT_EDITABLE",
            "Claims can be edited only while they are DRAFT or NEEDS_INFORMATION.",
        )
    changes = {key: _serialize(value) for key, value in payload.model_dump(exclude_unset=True).items()}
    if "claim_type" in changes and changes["claim_type"] not in CLAIM_TYPES:
        raise bad_request("INVALID_CLAIM_TYPE", "The selected claim type is not supported.")
    if "treatment_date" in changes and date.fromisoformat(changes["treatment_date"]) > date.today():
        raise bad_request("FUTURE_TREATMENT_DATE", "Treatment date cannot be in the future.")
    changes["updated_at"] = now_iso()
    return json_db.update("claims", "claim_id", claim_id, changes)


def evaluate_and_attach_sla(claim: dict) -> dict:
    from app.services.sla_service import evaluate_claim_sla
    evaluated = evaluate_claim_sla(claim)
    return {**evaluated, "sla": get_sla_view(evaluated)}

def list_claims(claimant: dict, status: str | None = None) -> list[dict]:
    records = json_db.find_many(
        "claims",
        lambda claim: claim.get("claimant_user_id") == claimant["user_id"]
        and (status is None or claim.get("status") == status),
    )
    records = [evaluate_and_attach_sla(claim) for claim in records]
    return sorted(records, key=lambda claim: claim.get("updated_at", ""), reverse=True)


def get_detail(claim_id: str, claimant: dict) -> dict:
    claim = _owned_claim(claim_id, claimant["user_id"])
    documents = json_db.find_many("documents", lambda item: item.get("claim_id") == claim_id)
    history = json_db.find_many("claim_history", lambda item: item.get("claim_id") == claim_id)
    history.sort(key=lambda item: item.get("changed_at", ""))
    claim = evaluate_and_attach_sla(claim)
    validation = validate_claim(claim)
    return {**claim, "documents": documents, "history": history, "validation": validation}


def validate_owned_claim(claim_id: str, claimant: dict) -> dict:
    return validate_claim(_owned_claim(claim_id, claimant["user_id"]))


def submit_claim(claim_id: str, claimant: dict) -> dict:
    claim = _owned_claim(claim_id, claimant["user_id"])
    previous_status = claim["status"]
    if previous_status not in {ClaimStatus.DRAFT.value, ClaimStatus.NEEDS_INFORMATION.value}:
        raise conflict(
            "INVALID_STATUS_TRANSITION",
            "A claim can be submitted only from DRAFT or NEEDS_INFORMATION.",
        )

    result = validate_claim(claim)
    if not result["valid"]:
        raise bad_request("CLAIM_VALIDATION_FAILED", "Claim validation failed. Review the validation result.")

    submitted_at = now_iso()
    json_db.update("claims", "claim_id", claim_id, {
        "status": ClaimStatus.SUBMITTED.value,
        "submitted_at": submitted_at,
        "updated_at": submitted_at,
    })
    record_history(
        claim_id,
        claimant["user_id"],
        previous_status,
        ClaimStatus.SUBMITTED.value,
        "Claim submitted." if previous_status == ClaimStatus.DRAFT.value else "Claim updated and resubmitted after additional information was requested.",
    )

    # A NEEDS_INFORMATION claim already belongs to an officer. Keep that
    # assignment so the same officer can continue reviewing the corrected
    # claim; only a brand-new submission is assigned by workload.
    selected = None
    if previous_status == ClaimStatus.DRAFT.value:
        selected = assign_lowest_workload_officer(claim_id)
    elif claim.get("assigned_officer_id"):
        create_notification(
            claim["assigned_officer_id"],
            claim_id,
            f"Claim {claim_id} was updated and resubmitted by the claimant.",
        )

    refreshed = _claim_or_404(claim_id)
    refreshed = initialize_claim_sla(refreshed)

    # Claimant-facing email confirmation. The claim remains persisted even if
    # SMTP is temporarily unavailable; the response exposes the email status
    # so the caller can distinguish submission from email delivery.
    documents = json_db.find_many("documents", lambda item: item.get("claim_id") == claim_id)
    email_status = "NOT_CONFIGURED"
    email_message = "Email delivery is not configured."
    claimant_email = claimant.get("email")
    if claimant_email:
        subject, body = build_claim_submitted_email(
            refreshed, claimant, documents, is_resubmission=previous_status == ClaimStatus.NEEDS_INFORMATION.value
        )
        try:
            email_result = send_email(claimant_email, subject, body)
            email_status = email_result["status"]
            email_message = email_result["message"]
        except EmailDeliveryError as exc:
            email_status = "FAILED"
            email_message = str(exc)

    create_notification(claimant["user_id"], claim_id, f"Claim {claim_id} was submitted successfully.")
    assigned_officer_id = refreshed.get("assigned_officer_id")
    return {
        "claim_id": claim_id,
        "status": refreshed["status"],
        "assigned_officer_id": assigned_officer_id,
        "submitted_at": submitted_at,
        "email_status": email_status,
        "email_message": email_message,
        "message": (
            "Claim submitted and assigned."
            if selected
            else "Claim updated and resubmitted for review."
            if previous_status == ClaimStatus.NEEDS_INFORMATION.value
            else "Claim submitted. No active officer is currently available."
        ),
    }


def add_document_metadata(claim_id: str, claimant: dict, document_type: DocumentType, file_metadata: dict) -> dict:
    claim = _owned_claim(claim_id, claimant["user_id"])
    if claim["status"] not in {ClaimStatus.DRAFT.value, ClaimStatus.NEEDS_INFORMATION.value}:
        raise conflict("DOCUMENT_UPLOAD_NOT_ALLOWED", "Documents can be uploaded only in DRAFT or NEEDS_INFORMATION.")
    existing = json_db.find_many("documents", lambda d: d.get("claim_id") == claim_id)
    from app.config import settings
    if len(existing) >= settings.max_files_per_claim:
        remove_file(file_metadata["file_path"])
        raise bad_request("FILE_LIMIT_REACHED", f"A claim can contain at most {settings.max_files_per_claim} files.")

    record = {
        "document_id": f"DOC-{uuid4().hex[:12].upper()}",
        "claim_id": claim_id,
        "uploaded_by_user_id": claimant["user_id"],
        "document_type": document_type.value,
        **file_metadata,
        "uploaded_at": now_iso(),
    }
    return json_db.insert("documents", record)


def get_document(claim_id: str, document_id: str, claimant: dict) -> dict:
    _owned_claim(claim_id, claimant["user_id"])
    document = json_db.find_by_id("documents", "document_id", document_id)
    if not document or document.get("claim_id") != claim_id:
        raise not_found("Document")
    return document


def delete_document(claim_id: str, document_id: str, claimant: dict) -> None:
    claim = _owned_claim(claim_id, claimant["user_id"])
    if claim["status"] not in {ClaimStatus.DRAFT.value, ClaimStatus.NEEDS_INFORMATION.value}:
        raise conflict(
            "DOCUMENT_DELETE_NOT_ALLOWED",
            "Documents can be deleted only while the claim is DRAFT or NEEDS_INFORMATION.",
        )
    document = get_document(claim_id, document_id, claimant)
    remove_file(document["file_path"])
    json_db.delete("documents", "document_id", document_id)


def claim_history(claim_id: str, claimant: dict) -> list[dict]:
    _owned_claim(claim_id, claimant["user_id"])
    records = json_db.find_many("claim_history", lambda item: item.get("claim_id") == claim_id)
    return sorted(records, key=lambda item: item.get("changed_at", ""))


def respond_to_information(claim_id: str, payload: InformationResponseRequest, claimant: dict) -> dict:
    claim = _owned_claim(claim_id, claimant["user_id"])
    if claim["status"] != ClaimStatus.NEEDS_INFORMATION.value:
        raise conflict("INVALID_STATUS_TRANSITION", "Information can be provided only when status is NEEDS_INFORMATION.")
    now = now_iso()
    json_db.update("claims", "claim_id", claim_id, {
        "status": ClaimStatus.UNDER_REVIEW.value,
        "remarks": payload.message,
        "updated_at": now,
    })
    record_history(
        claim_id, claimant["user_id"], ClaimStatus.NEEDS_INFORMATION.value,
        ClaimStatus.UNDER_REVIEW.value, payload.message,
    )
    if claim.get("assigned_officer_id"):
        create_notification(
            claim["assigned_officer_id"], claim_id,
            f"Additional information was provided for claim {claim_id}.",
        )
    return {"claim_id": claim_id, "status": ClaimStatus.UNDER_REVIEW.value, "message": "Information submitted successfully."}
