from datetime import date
from decimal import Decimal, InvalidOperation

from app.constants import CLAIM_TYPES, REQUIRED_DOCUMENTS_BY_CLAIM_TYPE, ClaimStatus
from app.schemas.common import ValidationCheck
from app.repositories import postgres_repository as db


def validate_claim(claim: dict) -> dict:
    checks: list[ValidationCheck] = []

    required_values = [
        claim.get("claim_type"), claim.get("reason_for_claim"), claim.get("hospital_name"),
        claim.get("hospital_address"), claim.get("pincode"), claim.get("treatment_date"),
        claim.get("treatment_details"), claim.get("claimed_amount"),
    ]
    fields_ok = all(value not in (None, "") for value in required_values)
    checks.append(ValidationCheck(
        name="REQUIRED_FIELDS", passed=fields_ok,
        message="Basic claim information is complete." if fields_ok else "Required claim information is missing.",
    ))

    claim_type_ok = claim.get("claim_type") in CLAIM_TYPES
    checks.append(ValidationCheck(
        name="CLAIM_TYPE", passed=claim_type_ok,
        message="Claim type is supported." if claim_type_ok else "Unsupported claim type.",
    ))

    try:
        treatment_date = date.fromisoformat(claim.get("treatment_date", ""))
        date_ok = treatment_date <= date.today()
    except ValueError:
        date_ok = False
    checks.append(ValidationCheck(
        name="TREATMENT_DATE", passed=date_ok,
        message="Treatment date is valid." if date_ok else "Treatment date is invalid or in the future.",
    ))

    try:
        amount_ok = Decimal(str(claim.get("claimed_amount"))) > 0
    except (InvalidOperation, TypeError):
        amount_ok = False
    checks.append(ValidationCheck(
        name="CLAIM_AMOUNT", passed=amount_ok,
        message="Claim amount is valid." if amount_ok else "Claim amount must be greater than zero.",
    ))

    documents = db.find_many("documents", lambda d: d.get("claim_id") == claim["claim_id"])
    uploaded_types = {document.get("document_type") for document in documents}
    required_types = REQUIRED_DOCUMENTS_BY_CLAIM_TYPE.get(claim.get("claim_type"), set())
    missing = sorted(required_types - uploaded_types)
    documents_ok = not missing
    checks.append(ValidationCheck(
        name="REQUIRED_DOCUMENTS", passed=documents_ok,
        message="Required documents are present." if documents_ok else f"Missing documents: {', '.join(missing)}",
    ))

    duplicate = _find_duplicate(claim)
    checks.append(ValidationCheck(
        name="DUPLICATE_CHECK", passed=not duplicate,
        message="No duplicate claim was found." if not duplicate else f"Possible duplicate: {duplicate['claim_id']}",
    ))

    valid = all(check.passed for check in checks if check.blocking)
    return {
        "claim_id": claim["claim_id"],
        "valid": valid,
        "checks": [check.model_dump() for check in checks],
        "missing_document_types": missing,
        "ready_for_submission": valid and claim.get("status") == ClaimStatus.DRAFT.value,
    }


def _find_duplicate(current: dict) -> dict | None:
    for claim in db.read_all("claims"):
        if claim.get("claim_id") == current.get("claim_id"):
            continue
        if claim.get("status") == ClaimStatus.REJECTED.value:
            continue
        same = (
            claim.get("claimant_user_id") == current.get("claimant_user_id")
            and str(claim.get("hospital_name", "")).strip().casefold()
                == str(current.get("hospital_name", "")).strip().casefold()
            and claim.get("treatment_date") == current.get("treatment_date")
            and str(claim.get("claimed_amount")) == str(current.get("claimed_amount"))
        )
        if same:
            return claim
    return None
