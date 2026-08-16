import os
import sys

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.core.database import SessionLocal, engine
from app.models.research_run import ResearchRun
from app.models.fat import FATProject, FATRequirement, FATTestStep
from app.services.fat_service import fat_service
from sqlalchemy import text

def run_test():
    print("==========================================================================")
    print("1. INITIALIZING DATABASE & ADDING COLUMN IF NEEDED")
    print("==========================================================================")
    db = SessionLocal()

    # Ensure research_run_id column exists
    try:
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE fat_projects ADD COLUMN IF NOT EXISTS research_run_id VARCHAR REFERENCES research_runs(id) ON DELETE SET NULL;"))
            conn.commit()
    except Exception as e:
        print(f"Column check notice: {e}")

    # Step A: Create Research Session A (Completed)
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

    # Step B: Create Research Session B (Completed)
    session_b = ResearchRun(
        question="What is the power supply requirement?",
        status="completed",
        review_status="approved",
        result={
            "answer": "Power supply requirement is 415V three-phase 50Hz.",
            "claims": [
                {"text": "Power supply must be 415V three-phase 50Hz rated.", "source_chunk_ids": ["chk-b1"]}
            ]
        }
    )
    db.add(session_b)

    # Step C: Create Research Session C (Pending / Incomplete)
    session_c = ResearchRun(
        question="What safety requirements are required?",
        status="pending",
        review_status="pending",
        result=None
    )
    db.add(session_c)
    db.commit()

    db.refresh(session_a)
    db.refresh(session_b)
    db.refresh(session_c)

    print(f"Created Session A: {session_a.id} (Status: {session_a.status})")
    print(f"Created Session B: {session_b.id} (Status: {session_b.status})")
    print(f"Created Session C: {session_c.id} (Status: {session_c.status})")

    # Step D: Test FAT Project 1 bound to Session A
    print("\n==========================================================================")
    print("2. TESTING FAT PROJECT 1 (BOUND TO SESSION A)")
    print("==========================================================================")
    proj1 = fat_service.create_project(
        db,
        name="FAT Project 1 - Session A Source",
        description="FAT Project bound strictly to Session A",
        research_run_id=session_a.id
    )
    fat_service.generate_protocol(db, proj1.id)

    reqs1 = db.query(FATRequirement).filter(FATRequirement.fat_project_id == proj1.id).all()
    steps1 = db.query(FATTestStep).filter(FATTestStep.fat_project_id == proj1.id).all()

    print(f"Project 1 bound research_run_id: {proj1.research_run_id}")
    print(f"Project 1 Extracted Requirements ({len(reqs1)}):")
    for r in reqs1:
        print(f"  [{r.requirement_code}] {r.title}: {r.description}")

    all_text1 = "\n".join([r.description for r in reqs1] + [s.procedure for s in steps1]).lower()
    assert "50 kw" in all_text1, "FAIL: Session A motor capacity missing in Project 1!"
    assert "415v" not in all_text1, "FAIL: Session B data leaked into Project 1!"
    print("✅ SUCCESS: Project 1 contains ONLY Session A's requirement (50 kW)!")

    # Step E: Test FAT Project 2 bound to Session B
    print("\n==========================================================================")
    print("3. TESTING FAT PROJECT 2 (BOUND TO SESSION B)")
    print("==========================================================================")
    proj2 = fat_service.create_project(
        db,
        name="FAT Project 2 - Session B Source",
        description="FAT Project bound strictly to Session B",
        research_run_id=session_b.id
    )
    fat_service.generate_protocol(db, proj2.id)

    reqs2 = db.query(FATRequirement).filter(FATRequirement.fat_project_id == proj2.id).all()
    steps2 = db.query(FATTestStep).filter(FATTestStep.fat_project_id == proj2.id).all()

    print(f"Project 2 bound research_run_id: {proj2.research_run_id}")
    print(f"Project 2 Extracted Requirements ({len(reqs2)}):")
    for r in reqs2:
        print(f"  [{r.requirement_code}] {r.title}: {r.description}")

    all_text2 = "\n".join([r.description for r in reqs2] + [s.procedure for s in steps2]).lower()
    assert "415v" in all_text2, "FAIL: Session B power supply missing in Project 2!"
    assert "50 kw" not in all_text2, "FAIL: Session A data leaked into Project 2!"
    print("✅ SUCCESS: Project 2 contains ONLY Session B's requirement (415V)!")

    # Step F: Test FAT Generation Prevention on Incomplete Session C
    print("\n==========================================================================")
    print("4. TESTING FAT GENERATION REJECTION ON INCOMPLETE SESSION C")
    print("==========================================================================")
    proj3 = fat_service.create_project(
        db,
        name="FAT Project 3 - Incomplete Session C",
        research_run_id=session_c.id
    )

    try:
        fat_service.generate_protocol(db, proj3.id)
        assert False, "FAIL: FAT protocol generation should have failed for incomplete research session!"
    except ValueError as ve:
        print(f"✅ SUCCESS: Caught expected validation error: '{ve}'")

    # Step G: Test Persistence and State Isolation
    print("\n==========================================================================")
    print("5. VERIFYING PERSISTENCE & ISOLATION UPON REOPENING")
    print("==========================================================================")
    reopened_p1 = fat_service.get_project(db, proj1.id)
    reopened_p2 = fat_service.get_project(db, proj2.id)

    assert reopened_p1.research_run_id == session_a.id, "FAIL: Reopened Project 1 lost research_run_id persistence!"
    assert reopened_p2.research_run_id == session_b.id, "FAIL: Reopened Project 2 lost research_run_id persistence!"
    assert reopened_p1.requirements[0].description != reopened_p2.requirements[0].description, "FAIL: Projects share requirement state!"

    print("✅ SUCCESS: Projects persist bound research_run_id and maintain 100% isolated state!")

    db.close()
    print("\n==========================================================================")
    print(" ALL RESEARCH SESSION SELECTION TESTS PASSED CLEANLY!")
    print("==========================================================================")

if __name__ == "__main__":
    run_test()
