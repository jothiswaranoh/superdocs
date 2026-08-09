from typing import List, Optional
from pydantic import BaseModel, Field


class UploadJobData(BaseModel):
    """File upload metadata response model."""
    job_id: str = Field(..., description="Unique job ID assigned to file processing")
    filename: str = Field(..., description="Uploaded file name")
    file_size_bytes: int = Field(..., description="Uploaded file size in bytes")
    content_type: str = Field(..., description="MIME content type")
    status: str = Field(default="processing", description="Initial processing status")
    uploaded_at: str = Field(..., description="Timestamp of upload completion")


class UploadResponse(BaseModel):
    """Response returned upon POST /api/upload."""
    success: bool = True
    message: str = "File uploaded successfully and enqueued for AI indexing"
    data: UploadJobData
