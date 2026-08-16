import uuid
import json
import threading
from typing import Dict, Any, List, Optional
from datetime import datetime
from loguru import logger

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.research_run import ResearchRun, ResearchRunStep
from app.models.mcp_audit import MCPAuditLog
from app.services.research_service import research_service
from app.services.superdocs_service import superdocs_service
from app.services.storage_service import storage_service
from app.services.text_extractor import text_extractor
from app.services.retrieval_service import retrieval_service
from app.schemas.research import HumanReviewRequest, ClaimReview


class SuperDocsMCPServer:
    """
    Real SuperDocs Model Context Protocol (MCP) Server.
    Implements standard MCP tool registration (tools/list), dynamic protocol execution (tools/call),
    audit trail logging, and complete programmatic control of AI Research Analyst runs.
    """

    def __init__(self):
        self.server_name = "SuperDocs-MCP-Server"
        self.version = "1.0.0"
        self.is_running = True
        logger.info(f"[SuperDocs MCP Server] Server initialized ({self.server_name} v{self.version})")

    def _record_audit(
        self,
        tool_name: str,
        run_id: Optional[str] = None,
        actor: str = "machine",
        input_summary: Optional[str] = None,
        output_summary: Optional[str] = None,
        status: str = "success",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Persist machine operation audit record to mcp_audit_logs table."""
        db = SessionLocal()
        try:
            audit = MCPAuditLog(
                run_id=run_id,
                tool_name=tool_name,
                actor=actor or "machine",
                input_summary=input_summary,
                output_summary=output_summary,
                status=status,
                metadata_=metadata,
            )
            db.add(audit)
            db.commit()
        except Exception as e:
            logger.error(f"[MCP Audit] Failed to record audit log: {e}")
        finally:
            db.close()

    def list_tools(self) -> List[Dict[str, Any]]:
        """
        MCP Protocol Endpoint: tools/list
        Returns tool manifest definitions registered on the SuperDocs MCP Server.
        """
        logger.info("[SuperDocs MCP Server] Handling protocol request: tools/list")
        return [
            {
                "name": "create_research_run",
                "description": "Start a grounded research run over indexed SuperDocs documents. Returns a run_id for monitoring.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "question": {"type": "string", "description": "The research question to analyze"}
                    },
                    "required": ["question"]
                }
            },
            {
                "name": "get_research_run",
                "description": "Get status, current step, checkpoints, and findings for a specific research run.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique research run ID"}
                    },
                    "required": ["run_id"]
                }
            },
            {
                "name": "get_research_steps",
                "description": "List execution history and status of workflow steps for a research run.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique research run ID"}
                    },
                    "required": ["run_id"]
                }
            },
            {
                "name": "get_review_items",
                "description": "List factual findings and supporting document evidence awaiting review in the approval gate.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique research run ID"}
                    },
                    "required": ["run_id"]
                }
            },
            {
                "name": "approve_review_item",
                "description": "Explicitly approve one proposed finding after reviewing its evidence.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique research run ID"},
                        "review_item_id": {"type": "string", "description": "Target review item ID (e.g. claim-0)"},
                        "reviewer": {"type": "string", "description": "Machine or user identifier"},
                        "notes": {"type": "string", "description": "Optional notes or rationale"}
                    },
                    "required": ["run_id", "review_item_id"]
                }
            },
            {
                "name": "reject_review_item",
                "description": "Explicitly reject one proposed finding with a reason.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique research run ID"},
                        "review_item_id": {"type": "string", "description": "Target review item ID (e.g. claim-0)"},
                        "reviewer": {"type": "string", "description": "Machine or user identifier"},
                        "reason": {"type": "string", "description": "Reason for rejecting this claim"}
                    },
                    "required": ["run_id", "review_item_id"]
                }
            },
            {
                "name": "commit_research_run",
                "description": "Commit approved findings after all required review decisions are complete.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique research run ID"}
                    },
                    "required": ["run_id"]
                }
            },
            {
                "name": "cancel_research_run",
                "description": "Cancel an in-progress research run and preserve existing checkpoints.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique research run ID"}
                    },
                    "required": ["run_id"]
                }
            },
            {
                "name": "resume_research_run",
                "description": "Resume an interrupted research run from its latest persisted checkpoint.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique research run ID"}
                    },
                    "required": ["run_id"]
                }
            },
            {
                "name": "list_documents",
                "description": "Lists all documents stored and indexed in the SuperDocs knowledge repository.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "category": {"type": "string", "description": "Optional category filter"}
                    }
                }
            },
            {
                "name": "get_document",
                "description": "Reads full content and metadata for a specific document ID.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "doc_id": {"type": "string", "description": "Unique document ID"}
                    },
                    "required": ["doc_id"]
                }
            },
            {
                "name": "search_documents",
                "description": "Performs semantic vector search across document chunks.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"},
                        "limit": {"type": "integer", "default": 5}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "list_conflicts",
                "description": "Lists detected document conflicts and contradictions across repository documents.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "string", "description": "Optional status filter (open, under_review, resolved, unresolved)"},
                        "severity": {"type": "string", "description": "Optional severity filter (low, medium, high)"}
                    }
                }
            },
            {
                "name": "get_conflict",
                "description": "Get detailed conflict information including conflicting facts and document source snippets.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "conflict_id": {"type": "string", "description": "Unique conflict ID"}
                    },
                    "required": ["conflict_id"]
                }
            },
            {
                "name": "resolve_conflict",
                "description": "Explicitly resolve a document conflict by selecting the authoritative accepted fact ID.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "conflict_id": {"type": "string", "description": "Unique conflict ID"},
                        "accepted_fact_id": {"type": "string", "description": "Fact ID accepted as authoritative"},
                        "reviewer": {"type": "string", "description": "Machine or user identifier"},
                        "notes": {"type": "string", "description": "Resolution rationale or notes"}
                    },
                    "required": ["conflict_id", "accepted_fact_id"]
                }
            },
            {
                "name": "mark_conflict_unresolved",
                "description": "Explicitly mark a conflict as unresolved when authoritative determination is impossible.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "conflict_id": {"type": "string", "description": "Unique conflict ID"},
                        "reviewer": {"type": "string", "description": "Machine or user identifier"},
                        "notes": {"type": "string", "description": "Notes for marking unresolved"}
                    },
                    "required": ["conflict_id"]
                }
            },
            {
                "name": "list_rule_sets",
                "description": "Lists all configurable compliance rule sets in the repository.",
                "inputSchema": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "get_rule_set",
                "description": "Reads details and configured rules for a compliance rule set.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "rule_set_id": {"type": "string", "description": "Unique rule set ID"}
                    },
                    "required": ["rule_set_id"]
                }
            },
            {
                "name": "start_compliance_run",
                "description": "Launches a new data-driven compliance evaluation run over indexed repository evidence.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "rule_set_id": {"type": "string", "description": "Target compliance rule set ID"},
                        "research_run_id": {"type": "string", "description": "Optional research run ID link"}
                    },
                    "required": ["rule_set_id"]
                }
            },
            {
                "name": "get_compliance_run",
                "description": "Gets status, completed rules, and findings count for a compliance run.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique compliance run ID"}
                    },
                    "required": ["run_id"]
                }
            },
            {
                "name": "get_compliance_findings",
                "description": "Gets evaluated compliance findings with exact document source provenance.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique compliance run ID"}
                    },
                    "required": ["run_id"]
                }
            },
            {
                "name": "approve_compliance_finding",
                "description": "Approve an individual compliance finding during human/machine review gate.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "finding_id": {"type": "string", "description": "Unique finding ID"},
                        "notes": {"type": "string", "description": "Reviewer notes"}
                    },
                    "required": ["finding_id"]
                }
            },
            {
                "name": "reject_compliance_finding",
                "description": "Reject an individual compliance finding during human/machine review gate.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "finding_id": {"type": "string", "description": "Unique finding ID"},
                        "notes": {"type": "string", "description": "Reviewer notes"}
                    },
                    "required": ["finding_id"]
                }
            },
            {
                "name": "commit_compliance_run",
                "description": "Commit approved findings of a compliance run after review completion.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "run_id": {"type": "string", "description": "Unique compliance run ID"}
                    },
                    "required": ["run_id"]
                }
            },
            {
                "name": "create_fat_project",
                "description": "Create a new Factory Acceptance Test (FAT) & Commissioning project.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Project name"},
                        "description": {"type": "string", "description": "Project description"},
                        "equipment_document_id": {"type": "string", "description": "Equipment specification document ID"},
                        "requirements_document_id": {"type": "string", "description": "Customer requirements document ID"}
                    },
                    "required": ["name"]
                }
            },
            {
                "name": "get_fat_project",
                "description": "Reads FAT project status, requirements count, and test steps count.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Unique FAT project ID"}
                    },
                    "required": ["project_id"]
                }
            },
            {
                "name": "generate_fat_protocol",
                "description": "Extracts customer requirements and generates grounded FAT test steps with dynamic traceability.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Unique FAT project ID"}
                    },
                    "required": ["project_id"]
                }
            },
            {
                "name": "get_fat_requirements",
                "description": "Lists extracted customer requirements and traceability status for a FAT project.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Unique FAT project ID"}
                    },
                    "required": ["project_id"]
                }
            },
            {
                "name": "get_fat_test_steps",
                "description": "Lists generated FAT test steps with procedures, acceptance criteria, and execution results.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Unique FAT project ID"}
                    },
                    "required": ["project_id"]
                }
            },
            {
                "name": "approve_fat_protocol",
                "description": "Approve generated FAT protocol during human review gate.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Unique FAT project ID"}
                    },
                    "required": ["project_id"]
                }
            },
            {
                "name": "record_test_result",
                "description": "Records test execution actual result and status (auto-creates DEV-001 on FAIL).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "step_id": {"type": "string", "description": "Unique FAT test step ID"},
                        "actual_result": {"type": "string", "description": "Observed actual result string"},
                        "result_status": {"type": "string", "description": "pass, fail, not_tested, or not_applicable"},
                        "notes": {"type": "string", "description": "Execution notes"}
                    },
                    "required": ["step_id", "actual_result", "result_status"]
                }
            },
            {
                "name": "create_deviation",
                "description": "Log a test deviation manually or update existing deviation.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Unique FAT project ID"},
                        "step_id": {"type": "string", "description": "Associated test step ID"},
                        "description": {"type": "string", "description": "Deviation description"},
                        "severity": {"type": "string", "description": "low, medium, high, critical"}
                    },
                    "required": ["project_id", "description"]
                }
            },
            {
                "name": "get_deviations",
                "description": "Lists logged deviations for a FAT project.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Unique FAT project ID"}
                    },
                    "required": ["project_id"]
                }
            },
            {
                "name": "export_fat",
                "description": "Generates and exports final record copy PDF for an approved FAT project.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string", "description": "Unique FAT project ID"}
                    },
                    "required": ["project_id"]
                }
            }
        ]

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """
        MCP Protocol Endpoint: tools/call
        Executes a registered MCP tool dynamically by name and returns string JSON response.
        """
        logger.info(f"[SuperDocs MCP Server] Executing protocol tool call: tool={tool_name}")
        actor = arguments.get("reviewer") or arguments.get("actor") or "machine-mcp-client"

        try:
            if tool_name == "create_research_run":
                question = arguments.get("question", "").strip()
                if not question or len(question) < 3:
                    return json.dumps({"error": "Question must be at least 3 characters long."})

                db = SessionLocal()
                try:
                    run = research_service.create_run(db, question=question)
                    run_id = run.id
                finally:
                    db.close()

                # Start workflow in background thread if not testing
                if getattr(settings, "ENVIRONMENT", "development") != "testing":
                    thread = threading.Thread(target=research_service.run_workflow, args=(run_id, False))
                    thread.daemon = True
                    thread.start()

                res_data = {
                    "run_id": run_id,
                    "status": "running",
                    "question": question,
                    "message": "Research run created and workflow execution started.",
                }
                self._record_audit(tool_name, run_id=run_id, actor=actor, input_summary=f"Question: {question}", output_summary=f"Status: running")
                return json.dumps(res_data, indent=2)

            elif tool_name == "get_research_run":
                run_id = arguments.get("run_id", "").strip()
                db = SessionLocal()
                try:
                    run = research_service.get_run(db, run_id)
                    if not run:
                        return json.dumps({"error": f"Research run '{run_id}' not found."})

                    # Calculate pending review items count
                    review_decisions = run.review_decisions or {}
                    proposed = run.proposed_result or {}
                    claims = proposed.get("claims", [])
                    decided_map = {d.get("claim_index"): d.get("status") for d in review_decisions.get("claim_reviews", [])}
                    pending_reviews_count = sum(1 for idx in range(len(claims)) if idx not in decided_map)

                    res_data = {
                        "run_id": run.id,
                        "question": run.question,
                        "status": run.status,
                        "current_step": run.current_step,
                        "completed_steps": run.completed_steps or [],
                        "review_status": run.review_status,
                        "pending_review_items": pending_reviews_count,
                        "recovery_count": run.recovery_count or 0,
                        "last_checkpoint_at": run.last_checkpoint_at.isoformat() if run.last_checkpoint_at else None,
                        "result": run.result,
                        "proposed_result": run.proposed_result,
                        "error": run.error,
                        "created_at": run.created_at.isoformat() if run.created_at else None,
                    }
                    self._record_audit(tool_name, run_id=run_id, actor=actor, output_summary=f"Status: {run.status}")
                    return json.dumps(res_data, indent=2)
                finally:
                    db.close()

            elif tool_name == "get_research_steps":
                run_id = arguments.get("run_id", "").strip()
                db = SessionLocal()
                try:
                    run = research_service.get_run(db, run_id)
                    if not run:
                        return json.dumps({"error": f"Research run '{run_id}' not found."})

                    step_order = {
                        "retrieve_evidence": 1,
                        "analyze_evidence": 2,
                        "generate_answer": 3,
                        "validate_answer": 4,
                        "human_review": 5,
                        "commit_result": 6,
                    }
                    steps_data = [
                        {
                            "step_name": s.step_name,
                            "status": s.status,
                            "input_summary": s.input_summary,
                            "output_summary": s.output_summary,
                            "error": s.error,
                            "completed_at": s.completed_at.isoformat() if s.completed_at else None,
                        }
                        for s in sorted(getattr(run, "steps", []), key=lambda x: step_order.get(x.step_name, 99))
                    ]
                    self._record_audit(tool_name, run_id=run_id, actor=actor, output_summary=f"{len(steps_data)} step(s)")
                    return json.dumps({"run_id": run_id, "steps": steps_data}, indent=2)
                finally:
                    db.close()

            elif tool_name == "get_review_items":
                run_id = arguments.get("run_id", "").strip()
                db = SessionLocal()
                try:
                    run = research_service.get_run(db, run_id)
                    if not run:
                        return json.dumps({"error": f"Research run '{run_id}' not found."})

                    proposed = run.proposed_result or {}
                    claims = proposed.get("claims", [])
                    sources_map = {s.get("chunk_id"): s for s in proposed.get("sources", [])}

                    review_decisions = run.review_decisions or {}
                    decided_map = {d.get("claim_index"): d for d in review_decisions.get("claim_reviews", [])}

                    items = []
                    for idx, c in enumerate(claims):
                        dec = decided_map.get(idx, {})
                        item_sources = [
                            sources_map[cid] for cid in c.get("source_chunk_ids", []) if cid in sources_map
                        ]
                        items.append(
                            {
                                "review_item_id": f"claim-{idx}",
                                "claim_index": idx,
                                "claim": c.get("text"),
                                "status": dec.get("status", "pending"),
                                "reviewer": dec.get("reviewer"),
                                "comment": dec.get("comment"),
                                "sources": item_sources,
                            }
                        )

                    res_data = {
                        "run_id": run_id,
                        "run_status": run.status,
                        "review_status": run.review_status,
                        "total_items": len(items),
                        "pending_items": sum(1 for i in items if i["status"] == "pending"),
                        "items": items,
                    }
                    self._record_audit(tool_name, run_id=run_id, actor=actor, output_summary=f"{len(items)} item(s)")
                    return json.dumps(res_data, indent=2)
                finally:
                    db.close()

            elif tool_name == "approve_review_item":
                run_id = (arguments.get("run_id") or "").strip()
                item_id = (arguments.get("review_item_id") or "").strip()
                notes = arguments.get("notes")

                db = SessionLocal()
                try:
                    run = research_service.get_run(db, run_id)
                    if not run:
                        return json.dumps({"error": f"Research run '{run_id}' not found."})

                    proposed = run.proposed_result or (run.workflow_state or {}).get("proposed_result") or (run.workflow_state or {}).get("answer") or {}
                    if not isinstance(proposed, dict):
                        proposed = {}
                    claims = proposed.get("claims", [])

                    if not item_id.startswith("claim-"):
                        return json.dumps({"error": f"Invalid review_item_id format '{item_id}'."})

                    try:
                        claim_idx = int(item_id.split("-")[1])
                    except ValueError:
                        return json.dumps({"error": f"Invalid claim index in '{item_id}'."})

                    if claim_idx < 0 or claim_idx >= len(claims):
                        return json.dumps({"error": f"Review item '{item_id}' does not belong to run '{run_id}'."})

                    review_decisions = run.review_decisions or {"decision": "partially_approved", "claim_reviews": []}
                    claim_reviews = review_decisions.get("claim_reviews", [])

                    # Update or append decision for this claim
                    existing = next((r for r in claim_reviews if r.get("claim_index") == claim_idx), None)
                    if existing:
                        existing["status"] = "approved"
                        existing["comment"] = notes
                        existing["reviewer"] = actor
                    else:
                        claim_reviews.append({
                            "claim_index": claim_idx,
                            "status": "approved",
                            "comment": notes,
                            "reviewer": actor,
                        })

                    from sqlalchemy.orm.attributes import flag_modified
                    review_decisions["claim_reviews"] = claim_reviews
                    run.review_decisions = dict(review_decisions)
                    flag_modified(run, "review_decisions")
                    db.commit()

                    self._record_audit(tool_name, run_id=run_id, actor=actor, input_summary=f"Approved {item_id}", output_summary="Approved")
                    return json.dumps({
                        "run_id": run_id,
                        "review_item_id": item_id,
                        "status": "approved",
                        "reviewer": actor,
                        "notes": notes,
                        "message": f"Review item '{item_id}' successfully approved.",
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "reject_review_item":
                run_id = (arguments.get("run_id") or "").strip()
                item_id = (arguments.get("review_item_id") or "").strip()
                reason = arguments.get("reason")

                db = SessionLocal()
                try:
                    run = research_service.get_run(db, run_id)
                    if not run:
                        return json.dumps({"error": f"Research run '{run_id}' not found."})

                    proposed = run.proposed_result or (run.workflow_state or {}).get("proposed_result") or (run.workflow_state or {}).get("answer") or {}
                    if not isinstance(proposed, dict):
                        proposed = {}
                    claims = proposed.get("claims", [])

                    if not item_id.startswith("claim-"):
                        return json.dumps({"error": f"Invalid review_item_id format '{item_id}'."})

                    try:
                        claim_idx = int(item_id.split("-")[1])
                    except ValueError:
                        return json.dumps({"error": f"Invalid claim index in '{item_id}'."})

                    if claim_idx < 0 or claim_idx >= len(claims):
                        return json.dumps({"error": f"Review item '{item_id}' does not belong to run '{run_id}'."})

                    review_decisions = run.review_decisions or {"decision": "partially_approved", "claim_reviews": []}
                    claim_reviews = review_decisions.get("claim_reviews", [])

                    existing = next((r for r in claim_reviews if r.get("claim_index") == claim_idx), None)
                    if existing:
                        existing["status"] = "rejected"
                        existing["comment"] = reason
                        existing["reviewer"] = actor
                    else:
                        claim_reviews.append({
                            "claim_index": claim_idx,
                            "status": "rejected",
                            "comment": reason,
                            "reviewer": actor,
                        })

                    from sqlalchemy.orm.attributes import flag_modified
                    review_decisions["claim_reviews"] = claim_reviews
                    run.review_decisions = dict(review_decisions)
                    flag_modified(run, "review_decisions")
                    db.commit()

                    self._record_audit(tool_name, run_id=run_id, actor=actor, input_summary=f"Rejected {item_id}", output_summary=f"Reason: {reason}")
                    return json.dumps({
                        "run_id": run_id,
                        "review_item_id": item_id,
                        "status": "rejected",
                        "reviewer": actor,
                        "reason": reason,
                        "message": f"Review item '{item_id}' successfully rejected.",
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "commit_research_run":
                run_id = arguments.get("run_id", "").strip()
                db = SessionLocal()
                try:
                    run = research_service.get_run(db, run_id)
                    if not run:
                        return json.dumps({"error": f"Research run '{run_id}' not found."})

                    if run.status == "cancelled":
                        return json.dumps({"error": f"Cannot commit cancelled research run '{run_id}'."})

                    proposed = run.proposed_result or (run.workflow_state or {}).get("proposed_result") or (run.workflow_state or {}).get("answer") or {}
                    if not isinstance(proposed, dict):
                        proposed = {}
                    claims = proposed.get("claims", [])

                    review_decisions = run.review_decisions or {}
                    claim_reviews_list = review_decisions.get("claim_reviews", [])
                    decided_indices = set(r.get("claim_index") for r in claim_reviews_list)

                    pending_count = sum(1 for idx in range(len(claims)) if idx not in decided_indices)

                    if pending_count > 0:
                        err_msg = f"Cannot commit: Research run still has {pending_count} pending review item(s)."
                        self._record_audit(tool_name, run_id=run_id, actor=actor, status="failed", output_summary=err_msg)
                        return json.dumps({"error": err_msg, "pending_count": pending_count})

                    # Check overall decision
                    statuses = [r.get("status") for r in claim_reviews_list]
                    if all(s == "approved" for s in statuses):
                        overall_decision = "approved"
                    elif all(s == "rejected" for s in statuses):
                        overall_decision = "rejected"
                    else:
                        overall_decision = "partially_approved"

                    claim_reviews_objs = [
                        ClaimReview(claim_index=r["claim_index"], status=r["status"], comment=r.get("comment"))
                        for r in claim_reviews_list
                    ]

                    req = HumanReviewRequest(
                        decision=overall_decision,
                        claim_reviews=claim_reviews_objs,
                        reviewer_notes=f"Committed via MCP tool by {actor}",
                    )

                    updated_run = research_service.submit_human_review(db, run_id, req)
                    self._record_audit(tool_name, run_id=run_id, actor=actor, output_summary=f"Committed status={updated_run.status}")

                    return json.dumps({
                        "run_id": run_id,
                        "status": updated_run.status,
                        "review_status": updated_run.review_status,
                        "result": updated_run.result,
                        "message": "Research run successfully committed.",
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "cancel_research_run":
                run_id = arguments.get("run_id", "").strip()
                db = SessionLocal()
                try:
                    run = research_service.cancel_run(db, run_id)
                    if not run:
                        return json.dumps({"error": f"Research run '{run_id}' not found."})

                    self._record_audit(tool_name, run_id=run_id, actor=actor, output_summary="Cancelled")
                    return json.dumps({"run_id": run_id, "status": "cancelled", "message": "Research run cancelled."}, indent=2)
                finally:
                    db.close()

            elif tool_name == "resume_research_run":
                run_id = arguments.get("run_id", "").strip()
                db = SessionLocal()
                try:
                    run = research_service.resume_run(db, run_id)
                    if not run:
                        return json.dumps({"error": f"Research run '{run_id}' not found."})

                    self._record_audit(tool_name, run_id=run_id, actor=actor, output_summary=f"Resumed (status={run.status})")
                    return json.dumps({"run_id": run_id, "status": run.status, "message": "Research run resume triggered."}, indent=2)
                finally:
                    db.close()

            elif tool_name == "list_documents":
                category = arguments.get("category")
                docs = superdocs_service.get_all_documents()
                if category:
                    docs = [d for d in docs if d.category == category]
                summary_list = [
                    {"id": d.id, "title": d.title, "category": d.category or "Uncategorized", "superdocs_id": d.superdocs_id}
                    for d in docs
                ]
                self._record_audit(tool_name, actor=actor, output_summary=f"{len(summary_list)} document(s)")
                return json.dumps({"count": len(summary_list), "documents": summary_list}, indent=2)

            elif tool_name == "get_document":
                doc_id = arguments.get("doc_id", "").strip()
                doc = superdocs_service.superdocs_db.get(doc_id)
                if not doc:
                    return json.dumps({"error": f"Document '{doc_id}' not found."})

                file_path = storage_service.get_file_path_for_document(doc_id)
                if file_path and file_path.exists():
                    content = text_extractor.extract_text(file_path)
                else:
                    content = doc.summary or doc.title

                self._record_audit(tool_name, actor=actor, input_summary=f"doc_id: {doc_id}", output_summary="Document read")
                return json.dumps({
                    "id": doc.id,
                    "title": doc.title,
                    "category": doc.category,
                    "content_excerpt": content[:1500]
                }, indent=2)

            elif tool_name == "search_documents":
                query = arguments.get("query", "").strip()
                limit = int(arguments.get("limit", 5))
                db = SessionLocal()
                try:
                    results = retrieval_service.search(db, query=query, limit=limit, threshold=0.2)
                    res_list = [
                        {
                            "document_id": r.document_id,
                            "document_name": r.document_name,
                            "chunk_id": r.chunk_id,
                            "snippet": r.content[:250],
                            "similarity": r.similarity,
                        }
                        for r in results
                    ]
                    self._record_audit(tool_name, actor=actor, input_summary=f"Query: {query}", output_summary=f"{len(res_list)} result(s)")
                    return json.dumps({"query": query, "count": len(res_list), "results": res_list}, indent=2)
                finally:
                    db.close()

            elif tool_name == "list_conflicts":
                status_filter = arguments.get("status")
                severity_filter = arguments.get("severity")
                db = SessionLocal()
                try:
                    from app.services.conflict_detection_service import conflict_detection_service
                    conflict_detection_service.detect_conflicts(db)
                    conflicts = conflict_detection_service.list_conflicts(db, status=status_filter, severity=severity_filter)
                    res_list = [
                        {
                            "conflict_id": c.id,
                            "subject": c.subject,
                            "attribute": c.attribute,
                            "status": c.status,
                            "severity": c.severity,
                            "description": c.description,
                            "conflicting_facts_count": len(c.conflicting_facts),
                        }
                        for c in conflicts
                    ]
                    self._record_audit(tool_name, actor=actor, output_summary=f"{len(res_list)} conflict(s)")
                    return json.dumps({"count": len(res_list), "conflicts": res_list}, indent=2)
                finally:
                    db.close()

            elif tool_name == "get_conflict":
                conflict_id = arguments.get("conflict_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.conflict_detection_service import conflict_detection_service
                    conflict = conflict_detection_service.get_conflict(db, conflict_id)
                    if not conflict:
                        return json.dumps({"error": f"Conflict '{conflict_id}' not found."})

                    facts_data = [
                        {
                            "fact_id": f.id,
                            "document_id": f.document_id,
                            "document_name": f.document_name,
                            "chunk_id": f.chunk_id,
                            "value": f.value,
                            "normalized_value": f.normalized_value,
                            "unit": f.unit,
                            "page_number": f.page_number,
                            "section": f.section,
                            "source_snippet": f.source_text,
                        }
                        for f in conflict.conflicting_facts
                    ]
                    self._record_audit(tool_name, actor=actor, input_summary=f"conflict_id: {conflict_id}", output_summary="Conflict details read")
                    return json.dumps({
                        "conflict_id": conflict.id,
                        "subject": conflict.subject,
                        "attribute": conflict.attribute,
                        "status": conflict.status,
                        "severity": conflict.severity,
                        "description": conflict.description,
                        "accepted_fact_id": conflict.accepted_fact_id,
                        "reviewer": conflict.reviewer,
                        "reviewer_notes": conflict.reviewer_notes,
                        "resolved_at": conflict.resolved_at.isoformat() if conflict.resolved_at else None,
                        "conflicting_facts": facts_data,
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "resolve_conflict":
                conflict_id = arguments.get("conflict_id", "").strip()
                accepted_fact_id = arguments.get("accepted_fact_id", "").strip()
                notes = arguments.get("notes")
                db = SessionLocal()
                try:
                    from app.services.conflict_detection_service import conflict_detection_service
                    conflict = conflict_detection_service.resolve_conflict(
                        db, conflict_id=conflict_id, accepted_fact_id=accepted_fact_id, reviewer=actor, notes=notes
                    )
                    if not conflict:
                        return json.dumps({"error": f"Conflict '{conflict_id}' not found."})

                    self._record_audit(tool_name, actor=actor, input_summary=f"Resolved {conflict_id} -> {accepted_fact_id}", output_summary="Resolved")
                    return json.dumps({
                        "conflict_id": conflict.id,
                        "status": "resolved",
                        "accepted_fact_id": accepted_fact_id,
                        "reviewer": actor,
                        "notes": notes,
                        "message": f"Conflict '{conflict_id}' successfully resolved.",
                    }, indent=2)
                except ValueError as ve:
                    return json.dumps({"error": str(ve)})
                finally:
                    db.close()

            elif tool_name == "mark_conflict_unresolved":
                conflict_id = arguments.get("conflict_id", "").strip()
                notes = arguments.get("notes")
                db = SessionLocal()
                try:
                    from app.services.conflict_detection_service import conflict_detection_service
                    conflict = conflict_detection_service.unresolve_conflict(
                        db, conflict_id=conflict_id, reviewer=actor, notes=notes
                    )
                    if not conflict:
                        return json.dumps({"error": f"Conflict '{conflict_id}' not found."})

                    self._record_audit(tool_name, actor=actor, input_summary=f"Marked unresolved {conflict_id}", output_summary="Unresolved")
                    return json.dumps({
                        "conflict_id": conflict.id,
                        "status": "unresolved",
                        "reviewer": actor,
                        "notes": notes,
                        "message": f"Conflict '{conflict_id}' marked as unresolved.",
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "list_rule_sets":
                db = SessionLocal()
                try:
                    from app.services.compliance_service import compliance_service
                    rule_sets = compliance_service.list_rule_sets(db)
                    res_list = [
                        {
                            "id": rs.id,
                            "name": rs.name,
                            "description": rs.description,
                            "version": rs.version,
                            "enabled": rs.enabled,
                            "rules_count": len(getattr(rs, "rules", [])),
                        }
                        for rs in rule_sets
                    ]
                    self._record_audit(tool_name, actor=actor, output_summary=f"{len(res_list)} rule set(s)")
                    return json.dumps({"count": len(res_list), "rule_sets": res_list}, indent=2)
                finally:
                    db.close()

            elif tool_name == "get_rule_set":
                rule_set_id = arguments.get("rule_set_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.compliance_service import compliance_service
                    rs = compliance_service.get_rule_set(db, rule_set_id)
                    if not rs:
                        return json.dumps({"error": f"Rule set '{rule_set_id}' not found."})

                    rules_data = [
                        {
                            "id": r.id,
                            "name": r.name,
                            "rule_text": r.rule_text,
                            "category": r.category,
                            "severity": r.severity,
                            "rule_type": r.rule_type,
                            "version": r.version,
                            "enabled": r.enabled,
                        }
                        for r in getattr(rs, "rules", [])
                    ]
                    self._record_audit(tool_name, actor=actor, input_summary=f"rule_set_id: {rule_set_id}", output_summary="Rule set read")
                    return json.dumps({
                        "id": rs.id,
                        "name": rs.name,
                        "description": rs.description,
                        "version": rs.version,
                        "rules": rules_data,
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "start_compliance_run":
                rule_set_id = arguments.get("rule_set_id", "").strip()
                research_run_id = arguments.get("research_run_id")
                db = SessionLocal()
                try:
                    from app.services.compliance_service import compliance_service
                    run = compliance_service.create_compliance_run(db, rule_set_id=rule_set_id, research_run_id=research_run_id)
                    if not run:
                        return json.dumps({"error": f"Rule set '{rule_set_id}' not found."})

                    # Start evaluation in background thread
                    t = threading.Thread(target=compliance_service.run_compliance_evaluation, args=(run.id, False))
                    t.daemon = True
                    t.start()

                    self._record_audit(tool_name, actor=actor, input_summary=f"rule_set_id: {rule_set_id}", output_summary=f"Run created ({run.id})")
                    return json.dumps({
                        "run_id": run.id,
                        "status": run.status,
                        "rule_set_id": rule_set_id,
                        "message": "Compliance evaluation run launched.",
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "get_compliance_run":
                run_id = arguments.get("run_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.compliance_service import compliance_service
                    run = compliance_service.get_run(db, run_id)
                    if not run:
                        return json.dumps({"error": f"Compliance run '{run_id}' not found."})

                    self._record_audit(tool_name, actor=actor, input_summary=f"run_id: {run_id}", output_summary=f"status={run.status}")
                    return json.dumps({
                        "run_id": run.id,
                        "status": run.status,
                        "current_rule": run.current_rule,
                        "findings_count": run.findings_count,
                        "completed_rules": run.completed_rules,
                        "error": run.error,
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "get_compliance_findings":
                run_id = arguments.get("run_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.compliance_service import compliance_service
                    findings = compliance_service.get_findings(db, run_id)
                    res_list = [
                        {
                            "finding_id": f.id,
                            "rule_name": f.rule_name,
                            "rule_version": f.rule_version,
                            "status": f.status,
                            "severity": f.severity,
                            "summary": f.summary,
                            "details": f.details,
                            "review_status": f.review_status,
                            "sources": [
                                {
                                    "document_name": s.document_name,
                                    "page_number": s.page_number,
                                    "section": s.section,
                                    "source_snippet": s.source_text,
                                }
                                for s in f.sources
                            ],
                        }
                        for f in findings
                    ]
                    self._record_audit(tool_name, actor=actor, input_summary=f"run_id: {run_id}", output_summary=f"{len(res_list)} finding(s)")
                    return json.dumps({"count": len(res_list), "findings": res_list}, indent=2)
                finally:
                    db.close()

            elif tool_name == "approve_compliance_finding":
                finding_id = arguments.get("finding_id", "").strip()
                notes = arguments.get("notes")
                db = SessionLocal()
                try:
                    from app.services.compliance_service import compliance_service
                    finding = compliance_service.approve_finding(db, finding_id, reviewer=actor, notes=notes)
                    if not finding:
                        return json.dumps({"error": f"Finding '{finding_id}' not found."})

                    self._record_audit(tool_name, actor=actor, input_summary=f"Approved finding {finding_id}", output_summary="Approved")
                    return json.dumps({
                        "finding_id": finding.id,
                        "review_status": "approved",
                        "reviewer": actor,
                        "notes": notes,
                        "message": f"Finding '{finding_id}' approved.",
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "reject_compliance_finding":
                finding_id = arguments.get("finding_id", "").strip()
                notes = arguments.get("notes")
                db = SessionLocal()
                try:
                    from app.services.compliance_service import compliance_service
                    finding = compliance_service.reject_finding(db, finding_id, reviewer=actor, notes=notes)
                    if not finding:
                        return json.dumps({"error": f"Finding '{finding_id}' not found."})

                    self._record_audit(tool_name, actor=actor, input_summary=f"Rejected finding {finding_id}", output_summary="Rejected")
                    return json.dumps({
                        "finding_id": finding.id,
                        "review_status": "rejected",
                        "reviewer": actor,
                        "notes": notes,
                        "message": f"Finding '{finding_id}' rejected.",
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "commit_compliance_run":
                run_id = arguments.get("run_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.compliance_service import compliance_service
                    run = compliance_service.commit_compliance_run(db, run_id)
                    if not run:
                        return json.dumps({"error": f"Compliance run '{run_id}' not found."})

                    self._record_audit(tool_name, actor=actor, input_summary=f"Committed run {run_id}", output_summary="Committed")
                    return json.dumps({
                        "run_id": run.id,
                        "status": run.status,
                        "message": f"Compliance run '{run_id}' successfully committed.",
                    }, indent=2)
                except ValueError as ve:
                    return json.dumps({"error": str(ve)})
                finally:
                    db.close()

            elif tool_name == "create_fat_project":
                name = arguments.get("name", "").strip()
                desc = arguments.get("description")
                equip_doc_id = arguments.get("equipment_document_id")
                req_doc_id = arguments.get("requirements_document_id")
                db = SessionLocal()
                try:
                    from app.services.fat_service import fat_service
                    proj = fat_service.create_project(
                        db, name=name, description=desc, equipment_document_id=equip_doc_id, requirements_document_id=req_doc_id, created_by=actor
                    )
                    self._record_audit(tool_name, actor=actor, input_summary=f"Project: {name}", output_summary=f"Created ({proj.id})")
                    return json.dumps({"project_id": proj.id, "name": proj.name, "status": proj.status, "message": "FAT Project created."}, indent=2)
                finally:
                    db.close()

            elif tool_name == "get_fat_project":
                project_id = arguments.get("project_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.fat_service import fat_service
                    proj = fat_service.get_project(db, project_id)
                    if not proj:
                        return json.dumps({"error": f"FAT Project '{project_id}' not found."})

                    self._record_audit(tool_name, actor=actor, input_summary=f"project_id: {project_id}", output_summary=f"status={proj.status}")
                    return json.dumps({
                        "id": proj.id,
                        "name": proj.name,
                        "description": proj.description,
                        "status": proj.status,
                        "requirements_count": len(proj.requirements),
                        "test_steps_count": len(proj.test_steps),
                        "deviations_count": len(proj.deviations),
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "generate_fat_protocol":
                project_id = arguments.get("project_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.fat_service import fat_service
                    proj = fat_service.generate_protocol(db, project_id)
                    if not proj:
                        return json.dumps({"error": f"FAT Project '{project_id}' not found."})

                    self._record_audit(tool_name, actor=actor, input_summary=f"project_id: {project_id}", output_summary=f"Generated ({len(proj.test_steps)} steps)")
                    return json.dumps({
                        "project_id": proj.id,
                        "status": proj.status,
                        "requirements_count": len(proj.requirements),
                        "test_steps_count": len(proj.test_steps),
                        "message": "FAT Protocol generated with dynamic traceability.",
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "get_fat_requirements":
                project_id = arguments.get("project_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.fat_service import fat_service
                    proj = fat_service.get_project(db, project_id)
                    if not proj:
                        return json.dumps({"error": f"FAT Project '{project_id}' not found."})

                    reqs_data = [
                        {
                            "id": r.id,
                            "requirement_code": r.requirement_code,
                            "title": r.title,
                            "description": r.description,
                            "category": r.category,
                            "status": r.status,
                            "linked_test_steps": [ts.title.split(" - ")[0] for ts in r.test_steps],
                        }
                        for r in proj.requirements
                    ]
                    self._record_audit(tool_name, actor=actor, input_summary=f"project_id: {project_id}", output_summary=f"{len(reqs_data)} req(s)")
                    return json.dumps({"count": len(reqs_data), "requirements": reqs_data}, indent=2)
                finally:
                    db.close()

            elif tool_name == "get_fat_test_steps":
                project_id = arguments.get("project_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.fat_service import fat_service
                    proj = fat_service.get_project(db, project_id)
                    if not proj:
                        return json.dumps({"error": f"FAT Project '{project_id}' not found."})

                    steps_data = [
                        {
                            "id": s.id,
                            "step_number": s.step_number,
                            "title": s.title,
                            "procedure": s.procedure,
                            "acceptance_criteria": s.acceptance_criteria,
                            "expected_result": s.expected_result,
                            "actual_result": s.actual_result,
                            "result_status": s.result_status,
                        }
                        for s in proj.test_steps
                    ]
                    self._record_audit(tool_name, actor=actor, input_summary=f"project_id: {project_id}", output_summary=f"{len(steps_data)} step(s)")
                    return json.dumps({"count": len(steps_data), "test_steps": steps_data}, indent=2)
                finally:
                    db.close()

            elif tool_name == "approve_fat_protocol":
                project_id = arguments.get("project_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.fat_service import fat_service
                    proj = fat_service.approve_protocol(db, project_id)
                    if not proj:
                        return json.dumps({"error": f"FAT Project '{project_id}' not found."})

                    self._record_audit(tool_name, actor=actor, input_summary=f"Approved project {project_id}", output_summary="Approved")
                    return json.dumps({"project_id": proj.id, "status": proj.status, "message": "FAT Protocol approved."}, indent=2)
                finally:
                    db.close()

            elif tool_name == "record_test_result":
                step_id = arguments.get("step_id", "").strip()
                actual_res = arguments.get("actual_result", "").strip()
                res_status = arguments.get("result_status", "").strip()
                notes = arguments.get("notes")
                db = SessionLocal()
                try:
                    from app.services.fat_service import fat_service
                    step = fat_service.record_test_result(db, step_id=step_id, actual_result=actual_res, result_status=res_status, notes=notes)
                    if not step:
                        return json.dumps({"error": f"FAT Test Step '{step_id}' not found."})

                    self._record_audit(tool_name, actor=actor, input_summary=f"Result for {step_id}: {res_status}", output_summary="Recorded")
                    return json.dumps({
                        "step_id": step.id,
                        "actual_result": step.actual_result,
                        "result_status": step.result_status,
                        "message": "Test result recorded." + (" Deviation DEV-001 auto-created on FAIL." if res_status == "fail" else ""),
                    }, indent=2)
                finally:
                    db.close()

            elif tool_name == "get_deviations":
                project_id = arguments.get("project_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.fat_service import fat_service
                    proj = fat_service.get_project(db, project_id)
                    if not proj:
                        return json.dumps({"error": f"FAT Project '{project_id}' not found."})

                    devs_data = [
                        {
                            "id": d.id,
                            "deviation_number": d.deviation_number,
                            "description": d.description,
                            "severity": d.severity,
                            "status": d.status,
                            "resolution": d.resolution,
                        }
                        for d in proj.deviations
                    ]
                    self._record_audit(tool_name, actor=actor, input_summary=f"project_id: {project_id}", output_summary=f"{len(devs_data)} dev(s)")
                    return json.dumps({"count": len(devs_data), "deviations": devs_data}, indent=2)
                finally:
                    db.close()

            elif tool_name == "export_fat":
                project_id = arguments.get("project_id", "").strip()
                db = SessionLocal()
                try:
                    from app.services.fat_service import fat_service
                    pdf_bytes = fat_service.export_protocol_pdf(db, project_id)
                    self._record_audit(tool_name, actor=actor, input_summary=f"Exported project {project_id}", output_summary=f"PDF ({len(pdf_bytes)} bytes)")
                    return json.dumps({
                        "project_id": project_id,
                        "status": "exported",
                        "pdf_bytes_count": len(pdf_bytes),
                        "message": "FAT Protocol PDF exported successfully.",
                    }, indent=2)
                except ValueError as ve:
                    return json.dumps({"error": str(ve)})
                finally:
                    db.close()

            else:
                err_msg = f"MCP Tool '{tool_name}' is not registered on SuperDocs MCP Server."
                self._record_audit(tool_name, actor=actor, status="failed", output_summary=err_msg)
                return json.dumps({"error": err_msg})

        except Exception as e:
            logger.error(f"[MCP Tool Call Error] Tool '{tool_name}' failed: {e}")
            self._record_audit(tool_name, actor=actor, status="failed", output_summary=str(e))
            return json.dumps({"error": f"Execution failed: {str(e)}"})


# Singleton instance
superdocs_mcp_server = SuperDocsMCPServer()
