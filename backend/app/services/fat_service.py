import os
import re
import uuid
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from loguru import logger

from app.core.database import SessionLocal
from app.models.fat import (
    FATProject,
    FATRequirement,
    FATTestStep,
    FATTestResultAttachment,
    FATDeviation,
    FATSignoff,
    fat_requirement_test_steps_table,
)
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.retrieval_service import retrieval_service
from app.services.conflict_detection_service import conflict_detection_service
from app.services.llm_service import llm_service


class ExtractedRequirementItem(BaseModel):
    requirement_code: str = Field(description="Requirement code, e.g. REQ-001, REQ-002.")
    title: str = Field(description="Short title of the requirement.")
    description: str = Field(description="Detailed requirement description.")
    category: str = Field(default="General")
    priority: str = Field(default="high")


class RequirementExtractionResponse(BaseModel):
    requirements: List[ExtractedRequirementItem] = Field(default_factory=list)


class GeneratedTestStepItem(BaseModel):
    title: str = Field(description="Short test step title.")
    description: Optional[str] = Field(default=None)
    procedure: str = Field(description="Detailed test procedure instructions.")
    acceptance_criteria: str = Field(description="Exact quantitative/qualitative acceptance criteria.")
    expected_result: str = Field(description="Expected result required to pass.")
    needs_review: bool = Field(default=False, description="Set true if equipment spec lacks sufficient info or has conflict.")


class FATService:
    """Service for managing FAT projects, protocol generation, traceability, test execution, deviations, and export."""

    def create_project(
        self,
        db: Session,
        name: str,
        description: Optional[str] = None,
        equipment_document_id: Optional[str] = None,
        requirements_document_id: Optional[str] = None,
        research_run_id: Optional[str] = None,
        research_run_ids: Optional[List[str]] = None,
        created_by: Optional[str] = "engineer",
    ) -> FATProject:
        """Create a new FAT Project with optional multi-Research Session binding."""
        equip_id = equipment_document_id.strip() if equipment_document_id and equipment_document_id.strip() else None
        req_id = requirements_document_id.strip() if requirements_document_id and requirements_document_id.strip() else None
        run_id = research_run_id.strip() if research_run_id and research_run_id.strip() else None

        clean_ids: List[str] = []
        if research_run_ids:
            clean_ids = [rid.strip() for rid in research_run_ids if rid and rid.strip()]
        if run_id and run_id not in clean_ids:
            clean_ids.append(run_id)

        project = FATProject(
            name=name.strip(),
            description=description,
            equipment_document_id=equip_id,
            requirements_document_id=req_id,
            research_run_id=clean_ids[0] if clean_ids else None,
            research_run_ids=clean_ids,
            status="draft",
            created_by=created_by,
        )
        db.add(project)
        db.commit()
        db.refresh(project)
        return project

    def get_project(self, db: Session, project_id: str) -> Optional[FATProject]:
        """Get FAT Project by ID."""
        return db.query(FATProject).filter(FATProject.id == project_id).first()

    def list_projects(self, db: Session) -> List[FATProject]:
        """List all FAT Projects."""
        return db.query(FATProject).order_by(FATProject.created_at.desc()).all()

    def generate_protocol(
        self,
        db: Session,
        project_id: str,
        research_run_id: Optional[str] = None,
        research_run_ids: Optional[List[str]] = None
    ) -> Optional[FATProject]:
        """
        Generates FAT Protocol from uploaded Customer Requirements, Equipment Specification, or selected Research Session(s).
        Merges approved claims across selected research sessions and builds dynamic traceability matrix.
        """
        project = self.get_project(db, project_id)
        if not project:
            return None

        clean_ids: List[str] = list(project.research_run_ids or [])
        if project.research_run_id and project.research_run_id not in clean_ids:
            clean_ids.append(project.research_run_id)

        if research_run_ids is not None:
            clean_ids = [rid.strip() for rid in research_run_ids if rid and rid.strip()]
        elif research_run_id and research_run_id.strip():
            r_id = research_run_id.strip()
            if r_id not in clean_ids:
                clean_ids.append(r_id)

        project.research_run_ids = clean_ids
        project.research_run_id = clean_ids[0] if clean_ids else None
        project.status = "generating"
        db.commit()

        try:
            extracted_reqs: List[ExtractedRequirementItem] = []

            # 1. Merge approved claims from all selected Research Sessions
            if clean_ids:
                from app.models.research_run import ResearchRun
                runs = db.query(ResearchRun).filter(ResearchRun.id.in_(clean_ids)).all()
                
                # Exclude failed or rejected runs
                completed_runs = [r for r in runs if r.status == "completed" and r.review_status != "rejected"]
                
                for run in completed_runs:
                    session_reqs = self._extract_requirements_from_research_run(db, run)
                    extracted_reqs.extend(session_reqs)

                # Re-number requirement codes sequentially REQ-001, REQ-002, etc.
                for idx, req_item in enumerate(extracted_reqs, 1):
                    req_item.requirement_code = f"REQ-{idx:03d}"
            
            if not extracted_reqs:
                # Fallback to customer requirements & equipment documents if no research session selected
                req_doc_id = project.requirements_document_id
                equip_doc_id = project.equipment_document_id
                combined_req_text = ""

                def get_doc_text(d_id: str) -> str:
                    if not d_id:
                        return ""
                    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == d_id).order_by(DocumentChunk.chunk_index.asc()).all()
                    if chunks:
                        return "\n".join([c.content for c in chunks])
                    try:
                        from app.services.storage_service import storage_service
                        from app.services.text_extractor import text_extractor
                        file_path = storage_service.get_file_path_for_document(db, d_id)
                        if file_path and file_path.exists():
                            return text_extractor.extract_text(file_path)
                    except Exception as err:
                        logger.warning(f"Could not read physical file for doc '{d_id}': {err}")
                    return ""

                if req_doc_id:
                    combined_req_text = get_doc_text(req_doc_id)

                if not combined_req_text.strip() and equip_doc_id:
                    combined_req_text = get_doc_text(equip_doc_id)

                extracted_reqs = self._extract_customer_requirements(combined_req_text)

            # Clear any existing requirements/steps for regeneration
            db.query(FATRequirement).filter(FATRequirement.fat_project_id == project_id).delete()
            db.query(FATTestStep).filter(FATTestStep.fat_project_id == project_id).delete()
            db.commit()

            step_counter = 1
            for idx, item in enumerate(extracted_reqs, 1):
                code = f"REQ-{idx:03d}"
                req = FATRequirement(
                    fat_project_id=project_id,
                    requirement_code=code,
                    title=item.title,
                    description=item.description,
                    category=item.category,
                    priority=item.priority,
                    status="uncovered",
                    source_document_id=project.requirements_document_id or project.equipment_document_id,
                    source_text=item.description[:300],
                )
                db.add(req)
                db.commit()
                db.refresh(req)

                # 2. Search Equipment Specification for relevant evidence
                equip_evidence = []
                if project.equipment_document_id:
                    results = retrieval_service.search(db, query=item.description, limit=3, threshold=0.15)
                    equip_evidence = [r for r in results if r.document_id == project.equipment_document_id]

                # Check Phase 8 conflicts matching requirement
                conflicts = conflict_detection_service.list_conflicts(db, status="open")
                relevant_conflicts = [c for c in conflicts if c.subject.lower() in item.description.lower() or c.attribute.lower() in item.description.lower()]

                # 3. Generate grounded FAT Test Step
                test_step_item = self._generate_test_step_for_requirement(item, equip_evidence, relevant_conflicts)

                step_code = f"TEST-{step_counter:03d}"
                test_step = FATTestStep(
                    fat_project_id=project_id,
                    step_number=step_counter,
                    title=f"{step_code} - {test_step_item.title}",
                    description=test_step_item.description,
                    procedure=test_step_item.procedure,
                    acceptance_criteria=test_step_item.acceptance_criteria,
                    expected_result=test_step_item.expected_result,
                    result_status="pending",
                    status="needs_review" if (test_step_item.needs_review or relevant_conflicts) else "pending",
                    source_chunk_ids=[e.chunk_id for e in equip_evidence],
                )
                db.add(test_step)
                db.commit()
                db.refresh(test_step)

                # 4. Create dynamic requirement -> test step traceability link
                req.test_steps.append(test_step)
                req.status = "needs_review" if test_step_item.needs_review else "covered"
                db.commit()

                step_counter += 1

            project.status = "awaiting_review"
            db.commit()
            db.refresh(project)
            logger.info(f"FAT Protocol generated for project {project_id} with {len(extracted_reqs)} requirement(s).")
            return project

        except Exception as e:
            logger.error(f"FAT Protocol generation error for project {project_id}: {e}")
            project.status = "failed"
            db.commit()
            raise e

    def _extract_requirements_from_research_run(self, db: Session, run: Any) -> List[ExtractedRequirementItem]:
        """Extract requirements strictly from a completed Research Session's approved/committed claims or answer."""
        reqs: List[ExtractedRequirementItem] = []

        approved_claim_texts = set()
        review_decisions = run.review_decisions or {}
        if isinstance(review_decisions, dict):
            decisions = review_decisions.get("decisions", [])
            for d in decisions:
                if isinstance(d, dict) and d.get("decision") == "approved":
                    approved_claim_texts.add(d.get("claim_text", "").strip())

        res_data = run.result or run.proposed_result or {}
        claims = res_data.get("claims", [])
        answer = res_data.get("answer", "")

        req_idx = 1
        if claims:
            for c in claims:
                claim_text = c.get("text", "") if isinstance(c, dict) else str(c)
                if approved_claim_texts and claim_text.strip() not in approved_claim_texts:
                    continue

                clean_text = re.sub(r"^[-*•\d\.\:\s]+", "", claim_text).strip()
                if not clean_text or len(clean_text) < 4:
                    continue

                parts = clean_text.split(":", 1)
                title = parts[0].strip() if len(parts) > 1 else clean_text[:40]
                desc = parts[1].strip() if len(parts) > 1 else clean_text
                if len(desc) < 4:
                    desc = clean_text

                cat = "Safety" if any(k in claim_text.lower() for k in ["safety", "emergency", "stop", "shutdown"]) else ("Electrical" if any(k in claim_text.lower() for k in ["volt", "amp", "power", "kw", "hz"]) else "Performance")

                reqs.append(
                    ExtractedRequirementItem(
                        requirement_code=f"REQ-{req_idx:03d}",
                        title=title,
                        description=desc,
                        category=cat,
                        priority="high"
                    )
                )
                req_idx += 1

        if not reqs and answer:
            sentences = [s.strip() for s in re.split(r"[\n\.]+", answer) if len(s.strip()) > 10]
            for s in sentences:
                cat = "Safety" if any(k in s.lower() for k in ["safety", "emergency", "stop", "shutdown"]) else ("Electrical" if any(k in s.lower() for k in ["volt", "amp", "power", "kw", "hz"]) else "Performance")
                reqs.append(
                    ExtractedRequirementItem(
                        requirement_code=f"REQ-{req_idx:03d}",
                        title=s[:40],
                        description=s,
                        category=cat,
                        priority="high"
                    )
                )
                req_idx += 1

        if not reqs:
            q_text = getattr(run, "question", "") or "Specification Document Review"
            reqs.append(
                ExtractedRequirementItem(
                    requirement_code="REQ-001",
                    title=f"Verify {q_text[:40]}",
                    description=q_text if len(q_text) > 5 else "Review technical documentation for functional criteria.",
                    category="General",
                    priority="high"
                )
            )

        return reqs

    def _extract_customer_requirements(self, text: str) -> List[ExtractedRequirementItem]:
        """Extract customer requirements dynamically from text."""
        if not text or not text.strip():
            return [
                ExtractedRequirementItem(
                    requirement_code="REQ-001",
                    title="Specification Document Review",
                    description="Review uploaded technical documentation for functional criteria.",
                    category="General",
                    priority="medium"
                )
            ]

        system_prompt = (
            "You are an expert Systems Integration Engineer.\n"
            "Extract all explicit customer technical requirements, standards, and functional criteria from document text.\n"
        )
        try:
            res_obj, _ = llm_service.generate_structured(
                prompt=f"DOCUMENT CONTENT:\n{text[:4000]}",
                response_model=RequirementExtractionResponse,
                system_prompt=system_prompt,
                temperature=0.0,
            )
            if res_obj.requirements:
                return res_obj.requirements
        except Exception as e:
            logger.warning(f"LLM requirement extraction fallback: {e}")

        # Smart Dynamic Rule-Based Requirement Parser Fallback
        dynamic_reqs: List[ExtractedRequirementItem] = []
        lines = [l.strip() for l in text.splitlines() if l.strip()]

        req_idx = 1
        for l in lines:
            clean_line = re.sub(r"^[-*•\d\.\:\s]+", "", l).strip()
            if not clean_line or len(clean_line) < 4:
                continue

            is_req = any(k in clean_line.lower() for k in [
                "must", "shall", "required", "flow", "pressure", "valve", "capacity", "voltage", "rate", "power", "emergency", "stop", "shutdown", "speed", "temp", "bar", "kw", "l/min", "spec", "standard", "criterion"
            ]) or re.search(r"\b(REQ|Requirement|Spec|\d+\:|\=)\b", l, re.IGNORECASE) or len(lines) <= 8

            if is_req:
                parts = clean_line.split(":", 1)
                title = parts[0].strip() if len(parts) > 1 else clean_line[:40]
                desc = parts[1].strip() if len(parts) > 1 else clean_line
                if len(desc) < 4:
                    desc = clean_line

                code = f"REQ-{req_idx:03d}"
                cat = "Safety" if any(sk in clean_line.lower() for sk in ["safety", "emergency", "stop", "shutdown", "hazard"]) else ("Electrical" if any(ek in clean_line.lower() for ek in ["volt", "amp", "power", "hz", "kw"]) else "Performance")

                dynamic_reqs.append(
                    ExtractedRequirementItem(
                        requirement_code=code,
                        title=title,
                        description=desc,
                        category=cat,
                        priority="high"
                    )
                )
                req_idx += 1

        if dynamic_reqs:
            return dynamic_reqs

        return [
            ExtractedRequirementItem(
                requirement_code="REQ-001",
                title="System Operational Requirements",
                description=text[:200] or "System operational specification.",
                category="General",
                priority="high"
            )
        ]

    def _generate_test_step_for_requirement(
        self, req: ExtractedRequirementItem, equip_evidence: list, conflicts: list
    ) -> GeneratedTestStepItem:
        """Generates grounded FAT test step instructions and acceptance criteria."""
        if conflicts:
            conf_desc = conflicts[0].description
            return GeneratedTestStepItem(
                title=f"Verify {req.title} (CONFLICT)",
                description=f"Requirement has cross-document conflict: {conf_desc}",
                procedure=f"Inspect equipment specifications and resolve conflict: {conf_desc}.",
                acceptance_criteria=f"Human review required to resolve specification conflict for {req.title}.",
                expected_result="Conflict resolved by reviewer.",
                needs_review=True,
            )

        if not equip_evidence:
            return GeneratedTestStepItem(
                title=f"Verify {req.title} (Specification Evidence Missing)",
                description="Equipment specification does not contain explicit details.",
                procedure=f"Inspect equipment specifications and operational setup for {req.title}.",
                acceptance_criteria=f"Equipment meets requirement '{req.description}'.",
                expected_result=f"Verified compliance with {req.title}.",
                needs_review=True,
            )

        formatted_evidence = "\n".join([f"Doc: {e.document_name} (Page {e.page_number or 1}) snippet: {e.content}" for e in equip_evidence])
        system_prompt = (
            "You are a Quality Assurance Test Engineer building a Factory Acceptance Test (FAT) protocol step.\n"
            "Formulate detailed procedure, acceptance criteria, and expected result grounded strictly in the provided evidence.\n"
            "Never invent values not supported by evidence.\n"
        )
        user_prompt = f"CUSTOMER REQUIREMENT:\n{req.title}: {req.description}\n\nEQUIPMENT SPECIFICATION EVIDENCE:\n{formatted_evidence}"

        try:
            step_obj, _ = llm_service.generate_structured(
                prompt=user_prompt,
                response_model=GeneratedTestStepItem,
                system_prompt=system_prompt,
                temperature=0.0,
            )
            return step_obj
        except Exception as e:
            logger.warning(f"LLM test step generation fallback for '{req.title}': {e}")
            return GeneratedTestStepItem(
                title=f"Verify {req.title}",
                procedure=f"Inspect equipment specifications and operational test setup to verify {req.title} ({req.description}).",
                acceptance_criteria=req.description,
                expected_result=f"Pass when {req.title} meets approved requirement.",
                needs_review=False,
            )

    def approve_protocol(self, db: Session, project_id: str) -> Optional[FATProject]:
        """Human review gate approval for FAT Protocol."""
        project = self.get_project(db, project_id)
        if not project:
            return None

        project.status = "approved"
        db.commit()
        db.refresh(project)
        return project

    def start_execution(self, db: Session, project_id: str) -> Optional[FATProject]:
        """Move FAT Project to in_execution status."""
        project = self.get_project(db, project_id)
        if not project:
            return None

        project.status = "in_execution"
        db.commit()
        db.refresh(project)
        return project

    def record_test_result(
        self,
        db: Session,
        step_id: str,
        actual_result: str,
        result_status: str,
        notes: Optional[str] = None,
    ) -> Optional[FATTestStep]:
        """
        Record actual test execution result.
        Auto-Deviation: If result_status == 'fail', automatically creates a DEV-001 deviation!
        """
        step = db.query(FATTestStep).filter(FATTestStep.id == step_id).first()
        if not step:
            return None

        step.actual_result = actual_result
        step.result_status = result_status
        step.notes = notes
        db.commit()

        # Automatic Deviation Creation on FAIL
        if result_status == "fail":
            existing_devs = db.query(FATDeviation).filter(FATDeviation.fat_project_id == step.fat_project_id).count()
            dev_code = f"DEV-{existing_devs + 1:03d}"

            dev = FATDeviation(
                fat_project_id=step.fat_project_id,
                test_step_id=step.id,
                deviation_number=dev_code,
                description=f"Test Step '{step.title}' FAILED. Actual Result: '{actual_result}'. Expected: '{step.expected_result}'.",
                severity="high",
                status="open",
                owner="engineer",
            )
            db.add(dev)
            db.commit()
            logger.info(f"Auto-created deviation {dev_code} for failed test step {step_id}")

        db.refresh(step)
        return step

    def add_attachment(
        self,
        db: Session,
        step_id: str,
        file_name: str,
        storage_path: str,
        content_type: str = "image/png",
        file_size: int = 0,
    ) -> FATTestResultAttachment:
        """Attach photo or file to test result."""
        att = FATTestResultAttachment(
            test_step_id=step_id,
            file_name=file_name,
            storage_path=storage_path,
            content_type=content_type,
            file_size=file_size,
        )
        db.add(att)
        db.commit()
        db.refresh(att)
        return att

    def resolve_deviation(
        self, db: Session, deviation_id: str, resolution: str, status: str = "resolved"
    ) -> Optional[FATDeviation]:
        """Resolve a deviation."""
        dev = db.query(FATDeviation).filter(FATDeviation.id == deviation_id).first()
        if not dev:
            return None

        dev.resolution = resolution
        dev.status = status
        db.commit()
        db.refresh(dev)
        return dev

    def add_signoff(
        self, db: Session, project_id: str, role: str, representative_name: str, signature_data: Optional[str] = None
    ) -> FATSignoff:
        """Add supplier or customer representative sign-off."""
        sign = FATSignoff(
            fat_project_id=project_id,
            role=role,
            representative_name=representative_name,
            signature_data=signature_data,
        )
        db.add(sign)
        db.commit()
        db.refresh(sign)

        # Check if both supplier and customer signoffs exist -> set status completed
        all_signoffs = db.query(FATSignoff).filter(FATSignoff.fat_project_id == project_id).all()
        roles = set(s.role for s in all_signoffs)
        if "supplier" in roles and "customer" in roles:
            project = self.get_project(db, project_id)
            if project:
                project.status = "completed"
                db.commit()

        return sign

    def export_protocol_pdf(self, db: Session, project_id: str) -> bytes:
        """
        Generates and exports final record copy PDF for the FAT Protocol.
        Includes Cover Page, Requirement Summary, Test Procedures, Actual Results, Attachment Photos, Deviations Log, Traceability Matrix, and Sign-offs.
        """
        project = self.get_project(db, project_id)
        if not project:
            raise ValueError(f"FAT Project '{project_id}' not found.")

        requirements = db.query(FATRequirement).filter(FATRequirement.fat_project_id == project_id).all()
        test_steps = db.query(FATTestStep).filter(FATTestStep.fat_project_id == project_id).order_by(FATTestStep.step_number).all()
        deviations = db.query(FATDeviation).filter(FATDeviation.fat_project_id == project_id).all()
        signoffs = db.query(FATSignoff).filter(FATSignoff.fat_project_id == project_id).all()

        # Build PDF text document
        lines = []
        lines.append("================================================================================")
        lines.append(f" FACTORY ACCEPTANCE TEST (FAT) & COMMISSIONING PROTOCOL")
        lines.append(f" PROJECT: {project.name}")
        lines.append(f" STATUS: {project.status.upper()}")
        lines.append(f" GENERATED AT: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
        lines.append("================================================================================")
        lines.append("")
        lines.append("1. PROJECT INFORMATION")
        lines.append(f"   Project Name: {project.name}")
        lines.append(f"   Description:  {project.description or 'N/A'}")
        lines.append(f"   Created By:   {project.created_by or 'Engineer'}")
        lines.append("")

        lines.append("2. CUSTOMER REQUIREMENTS & TRACEABILITY MATRIX")
        lines.append("   " + "-" * 74)
        lines.append(f"   {'REQ CODE':<10} | {'TITLE':<25} | {'TEST STEP':<15} | {'STATUS':<10}")
        lines.append("   " + "-" * 74)
        for req in requirements:
            linked_steps = ", ".join([ts.title.split(" - ")[0] for ts in req.test_steps]) or "NONE"
            lines.append(f"   {req.requirement_code:<10} | {req.title[:25]:<25} | {linked_steps:<15} | {req.status.upper():<10}")
        lines.append("")

        lines.append("3. FAT TEST PROCEDURES & RESULTS")
        for ts in test_steps:
            lines.append("   " + "-" * 74)
            lines.append(f"   {ts.title.upper()} [{ts.result_status.upper()}]")
            lines.append(f"   Procedure:           {ts.procedure}")
            lines.append(f"   Acceptance Criteria: {ts.acceptance_criteria}")
            lines.append(f"   Expected Result:     {ts.expected_result}")
            lines.append(f"   Actual Result:       {ts.actual_result or 'Not Executed Yet'}")
            if ts.notes:
                lines.append(f"   Notes:               {ts.notes}")
            if ts.attachments:
                lines.append(f"   Attached Photos:     {len(ts.attachments)} photo(s)")
            lines.append("")

        lines.append("4. DEVIATION LOG")
        if not deviations:
            lines.append("   No deviations recorded.")
        else:
            for dev in deviations:
                lines.append(f"   [{dev.deviation_number}] Severity: {dev.severity.upper()} | Status: {dev.status.upper()}")
                lines.append(f"   Description: {dev.description}")
                if dev.resolution:
                    lines.append(f"   Resolution:  {dev.resolution}")
                lines.append("")

        lines.append("5. REQUISITE SIGN-OFFS & APPROVAL")
        for s in signoffs:
            lines.append(f"   Role: {s.role.upper()} | Name: {s.representative_name} | Signed: {s.signed_at}")
        if not signoffs:
            lines.append("   Pending formal sign-offs.")

        lines.append("")
        lines.append("================================================================================")
        lines.append(" END OF APPROVED FAT PROTOCOL RECORD COPY")
        lines.append("================================================================================")

        pdf_bytes = self._build_pdf_binary(project.name, lines)
        project.status = "exported"
        db.commit()
        return pdf_bytes

    def _build_pdf_binary(self, title: str, text_lines: List[str]) -> bytes:
        """Generates a valid %PDF-1.4 binary document stream."""
        content_stream_lines = ["BT", "/F1 9 Tf", "40 750 Td", "12 TL"]
        for l in text_lines:
            safe_l = l.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            content_stream_lines.append(f"({safe_l}) '")
        content_stream_lines.append("ET")
        stream_data = "\n".join(content_stream_lines).encode("utf-8")
        
        pdf_objects = []
        pdf_objects.append(b"%PDF-1.4\n")
        pdf_objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
        pdf_objects.append(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
        pdf_objects.append(b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n")
        pdf_objects.append(f"4 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("utf-8") + stream_data + b"\nendstream\nendobj\n")
        pdf_objects.append(b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n")
        
        xref_offset = sum(len(o) for o in pdf_objects)
        xref = [b"xref\n0 6\n0000000000 65535 f \n"]
        offset = len(pdf_objects[0])
        for i in range(1, 6):
            xref.append(f"{offset:010d} 00000 n \n".encode("utf-8"))
            offset += len(pdf_objects[i])
            
        trailer = f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode("utf-8")
        return b"".join(pdf_objects) + b"".join(xref) + trailer


# Singleton instance
fat_service = FATService()
