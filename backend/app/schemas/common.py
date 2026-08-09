from typing import Generic, TypeVar, Optional, Dict, Any
from pydantic import BaseModel, Field

T = TypeVar("T")


class HealthResponse(BaseModel):
    """System health check status response."""
    status: str = Field(default="ok", example="ok")
    version: str = Field(default="1.0.0", example="1.0.0")
    timestamp: str = Field(..., example="2026-07-26T00:50:00Z")
    services: Dict[str, str] = Field(
        default_factory=lambda: {
            "superdocs": "connected (mock)",
            "mcp": "ready (mock)",
            "storage": "active"
        }
    )


class ApiResponse(BaseModel, Generic[T]):
    """Standardized API wrapper response."""
    success: bool = True
    message: str = "Operation completed successfully"
    data: Optional[T] = None
