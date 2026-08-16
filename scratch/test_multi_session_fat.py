import os
import sys

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.core.database import SessionLocal, engine
from app.models.research_run import ResearchRun
from app.models.fat import FATProject, FATRequirement, FATTestStep
from app.services.fat_service import fat_service
from sqlalchemy import text

def run_multi_session_test():
    print("==========================================================================")
    print("1. INITIALIZING DATABASE & ADDING COLUMN IF NEEDED")
    print("==========================================================================")
    db = SessionLocal()

    try:
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE fat_projects ADD COLUMN IF NOT EXISTS research_run_ids JSONB;"))
            conn.commit()
    except Exception as e:
        print(f"Column notice: {e}")

    # Create Session A: Motor capacity
    session_a = ResearchRun(
        question="What is the motor capacity?",
        status="completed",
        review_status="approved",
        result={
            "answer": "Motor capacity is 50 kW continuous rating.",
            "claims": [
                {"text": "Motor capacity must be at least 50 kW continuous rating.", "source_chunk_ids": ["chk-a1"]}
            ]
        }
    )
    db.add(session_a)

    # Create Session B: Power supply
    session_b = ResearchRun(
        question="What is the power supply requirement?",
        status="completed",
        review_status="approved",
        result={
            "answer": "Power supply requirement is 415V three-phase 50Hz.",
            "claims": [
                {"text": "Power supply must be 415V three-phase 50Hz.", "source_chunk_ids": ["chk-b1"]}
            ]
        }
    )
    db.add(session_b)

    # Create Session C: Safety requirements
    session_c = ResearchRun(
        question="What safety requirements are required?",
        status="completed",
        review_status="approved",
        result={
            "answer": "Accessible emergency stop mechanism required on operator panel.",
            "claims": [
                {"text": "Accessible emergency stop mechanism required on operator panel.", "source_chunk_ids": ["chk-c1"]}
            ]
        }
    )
    db.add(session_c)

    # Create Session D: Failed Session (to verify exclusion)
    session_d = ResearchRun(
        question="What is the warranty period?",
        status="failed",
        review_status="pending",
        result=None
    )
    db.add(session_d)

    db.commit()
    db.refresh(session_a)
    db.refresh(session_b)
    db.refresh(session_c)
    db.refresh(session_d)

    print(f"Created Session A: {session_a.id} -> Motor capacity 50 kW")
    print(f"Created Session B: {session_b.id} -> Power supply 415V")
    print(f"Created Session C: {session_c.id} -> Emergency stop")
    print(f"Created Session D: {session_d.id} -> FAILED (excluded)")

    print("\n==========================================================================")
    print("2. CREATING UNIFIED FAT PROJECT SELECTING SESSIONS A + B + C")
    print("==========================================================================")
    selected_ids = [session_a.id, session_b.id, session_c.id, session_d.id]

    proj = fat_service.create_project(
        db,
        name="Unified Equipment FAT Project (A + B + C)",
        description="FAT protocol merging Session A (Motor) + Session B (Power) + Session C (Safety)",
        research_run_ids=selected_ids
    )

    fat_service.generate_protocol(db, proj.id)

    reqs = db.query(FATRequirement).filter(FATRequirement.fat_project_id == proj.id).order_by(FATRequirement.requirement_code.asc()).all()
    steps = db.query(FATTestStep).filter(FATTestStep.fat_project_id == proj.id).order_by(FATTestStep.step_number.asc()).all()

    print(f"\nSaved research_run_ids: {proj.research_run_ids}")
    print(f"Generated Requirements ({len(reqs)}):")
    for r in reqs:
        print(f"  [{r.requirement_code}] Title: {r.title} | Description: {r.description}")

    print(f"\nGenerated Test Steps ({len(steps)}):")
    for s in steps:
        print(f"  Step #{s.step_number}: {s.title}")
        print(f"    Procedure: {s.procedure[:100]}...")

    # Assertions
    assert len(reqs) == 3, f"Expected 3 merged requirements, got {len(reqs)}"
    all_req_text = " ".join([r.description for r in reqs]).lower()

    assert "50 kw" in all_req_text, "FAIL: Session A requirement (50 kW) missing!"
    assert "415v" in all_req_text, "FAIL: Session B requirement (415V) missing!"
    assert "emergency stop" in all_req_text, "FAIL: Session C requirement (Emergency stop) missing!"

    print("\n==========================================================================")
    print("3. VERIFYING PERSISTENCE & STATE RESTORATION UPON REOPENING")
    print("==========================================================================")
    reopened = fat_service.get_project(db, proj.id)
    assert set(reopened.research_run_ids) == set([session_a.id, session_b.id, session_c.id, session_d.id]), "FAIL: research_run_ids not persisted on project!"
    print(f"✅ SUCCESS: Reopened project correctly restored research_run_ids: {reopened.research_run_ids}")

    db.close()
    print("\n==========================================================================")
    print(" ALL MULTI-SESSION FAT MERGING TESTS PASSED CLEANLY!")
    print("==========================================================================")

if __name__ == "__main__":
    run_multi_session_test()
