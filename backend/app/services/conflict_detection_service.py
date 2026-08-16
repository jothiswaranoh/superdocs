from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from loguru import logger

from app.models.fact import DocumentFact, DocumentConflict, conflict_facts_table


class ConflictDetectionService:
    """Service for comparing document facts, detecting contradictions, and managing conflict resolution."""

    def detect_conflicts(
        self, db: Session, subject: Optional[str] = None, attribute: Optional[str] = None
    ) -> List[DocumentConflict]:
        """
        Candidate matching comparison engine:
        Groups facts by (subject, attribute) to avoid naive O(n^2) cross-corpus comparisons.
        Detects conflicting values across different documents.
        """
        query = db.query(DocumentFact)
        if subject:
            query = query.filter(DocumentFact.subject == subject.lower().strip())
        if attribute:
            query = query.filter(DocumentFact.attribute == attribute.lower().strip())

        all_facts = query.all()

        # Group facts by (subject, attribute)
        groups: Dict[Tuple[str, str], List[DocumentFact]] = {}
        for fact in all_facts:
            key = (fact.subject, fact.attribute)
            groups.setdefault(key, []).append(fact)

        detected_conflicts = []

        for (subj, attr), group_facts in groups.items():
            # Only compare facts across distinct documents
            distinct_docs = set(f.document_id for f in group_facts)
            if len(distinct_docs) < 2:
                continue

            # Compare normalized or literal values across documents
            distinct_values = set()
            for f in group_facts:
                val_key = (f.normalized_value, f.unit) if f.normalized_value is not None else f.value.strip().lower()
                distinct_values.add(val_key)

            # If all documents agree on value -> No conflict
            if len(distinct_values) <= 1:
                continue

            # Check for ANY existing conflict for this subject and attribute
            existing_conflict = (
                db.query(DocumentConflict)
                .filter(
                    DocumentConflict.subject == subj,
                    DocumentConflict.attribute == attr,
                )
                .order_by(DocumentConflict.created_at.desc())
                .first()
            )

            val_summary = ", ".join(list(set(f.value for f in group_facts)))
            desc = f"Conflicting values detected for {subj} ({attr}): [{val_summary}]"

            if not existing_conflict:
                conflict = DocumentConflict(
                    subject=subj,
                    attribute=attr,
                    status="open",
                    severity="high",
                    description=desc,
                )
                db.add(conflict)
                db.commit()
                db.refresh(conflict)

                # Associate facts in junction table
                for f in group_facts:
                    if f not in conflict.conflicting_facts:
                        conflict.conflicting_facts.append(f)
                db.commit()
                detected_conflicts.append(conflict)
            else:
                # If existing conflict is already resolved, check if new facts are present
                if existing_conflict.status == "resolved":
                    existing_fact_ids = set(f.id for f in existing_conflict.conflicting_facts)
                    group_fact_ids = set(f.id for f in group_facts)
                    
                    # Associate any new facts without disturbing the resolved status
                    new_facts_found = False
                    for f in group_facts:
                        if f not in existing_conflict.conflicting_facts:
                            existing_conflict.conflicting_facts.append(f)
                            new_facts_found = True
                    
                    if new_facts_found:
                        db.commit()
                    detected_conflicts.append(existing_conflict)
                else:
                    # Update existing open/unresolved conflict with any new facts
                    for f in group_facts:
                        if f not in existing_conflict.conflicting_facts:
                            existing_conflict.conflicting_facts.append(f)
                    existing_conflict.description = desc
                    db.commit()
                    detected_conflicts.append(existing_conflict)

        logger.info(f"Conflict detection completed. Found/updated {len(detected_conflicts)} conflict(s).")
        return detected_conflicts

    def list_conflicts(
        self,
        db: Session,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        document_id: Optional[str] = None,
    ) -> List[DocumentConflict]:
        """List conflicts with optional filters."""
        query = db.query(DocumentConflict)
        if status:
            query = query.filter(DocumentConflict.status == status)
        if severity:
            query = query.filter(DocumentConflict.severity == severity)

        conflicts = query.all()
        if document_id:
            conflicts = [
                c for c in conflicts if any(f.document_id == document_id for f in c.conflicting_facts)
            ]
        return conflicts

    def get_conflict(self, db: Session, conflict_id: str) -> Optional[DocumentConflict]:
        """Get conflict record by ID."""
        return db.query(DocumentConflict).filter(DocumentConflict.id == conflict_id).first()

    def resolve_conflict(
        self,
        db: Session,
        conflict_id: str,
        accepted_fact_id: str,
        reviewer: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Optional[DocumentConflict]:
        """Mark conflict as resolved by explicitly accepting one fact."""
        conflict = self.get_conflict(db, conflict_id)
        if not conflict:
            return None

        # Verify accepted_fact_id belongs to the conflict
        fact_ids = set(f.id for f in conflict.conflicting_facts)
        if accepted_fact_id not in fact_ids:
            raise ValueError(f"Accepted fact '{accepted_fact_id}' does not belong to conflict '{conflict_id}'.")

        conflict.status = "resolved"
        conflict.accepted_fact_id = accepted_fact_id
        conflict.reviewer = reviewer or "user"
        conflict.reviewer_notes = notes
        conflict.resolved_at = datetime.utcnow()
        db.commit()
        db.refresh(conflict)
        logger.info(f"Conflict {conflict_id} resolved by accepting fact {accepted_fact_id}")
        return conflict

    def unresolve_conflict(
        self,
        db: Session,
        conflict_id: str,
        reviewer: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Optional[DocumentConflict]:
        """Mark conflict explicitly as unresolved."""
        conflict = self.get_conflict(db, conflict_id)
        if not conflict:
            return None

        conflict.status = "unresolved"
        conflict.accepted_fact_id = None
        conflict.reviewer = reviewer or "user"
        conflict.reviewer_notes = notes
        conflict.resolved_at = datetime.utcnow()
        db.commit()
        db.refresh(conflict)
        logger.info(f"Conflict {conflict_id} marked as unresolved")
        return conflict


# Singleton instance
conflict_detection_service = ConflictDetectionService()
