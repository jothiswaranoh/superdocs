from fastapi import APIRouter
from app.schemas.common import HealthResponse
from app.utils.helpers import current_iso_timestamp

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["System"])
async def get_health():
    """Health check endpoint returning system status and services state."""
    return HealthResponse(
        status="ok",
        version="1.0.0",
        timestamp=current_iso_timestamp(),
        services={
            "superdocs": "connected",
            "mcp": "ready",
            "storage": "active"
        }
    )
