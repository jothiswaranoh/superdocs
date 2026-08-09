from typing import List, Optional
from pydantic import BaseModel, Field
from app.schemas.superdocs_ai import SuperdocsActionItem


class ProjectReport(BaseModel):
    """Schema for Executive Project Synthesis Report."""
    title: str = Field(default="Executive Project Synthesis Report", description="Project report title")
    markdown_content: str = Field(..., description="Full synthesized report in Markdown format")
    executive_summary: str = Field(..., description="2-3 paragraph executive summary of project")
    current_project_status: str = Field(..., description="Overall development status and state")
    key_themes: List[str] = Field(default_factory=list, description="Recurring technical/business themes")
    major_decisions: List[str] = Field(default_factory=list, description="Major project-level decisions")
    cross_document_action_items: List[SuperdocsActionItem] = Field(default_factory=list, description="Merged action items grouped by theme")
    risks: List[str] = Field(default_factory=list, description="High-level project risks")
    recommendations: List[str] = Field(default_factory=list, description="Strategic recommendations")
    next_milestones: List[str] = Field(default_factory=list, description="Target next milestones")
    superdocs_report_id: Optional[str] = Field(default=None, description="SuperDocs saved report ID e.g. sd-report-101")
    generated_at: str = Field(..., description="ISO timestamp of report generation")


class ProjectReportResponse(BaseModel):
    """Response wrapper for project report endpoints."""
    success: bool = True
    message: str = "Executive project report generated successfully and saved to SuperDocs"
    data: Optional[ProjectReport] = None
