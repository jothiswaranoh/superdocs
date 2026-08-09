from fastapi import APIRouter, Path
from loguru import logger
from app.schemas.jobs import JobStatusResponse, JobStatusData
from app.utils.helpers import current_iso_timestamp

router = APIRouter()


@router.get("/jobs/{job_id}", response_model=JobStatusResponse, tags=["Jobs"])
async def get_job_status(
    job_id: str = Path(..., description="The unique processing job ID")
):
    """
    GET /api/jobs/{job_id}
    Retrieve the status and progress of an asynchronous processing job.
    """
    logger.info(f"Querying status for job_id: {job_id}")

    # Generate mock status based on job_id string hash or default to completed/processing
    is_completed = "complete" in job_id.lower() or len(job_id) % 2 == 0

    status = "completed" if is_completed else "processing"
    percentage = 100 if is_completed else 65
    message = "Indexing completed successfully via SuperDocs pipeline" if is_completed else "Extracting semantic entities and generating embeddings..."

    job_data = JobStatusData(
        job_id=job_id,
        status=status,
        progress_percentage=percentage,
        message=message,
        created_at=current_iso_timestamp(),
        updated_at=current_iso_timestamp(),
        result={
            "documents_indexed": 1,
            "chunks_created": 24,
            "entities_found": ["SuperDocs", "FastAPI", "React"],
            "mcp_tools_used": ["doc_summarize"]
        } if is_completed else None
    )

    return JobStatusResponse(
        success=True,
        message=f"Job {job_id} details retrieved",
        data=job_data
    )
