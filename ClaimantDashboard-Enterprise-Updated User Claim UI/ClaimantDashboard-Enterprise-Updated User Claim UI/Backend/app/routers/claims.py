from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import FileResponse

from app.constants import ClaimStatus, DocumentType
from app.dependencies import get_current_claimant
from app.schemas.claim import (
    ClaimCreateRequest,
    ClaimDetailResponse,
    ClaimHistoryResponse,
    ClaimSubmissionResponse,
    ClaimSummaryResponse,
    ClaimUpdateRequest,
    ClaimValidationResponse,
    InformationResponseRequest,
    InformationResponseResult,
)
from app.schemas.common import MessageResponse
from app.schemas.document import DocumentResponse
from app.services import claim_service
from app.services.file_service import save_upload

router = APIRouter(prefix="/claims", tags=["Claimant Claims - Module 2"])
CurrentClaimant = Annotated[dict, Depends(get_current_claimant)]


@router.post("", response_model=ClaimDetailResponse, status_code=status.HTTP_201_CREATED)
def create_claim(payload: ClaimCreateRequest, claimant: CurrentClaimant):
    claim = claim_service.create_draft(payload, claimant)
    return {**claim, "documents": [], "history": [], "validation": claim_service.validate_owned_claim(claim["claim_id"], claimant)}


@router.patch("/{claim_id}", response_model=ClaimDetailResponse)
def update_claim(claim_id: str, payload: ClaimUpdateRequest, claimant: CurrentClaimant):
    claim_service.update_draft(claim_id, payload, claimant)
    return claim_service.get_detail(claim_id, claimant)


@router.get("", response_model=list[ClaimSummaryResponse])
def list_my_claims(
    claimant: CurrentClaimant,
    claim_status: ClaimStatus | None = Query(default=None, alias="status"),
):
    return claim_service.list_claims(claimant, claim_status.value if claim_status else None)


@router.get("/{claim_id}", response_model=ClaimDetailResponse)
def get_claim(claim_id: str, claimant: CurrentClaimant):
    return claim_service.get_detail(claim_id, claimant)


@router.post("/{claim_id}/documents", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    claim_id: str,
    claimant: CurrentClaimant,
    document_type: Annotated[DocumentType, Form()],
    file: Annotated[UploadFile, File()],
):
    # Check access/state before writing any bytes.
    claim_service.get_detail(claim_id, claimant)
    metadata = await save_upload(claim_id, file)
    return claim_service.add_document_metadata(claim_id, claimant, document_type, metadata)


@router.get("/{claim_id}/documents/{document_id}")
def download_document(claim_id: str, document_id: str, claimant: CurrentClaimant):
    document = claim_service.get_document(claim_id, document_id, claimant)
    return FileResponse(
        path=document["file_path"],
        media_type=document["mime_type"],
        filename=document["original_file_name"],
    )


@router.delete("/{claim_id}/documents/{document_id}", response_model=MessageResponse)
def delete_document(claim_id: str, document_id: str, claimant: CurrentClaimant):
    claim_service.delete_document(claim_id, document_id, claimant)
    return {"message": "Document deleted successfully."}


@router.post("/{claim_id}/validate", response_model=ClaimValidationResponse)
def validate_claim(claim_id: str, claimant: CurrentClaimant):
    return claim_service.validate_owned_claim(claim_id, claimant)


@router.post("/{claim_id}/submit", response_model=ClaimSubmissionResponse)
def submit_claim(claim_id: str, claimant: CurrentClaimant):
    return claim_service.submit_claim(claim_id, claimant)


@router.post("/{claim_id}/information-response", response_model=InformationResponseResult)
def submit_information_response(
    claim_id: str,
    payload: InformationResponseRequest,
    claimant: CurrentClaimant,
):
    return claim_service.respond_to_information(claim_id, payload, claimant)


@router.get("/{claim_id}/history", response_model=list[ClaimHistoryResponse])
def get_claim_history(claim_id: str, claimant: CurrentClaimant):
    return claim_service.claim_history(claim_id, claimant)
