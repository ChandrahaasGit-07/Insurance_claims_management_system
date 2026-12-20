from enum import Enum


class UserRole(str, Enum):
    CLAIMANT = "CLAIMANT"
    CLAIMS_OFFICER = "CLAIMS_OFFICER"
    ADMIN = "ADMIN"
    CLAIM_MANAGER = "CLAIM_MANAGER"


class ClaimStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    NEEDS_INFORMATION = "NEEDS_INFORMATION"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class DocumentType(str, Enum):
    HOSPITAL_BILL = "HOSPITAL_BILL"
    DISCHARGE_SUMMARY = "DISCHARGE_SUMMARY"
    MEDICAL_REPORT = "MEDICAL_REPORT"
    PRESCRIPTION = "PRESCRIPTION"
    PAYMENT_RECEIPT = "PAYMENT_RECEIPT"
    OTHER = "OTHER"


class NotificationType(str, Enum):
    IN_APP = "IN_APP"
    EMAIL = "EMAIL"


ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
ALLOWED_MIME_TYPES = {"application/pdf", "image/jpeg", "image/png"}

REQUIRED_DOCUMENTS_BY_CLAIM_TYPE = {
    "HOSPITALIZATION": {
        DocumentType.HOSPITAL_BILL.value,
        DocumentType.DISCHARGE_SUMMARY.value,
        DocumentType.MEDICAL_REPORT.value,
    },
    "OUTPATIENT": {
        DocumentType.HOSPITAL_BILL.value,
        DocumentType.PRESCRIPTION.value,
        DocumentType.PAYMENT_RECEIPT.value,
    },
    "ACCIDENT": {
        DocumentType.HOSPITAL_BILL.value,
        DocumentType.MEDICAL_REPORT.value,
    },
}

CLAIM_TYPES = set(REQUIRED_DOCUMENTS_BY_CLAIM_TYPE)
FINAL_STATUSES = {ClaimStatus.APPROVED.value, ClaimStatus.REJECTED.value}
ACTIVE_OFFICER_WORKLOAD_STATUSES = {
    ClaimStatus.SUBMITTED.value,
    ClaimStatus.UNDER_REVIEW.value,
    ClaimStatus.NEEDS_INFORMATION.value,
}
