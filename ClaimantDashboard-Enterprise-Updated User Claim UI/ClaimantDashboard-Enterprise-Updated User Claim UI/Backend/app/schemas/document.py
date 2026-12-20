from datetime import datetime
from pydantic import BaseModel

from app.constants import DocumentType


class DocumentResponse(BaseModel):
    document_id: str
    claim_id: str
    uploaded_by_user_id: str
    document_type: DocumentType
    original_file_name: str
    stored_file_name: str
    mime_type: str
    file_size: int
    uploaded_at: datetime
