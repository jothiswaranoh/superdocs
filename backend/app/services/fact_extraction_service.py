import re
from typing import List, Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from loguru import logger

from app.models.fact import DocumentFact
from app.models.document_chunk import DocumentChunk
from app.models.document import Document
from app.services.llm_service import llm_service


class ExtractedFactItem(BaseModel):
    subject: str = Field(description="The entity or domain subject (e.g. equipment, contract, payment, motor).")
    attribute: str = Field(description="The attribute being specified (e.g. motor_capacity, payment_terms, voltage, emergency_stop).")
    value: str = Field(description="The exact literal value string from document (e.g. 50 kW, 30 days, 415V, required).")
    unit: Optional[str] = Field(default=None, description="The unit if applicable (e.g. kW, days, V, USD).")
    fact_type: str = Field(default="quantity", description="Type: quantity, duration, monetary, requirement, date, status, specification.")
    confidence: float = Field(default=1.0, description="Extraction confidence score 0.0 to 1.0.")


class FactListResponse(BaseModel):
    facts: List[ExtractedFactItem] = Field(default_factory=list)


def normalize_fact_value(value_str: str, unit: Optional[str] = None) -> Tuple[Optional[float], Optional[str]]:
    """
    Normalizes text values into comparative numerical floats and standard unit strings.
    Examples:
      "50 kW" -> (50.0, "kW")
      "50 kilowatts" -> (50.0, "kW")
      "30 days" -> (30.0, "days")
      "thirty days" -> (30.0, "days")
      "415V" -> (415.0, "V")
      "2026-09-01" -> (20260901.0, "date")
      "required" -> (1.0, "bool")
      "optional" -> (0.0, "bool")
    """
    if not value_str:
        return None, unit

    text = value_str.strip().lower()

    # Boolean / Requirement normalization
    if text in ("required", "mandatory", "yes", "true", "enabled"):
        return 1.0, "bool"
    if text in ("optional", "no", "false", "disabled", "not required"):
        return 0.0, "bool"

    # Number word replacement
    word_map = {
        "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
        "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
        "ten": "10", "twenty": "20", "thirty": "30", "forty": "40", "fifty": "50",
        "seventy five": "75", "seventy-five": "75",
    }
    for w, num in word_map.items():
        if w in text:
            text = text.replace(w, num)

    # Unit canonicalization
    detected_unit = unit
    if not detected_unit:
        if "kw" in text or "kilowatt" in text:
            detected_unit = "kW"
        elif "v" in text or "volt" in text:
            detected_unit = "V"
        elif "day" in text:
            detected_unit = "days"
        elif "month" in text:
            detected_unit = "months"
        elif "$" in text or "usd" in text:
            detected_unit = "USD"

    # Date normalization YYYY-MM-DD
    date_match = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", text)
    if date_match:
        y, m, d = date_match.groups()
        val_float = float(f"{y}{int(m):02d}{int(d):02d}")
        return val_float, "date"

    # Extract floating number
    num_match = re.search(r"[-+]?\d*\.\d+|\d+", text)
    if num_match:
        try:
            return float(num_match.group(0)), detected_unit or unit
        except ValueError:
            pass

    return None, detected_unit or unit


class FactExtractionService:
    """Service for extracting, normalizing, and persisting structured facts from document chunks."""

    def extract_facts_from_text(self, text: str, document_name: str) -> List[ExtractedFactItem]:
        """Extract structured facts from text content using LLM structured generation."""
        if not text or len(text.strip()) < 15:
            return []

        system_prompt = (
            "You are a meticulous Document Fact Extraction AI.\n"
            "Extract all explicit, structured factual specifications, contractual terms, requirements, quantities, dates, and measurements.\n"
            "Rules:\n"
            "1. Extract subject (e.g. equipment, motor, payment, voltage, emergency_stop).\n"
            "2. Extract attribute (e.g. motor_capacity, payment_terms, voltage, requirement_status).\n"
            "3. Extract exact literal value string.\n"
            "4. Never invent facts not present in text.\n"
        )
        user_prompt = f"DOCUMENT: {document_name}\n\nCONTENT:\n{text}"

        try:
            res_obj, _ = llm_service.generate_structured(
                prompt=user_prompt,
                response_model=FactListResponse,
                system_prompt=system_prompt,
                temperature=0.0,
            )
            return res_obj.facts
        except Exception as e:
            logger.warning(f"LLM fact extraction failed for {document_name}: {e}. Using regex fallback.")
            return self._heuristic_fact_extraction(text)

    def _heuristic_fact_extraction(self, text: str) -> List[ExtractedFactItem]:
        """Fallback pattern-matching fact extraction for resilient processing."""
        facts = []
        # Pattern 1: Motor capacity (e.g., 50 kW, 75 kW)
        motor_match = re.search(r"motor\s+(?:capacity|rating|power)?\s*(?:is|of|=|:)?\s*(\d+\s*(?:kW|kilowatts|hp))", text, re.I)
        if motor_match:
            val = motor_match.group(1).strip()
            facts.append(ExtractedFactItem(
                subject="equipment",
                attribute="motor_capacity",
                value=val,
                unit="kW",
                fact_type="quantity",
                confidence=0.9,
            ))

        # Pattern 2: Payment terms (e.g., 30 days, 45 days)
        pay_match = re.search(r"payment\s+(?:due|terms|period)?\s*(?:within|is|=|:)?\s*(\d+\s*days)", text, re.I)
        if pay_match:
            val = pay_match.group(1).strip()
            facts.append(ExtractedFactItem(
                subject="payment",
                attribute="payment_terms",
                value=val,
                unit="days",
                fact_type="duration",
                confidence=0.9,
            ))

        # Pattern 3: Voltage (e.g., 415V, 415 V)
        volt_match = re.search(r"(\d+\s*V(?:olts)?)\s*(?:supply|voltage|power)?", text, re.I)
        if volt_match:
            val = volt_match.group(1).strip()
            facts.append(ExtractedFactItem(
                subject="equipment",
                attribute="voltage",
                value=val,
                unit="V",
                fact_type="quantity",
                confidence=0.9,
            ))

        return facts

    def extract_and_store_facts(
        self,
        db: Session,
        document_id: str,
        chunk_id: str,
        document_name: str,
        content: str,
        page_number: Optional[int] = None,
        section: Optional[str] = None,
    ) -> List[DocumentFact]:
        """Extract structured facts from chunk content and persist to database with full provenance."""
        from app.models.document import Document
        parent_doc = db.query(Document).filter(Document.id == document_id).first()
        if not parent_doc:
            logger.warning(f"[FactExtraction] Document '{document_id}' not found in DB. Skipping fact extraction.")
            return []

        extracted_items = self.extract_facts_from_text(content, document_name)
        persisted_facts = []

        for item in extracted_items:
            try:
                norm_val, norm_unit = normalize_fact_value(item.value, item.unit)

                # Avoid exact duplicate fact insertion for same chunk
                existing = (
                    db.query(DocumentFact)
                    .filter(
                        DocumentFact.chunk_id == chunk_id,
                        DocumentFact.subject == item.subject.lower(),
                        DocumentFact.attribute == item.attribute.lower(),
                    )
                    .first()
                )
                if existing:
                    existing.value = item.value
                    existing.normalized_value = norm_val
                    existing.unit = norm_unit or item.unit
                    db.commit()
                    persisted_facts.append(existing)
                    continue

                fact = DocumentFact(
                    document_id=document_id,
                    chunk_id=chunk_id,
                    document_name=document_name,
                    subject=item.subject.lower().strip(),
                    attribute=item.attribute.lower().strip(),
                    value=item.value.strip(),
                    normalized_value=norm_val,
                    unit=norm_unit or item.unit,
                    fact_type=item.fact_type,
                    confidence=item.confidence,
                    source_text=content[:500],
                    page_number=page_number,
                    section=section,
                )
                db.add(fact)
                db.commit()
                db.refresh(fact)
                persisted_facts.append(fact)
            except Exception as e:
                db.rollback()
                logger.warning(f"Failed to persist fact for chunk {chunk_id}: {e}")
            persisted_facts.append(fact)

        return persisted_facts

    def extract_facts_for_document(self, db: Session, document_id: str) -> List[DocumentFact]:
        """Process all chunks of a document to extract and persist structured facts."""
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            return []

        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).all()
        all_facts = []

        for chunk in chunks:
            facts = self.extract_and_store_facts(
                db,
                document_id=doc.id,
                chunk_id=chunk.id,
                document_name=doc.filename,
                content=chunk.content,
                page_number=chunk.page_number,
                section=chunk.section,
            )
            all_facts.extend(facts)

        logger.info(f"Extracted {len(all_facts)} fact(s) for document {doc.filename} ({document_id})")
        return all_facts


# Singleton instance
fact_extraction_service = FactExtractionService()
