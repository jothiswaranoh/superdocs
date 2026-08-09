from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class JobStatusData(BaseModel):
    """Job status schema returned by GET /api/jobs/{job_id}."""
    job_id: str = Field(..., description="Job identifier")
    status: str = Field(..., description="Current status: pending, processing, completed, failed")
    progress_percentage: int = Field(..., description="Progress from 0 to 100")
    message: str = Field(..., description="Current stage description")
    created_at: str = Field(..., description="Job creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")
    result: Optional[Dict[str, Any]] = Field(default=None, description="Job result output data")


class JobStatusResponse(BaseModel):
    """API wrapper for job status endpoint."""
    success: bool = True
    message: str = "Job status retrieved successfully"
    data: JobStatusData
