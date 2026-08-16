from typing import List, Optional, Tuple, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from loguru import logger

from app.core.database import SessionLocal
from app.models.research_run import ResearchRun, ResearchRunStep
from app.agent.agent_graph import research_graph, ResearchState
from app.schemas.research import HumanReviewRequest


class ResearchService:
    """Service for managing research runs, checkpointing, recovery, and LangGraph workflow orchestration."""

    def create_run(self, db: Session, question: str) -> ResearchRun:
        """Create a new persistent research run record and initialize workflow steps."""
        run = ResearchRun(
            question=question,
            status="pending",
            current_step="pending",
            review_status="pending",
            recovery_count=0,
            completed_steps=[],
        )
        db.add(run)
        db.commit()
        db.refresh(run)

        # Pre-initialize steps for clear status display in UI
        step_names = [
            "retrieve_evidence",
            "analyze_evidence",
            "generate_answer",
            "validate_answer",
            "human_review",
            "commit_result",
        ]
        for name in step_names:
            step = ResearchRunStep(
                run_id=run.id,
                step_name=name,
                status="pending",
            )
            db.add(step)
        db.commit()

        return run

    def run_workflow(self, run_id: str, is_resume: bool = False) -> None:
        """
        Background runner that invokes the LangGraph state graph.
        Supports checkpoint restoration, node skipping, and concurrency locking.
        """
        db = SessionLocal()
        try:
            # Row-level locking to prevent concurrent worker execution
            run = (
                db.query(ResearchRun)
                .filter(ResearchRun.id == run_id)
                .with_for_update(skip_locked=True)
                .first()
            )

            if not run:
                logger.warning(f"Research run {run_id} is locked by another worker process or does not exist.")
                return

            if run.status == "cancelled":
                logger.info(f"Research run {run_id} was cancelled before start.")
                return

            now = datetime.utcnow()
            run.locked_at = now
            if is_resume:
                run.recovery_count = (run.recovery_count or 0) + 1
                run.status = "recovering"
            else:
                run.status = "running"
            db.commit()

            # Restore persisted state from checkpoint if available
            if run.workflow_state:
                logger.info(f"Restoring workflow state for run {run_id} from checkpoint (completed steps: {run.completed_steps})")
                initial_state: ResearchState = dict(run.workflow_state)
                initial_state["status"] = "running"
            else:
                initial_state: ResearchState = {
                    "run_id": run_id,
                    "question": run.question,
                    "retrieved_chunks": [],
                    "analysis": None,
                    "answer": None,
                    "citations": [],
                    "sources": [],
                    "status": "running",
                    "current_step": "pending",
                    "error": None,
                    "validation_result": None,
                    "retry_count": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                }

            # Invoke LangGraph state graph
            final_state = research_graph.invoke(initial_state)

            run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
            if not run:
                return

            run.locked_at = None
            if run.status != "cancelled":
                if final_state.get("status") == "failed":
                    run.status = "failed"
                    run.error = final_state.get("error", "Workflow execution failed.")
                elif final_state.get("status") == "awaiting_review":
                    run.status = "awaiting_review"
                    run.review_status = "awaiting_review"
                    run.current_step = "human_review"
                    ans = final_state.get("proposed_result") or final_state.get("answer")
                    if isinstance(ans, dict):
                        run.proposed_result = ans
                else:
                    run.status = "awaiting_review"
                    run.review_status = "awaiting_review"
                    run.current_step = "human_review"
                    ans = final_state.get("proposed_result") or final_state.get("answer")
                    if isinstance(ans, dict):
                        run.proposed_result = ans

                run.prompt_tokens = final_state.get("prompt_tokens", 0)
                run.completion_tokens = final_state.get("completion_tokens", 0)
                run.total_tokens = final_state.get("total_tokens", 0)
                db.commit()

            logger.info(f"Research run {run_id} finished workflow with status={run.status}")

        except Exception as e:
            logger.error(f"Error executing workflow for run {run_id}: {e}")
            run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
            if run and run.status != "cancelled":
                run.status = "failed"
                run.error = str(e)
                run.locked_at = None
                db.commit()
        finally:
            db.close()

    def resume_run(self, db: Session, run_id: str) -> Optional[ResearchRun]:
        """Manually trigger recovery and resume of an interrupted research run."""
        run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
        if not run:
            return None

        if run.status in ("completed", "cancelled", "approved", "rejected"):
            logger.info(f"Run {run_id} is in status {run.status} and cannot be resumed.")
            return run

        if run.status == "awaiting_review":
            logger.info(f"Run {run_id} is awaiting human review. No graph re-execution needed.")
            return run

        run.status = "recovering"
        run.current_step = "recovering"
        db.commit()
        db.refresh(run)

        # Trigger background execution with resume flag
        import threading
        thread = threading.Thread(target=self.run_workflow, args=(run_id, True))
        thread.daemon = True
        thread.start()

        return run

    def recover_interrupted_runs(self, db: Session) -> int:
        """Scan DB for runs interrupted in 'running' or 'recovering' status and resume them."""
        interrupted_runs = (
            db.query(ResearchRun)
            .filter(ResearchRun.status.in_(["running", "recovering"]))
            .all()
        )

        if not interrupted_runs:
            return 0

        logger.info(f"Found {len(interrupted_runs)} interrupted research run(s). Triggering auto-recovery...")
        count = 0
        for run in interrupted_runs:
            import threading
            thread = threading.Thread(target=self.run_workflow, args=(run.id, True))
            thread.daemon = True
            thread.start()
            count += 1

        return count

    def submit_human_review(
        self, db: Session, run_id: str, review_request: HumanReviewRequest
    ) -> Optional[ResearchRun]:
        """Process human review decision and commit approved research result (idempotent)."""
        run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
        if not run:
            return None

        now = datetime.utcnow()
        decision = review_request.decision
        proposed = run.proposed_result or (run.workflow_state or {}).get("proposed_result") or (run.workflow_state or {}).get("answer") or {}
        if not isinstance(proposed, dict):
            proposed = {}

        if decision == "rejected":
            run.status = "rejected"
            run.review_status = "rejected"
            run.current_step = "commit_result"
            run.review_decisions = review_request.model_dump()
            run.reviewed_at = now
            run.reviewer_notes = review_request.reviewer_notes
            run.result = None

            self._record_step(
                db,
                run_id,
                "human_review",
                "completed",
                output_summary="Human reviewer rejected the proposed result.",
            )
            self._record_step(
                db,
                run_id,
                "commit_result",
                "failed",
                error="Result rejected by human reviewer.",
            )
            db.commit()
            db.refresh(run)
            return run

        # Decision is "approved" or "partially_approved"
        proposed_claims = proposed.get("claims", [])
        proposed_sources = proposed.get("sources", [])
        answer_text = proposed.get("answer", "")
        is_sufficient = proposed.get("is_sufficient_evidence", True)

        review_map = {r.claim_index: r.status for r in review_request.claim_reviews}

        approved_claims = []
        approved_chunk_ids = set()

        for idx, claim in enumerate(proposed_claims):
            claim_status = review_map.get(idx, "approved")
            if claim_status == "approved":
                approved_claims.append(claim)
                for cid in claim.get("source_chunk_ids", []):
                    approved_chunk_ids.add(cid)

        approved_sources = [
            src for src in proposed_sources if src.get("chunk_id") in approved_chunk_ids
        ]

        committed_result = {
            "answer": answer_text,
            "claims": approved_claims,
            "sources": approved_sources,
            "is_sufficient_evidence": is_sufficient,
        }

        run.result = committed_result
        run.status = "completed"
        run.review_status = decision
        run.current_step = "completed"
        run.review_decisions = review_request.model_dump()
        run.reviewed_at = now
        run.reviewer_notes = review_request.reviewer_notes

        self._record_step(
            db,
            run_id,
            "human_review",
            "completed",
            output_summary=f"Human review completed ({decision}).",
        )
        self._record_step(
            db,
            run_id,
            "commit_result",
            "completed",
            output_summary=f"Committed result with {len(approved_claims)} approved claim(s) and {len(approved_sources)} verified source(s).",
        )

        db.commit()
        db.refresh(run)
        logger.info(f"Human review committed for run {run_id} (status={decision})")
        return run

    def _record_step(
        self,
        db: Session,
        run_id: str,
        step_name: str,
        status: str,
        output_summary: Optional[str] = None,
        error: Optional[str] = None,
    ) -> None:
        now = datetime.utcnow()
        step = (
            db.query(ResearchRunStep)
            .filter(ResearchRunStep.run_id == run_id, ResearchRunStep.step_name == step_name)
            .first()
        )
        if not step:
            step = ResearchRunStep(
                run_id=run_id,
                step_name=step_name,
                status=status,
                output_summary=output_summary,
                error=error,
                started_at=now,
                completed_at=now if status in ("completed", "failed") else None,
            )
            db.add(step)
        else:
            step.status = status
            if output_summary is not None:
                step.output_summary = output_summary
            if error is not None:
                step.error = error
            if status in ("completed", "failed"):
                step.completed_at = now
        db.commit()

    def get_run(self, db: Session, run_id: str) -> Optional[ResearchRun]:
        """Fetch a research run with its steps."""
        return db.query(ResearchRun).filter(ResearchRun.id == run_id).first()

    def list_runs(self, db: Session, skip: int = 0, limit: int = 20) -> Tuple[List[ResearchRun], int]:
        """Fetch a paginated list of research runs."""
        total = db.query(ResearchRun).count()
        runs = (
            db.query(ResearchRun)
            .order_by(ResearchRun.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return runs, total

    def cancel_run(self, db: Session, run_id: str) -> Optional[ResearchRun]:
        """Cancel an in-progress research run."""
        run = db.query(ResearchRun).filter(ResearchRun.id == run_id).first()
        if not run:
            return None

        if run.status in ("completed", "failed", "cancelled", "approved", "rejected"):
            return run

        run.status = "cancelled"
        run.current_step = "cancelled"
        db.commit()
        db.refresh(run)
        logger.info(f"Cancelled research run {run_id}")
        return run


# Singleton instance
research_service = ResearchService()
