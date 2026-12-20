from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator

from app.constants import ClaimStatus, DocumentType
from app.schemas.common import ValidationCheck
from app.schemas.document import DocumentResponse


class ClaimCreateRequest(BaseModel):
    claim_type: str = Field(min_length=2, max_length=50)
    reason_for_claim: str = Field(min_length=5, max_length=500)
    hospital_name: str = Field(min_length=2, max_length=150)
    hospital_address: str = Field(min_length=5, max_length=300)
    pincode: str = Field(pattern=r"^[1-9][0-9]{5}$")
    treatment_date: date
    treatment_details: str = Field(min_length=5, max_length=1000)
    claimed_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)

    @field_validator("claim_type")
    @classmethod
    def normalize_claim_type(cls, value: str) -> str:
        return value.strip().upper()


class ClaimUpdateRequest(BaseModel):
    claim_type: str | None = Field(default=None, min_length=2, max_length=50)
    reason_for_claim: str | None = Field(default=None, min_length=5, max_length=500)
    hospital_name: str | None = Field(default=None, min_length=2, max_length=150)
    hospital_address: str | None = Field(default=None, min_length=5, max_length=300)
    pincode: str | None = Field(default=None, pattern=r"^[1-9][0-9]{5}$")
    treatment_date: date | None = None
    treatment_details: str | None = Field(default=None, min_length=5, max_length=1000)
    claimed_amount: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)

    @field_validator("claim_type")
    @classmethod
    def normalize_claim_type(cls, value: str | None) -> str | None:
        return value.strip().upper() if value else value


class ClaimSummaryResponse(BaseModel):
    claim_id: str
    claim_type: str
    hospital_name: str
    treatment_date: date
    claimed_amount: Decimal
    status: ClaimStatus
    assigned_officer_id: str | None = None
    submitted_at: datetime | None = None
    updated_at: datetime


class ClaimHistoryResponse(BaseModel):
    history_id: str
    claim_id: str
    updated_by_user_id: str
    status_from: ClaimStatus | None = None
    status_to: ClaimStatus
    remarks: str | None = None
    changed_at: datetime


class ClaimDetailResponse(BaseModel):
    claim_id: str
    claimant_user_id: str
    claim_type: str
    reason_for_claim: str
    hospital_name: str
    hospital_address: str
    pincode: str
    treatment_date: date
    treatment_details: str
    claimed_amount: Decimal
    status: ClaimStatus
    assigned_officer_id: str | None = None
    remarks: str | None = None
    created_at: datetime
    submitted_at: datetime | None = None
    assigned_at: datetime | None = None
    reviewed_at: datetime | None = None
    updated_at: datetime
    documents: list[DocumentResponse] = []
    history: list[ClaimHistoryResponse] = []
    validation: "ClaimValidationResponse | None" = None


class ClaimValidationResponse(BaseModel):
    claim_id: str
    valid: bool
    checks: list[ValidationCheck]
    missing_document_types: list[DocumentType] = []
    ready_for_submission: bool


class ClaimSubmissionResponse(BaseModel):
    claim_id: str
    status: ClaimStatus
    assigned_officer_id: str | None = None
    submitted_at: datetime
    message: str
    email_status: str | None = None
    email_message: str | None = None


class InformationResponseRequest(BaseModel):
    message: str = Field(min_length=3, max_length=1000)


class InformationResponseResult(BaseModel):
    claim_id: str
    status: ClaimStatus
    message: str


ClaimDetailResponse.model_rebuild()
