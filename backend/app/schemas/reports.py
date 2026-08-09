from typing import List, Optional
from pydantic import BaseModel, Field


class ReportItem(BaseModel):
    """Schema representing an AI-generated report stored in the Reports Library."""
    id: str = Field(..., description="Unique report ID (e.g. rep-101)")
    title: str = Field(..., description="Report title")
    report_type: str = Field(default="Project Report", description="Type: Project Report, AI Agent Report, Executive Summary, Research Report, Risk Report, Performance Report")
    markdown_content: str = Field(..., description="Full generated report in Markdown format")
    generated_by: str = Field(..., description="User email or name who generated report")
    user_id: str = Field(..., description="Owner user ID")
    generated_at: str = Field(..., description="ISO timestamp")
    document_count: int = Field(default=1, description="Number of analyzed documents")
    status: str = Field(default="Ready", description="Status: Ready, Generating, Archived")


class ReportListResponse(BaseModel):
    """Response wrapper for list of reports."""
    success: bool = True
    total_count: int = 0
    data: List[ReportItem] = Field(default_factory=list)


class ReportSaveRequest(BaseModel):
    """Payload to manually save or record a report into Reports Library."""
    title: str
    report_type: str = "Project Report"
    markdown_content: str
    document_count: int = 1
