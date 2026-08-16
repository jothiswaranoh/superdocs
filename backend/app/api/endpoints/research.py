from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session
from loguru import logger

from app.core.database import get_db
from app.services.research_service import research_service
from app.schemas.research import (
    ResearchRunCreateRequest,
    ResearchRunResponse,
    ResearchRunStepResponse,
    ResearchRunListResponse,
    HumanReviewRequest,
)

router = APIRouter()


@router.post("/runs", response_model=ResearchRunResponse, status_code=201)
async def create_research_run(
    request: ResearchRunCreateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Create a new AI Research Analyst run and start LangGraph workflow execution in background.
    """
    try:
        run = research_service.create_run(db, question=request.question)
        background_tasks.add_task(research_service.run_workflow, run.id)
        
        # Load steps for initial response
        steps = [ResearchRunStepResponse.model_validate(s) for s in getattr(run, "steps", [])]
        res = ResearchRunResponse.model_validate(run)
        res.steps = steps
        return res
    except Exception as e:
        logger.error(f"Failed to create research run: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create research run: {str(e)}")


@router.get("/runs", response_model=ResearchRunListResponse)
def list_research_runs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """
    Get a paginated list of research runs.
    """
    skip = (page - 1) * page_size
    runs, total = research_service.list_runs(db, skip=skip, limit=page_size)

    items = []
    for r in runs:
        item = ResearchRunResponse.model_validate(r)
        # Sort steps by created_at or standard step order
        step_order = {"retrieve_evidence": 1, "analyze_evidence": 2, "generate_answer": 3, "validate_answer": 4}
        sorted_steps = sorted(
            [ResearchRunStepResponse.model_validate(s) for s in getattr(r, "steps", [])],
            key=lambda s: step_order.get(s.step_name, 99)
        )
        item.steps = sorted_steps
        items.append(item)

    return ResearchRunListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/runs/{run_id}", response_model=ResearchRunResponse)
def get_research_run(
    run_id: str,
    db: Session = Depends(get_db),
):
    """
    Get detailed information and step execution status for a specific research run.
    """
    run = research_service.get_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Research run '{run_id}' not found")

    item = ResearchRunResponse.model_validate(run)
    step_order = {"retrieve_evidence": 1, "analyze_evidence": 2, "generate_answer": 3, "validate_answer": 4}
    sorted_steps = sorted(
        [ResearchRunStepResponse.model_validate(s) for s in getattr(run, "steps", [])],
        key=lambda s: step_order.get(s.step_name, 99)
    )
    item.steps = sorted_steps
    return item


@router.post("/runs/{run_id}/cancel", response_model=ResearchRunResponse)
def cancel_research_run(
    run_id: str,
    db: Session = Depends(get_db),
):
    """
    Cancel an ongoing research run.
    """
    run = research_service.cancel_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Research run '{run_id}' not found")

    item = ResearchRunResponse.model_validate(run)
    step_order = {
        "retrieve_evidence": 1,
        "analyze_evidence": 2,
        "generate_answer": 3,
        "validate_answer": 4,
        "human_review": 5,
        "commit_result": 6,
    }
    sorted_steps = sorted(
        [ResearchRunStepResponse.model_validate(s) for s in getattr(run, "steps", [])],
        key=lambda s: step_order.get(s.step_name, 99)
    )
    item.steps = sorted_steps
    return item


@router.post("/runs/{run_id}/review", response_model=ResearchRunResponse)
def submit_human_review(
    run_id: str,
    request: HumanReviewRequest,
    db: Session = Depends(get_db),
):
    """
    Submit human review decision (approve/reject claims) and commit final research result.
    """
    run = research_service.submit_human_review(db, run_id, request)
    if not run:
        raise HTTPException(status_code=404, detail=f"Research run '{run_id}' not found")

    item = ResearchRunResponse.model_validate(run)
    step_order = {
        "retrieve_evidence": 1,
        "analyze_evidence": 2,
        "generate_answer": 3,
        "validate_answer": 4,
        "human_review": 5,
        "commit_result": 6,
    }
    sorted_steps = sorted(
        [ResearchRunStepResponse.model_validate(s) for s in getattr(run, "steps", [])],
        key=lambda s: step_order.get(s.step_name, 99)
    )
    item.steps = sorted_steps
    return item


@router.post("/runs/{run_id}/resume", response_model=ResearchRunResponse)
def resume_research_run(
    run_id: str,
    db: Session = Depends(get_db),
):
    """
    Manually trigger recovery and resume of an interrupted or recoverable research run.
    """
    run = research_service.resume_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Research run '{run_id}' not found")

    item = ResearchRunResponse.model_validate(run)
    step_order = {
        "retrieve_evidence": 1,
        "analyze_evidence": 2,
        "generate_answer": 3,
        "validate_answer": 4,
        "human_review": 5,
        "commit_result": 6,
    }
    sorted_steps = sorted(
        [ResearchRunStepResponse.model_validate(s) for s in getattr(run, "steps", [])],
        key=lambda s: step_order.get(s.step_name, 99)
    )
    item.steps = sorted_steps
    return item
