from pydantic import BaseModel
from enum import Enum

class DocumentStatus(str, Enum):
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"

class DocumentResponse(BaseModel):
    id: str
    filename: str
    status: DocumentStatus
    page_count: int