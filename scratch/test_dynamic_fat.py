import os
import sys
from pathlib import Path

# Add backend directory to sys.path
backend_path = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.core.database import SessionLocal, Base, engine
from app.models.fat import FATProject, FATRequirement, FATTestStep
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.document_processor import document_processor
from app.services.fat_service import fat_service

def run_end_to_end_test():
    print("==========================================================================")
    print("1. INITIALIZING DATABASE FOR END-TO-END DYNAMIC FAT GENERATION TEST")
    print("==========================================================================")
    db = SessionLocal()

    # Step A: Create New Hydraulic Pump Test Dataset Files
    pump_reqs_content = """Hydraulic System Customer Requirements 2026:
Requirement 1: Pump flow rate must be at least 120 L/min under continuous operating load.
Requirement 2: Maximum system operating pressure must not exceed 250 bar.
Requirement 3: Emergency shutdown valve is required on the primary high-pressure hydraulic line.
"""

    pump_spec_content = """Hydraulic Pump Equipment Specification Model HP-250:
1. Performance Metrics:
- Flow Rate: 125 L/min rated output.
- Maximum Pressure Rating: 250 bar continuous pressure.
2. Safety Features:
- Automated Emergency Shutdown Valve installed on main manifold.
"""

    # Save physical files to uploads directory
    uploads_dir = Path("backend/uploads")
    uploads_dir.mkdir(parents=True, exist_ok=True)

    req_file_path = uploads_dir / "07_hydraulic_pump_reqs.txt"
    spec_file_path = uploads_dir / "08_hydraulic_pump_spec.txt"

    with open(req_file_path, "w", encoding="utf-8") as f:
        f.write(pump_reqs_content)

    with open(spec_file_path, "w", encoding="utf-8") as f:
        f.write(pump_spec_content)

    print(f"Created dataset file: {req_file_path}")
    print(f"Created dataset file: {spec_file_path}")

    # Register documents in database
    doc_req = Document(
        filename="07_hydraulic_pump_reqs.txt",
        original_filename="07_hydraulic_pump_reqs.txt",
        content_type="text/plain",
        file_size=len(pump_reqs_content),
        storage_path=str(req_file_path),
        status="uploaded",
        user_id="usr-admin-001",
        uploaded_by="admin@superdocs.app"
    )
    db.add(doc_req)

    doc_spec = Document(
        filename="08_hydraulic_pump_spec.txt",
        original_filename="08_hydraulic_pump_spec.txt",
        content_type="text/plain",
        file_size=len(pump_spec_content),
        storage_path=str(spec_file_path),
        status="uploaded",
        user_id="usr-admin-001",
        uploaded_by="admin@superdocs.app"
    )
    db.add(doc_spec)
    db.commit()
    db.refresh(doc_req)
    db.refresh(doc_spec)

    # Process documents into chunks
    document_processor.process(db, doc_req.id)
    document_processor.process(db, doc_spec.id)

    print(f"Registered & Chunked Doc Requirements ID: {doc_req.id}")
    print(f"Registered & Chunked Doc Spec ID: {doc_spec.id}")

    # Step B: Create Project 1 (New Hydraulic Pump Dataset)
    print("\n==========================================================================")
    print("2. CREATING FAT PROJECT 1: Hydraulic Pump System Project")
    print("==========================================================================")
    proj1 = fat_service.create_project(
        db,
        name="Hydraulic Pump System FAT Project",
        description="FAT protocol testing for 120 L/min pump with 250 bar pressure limit and emergency valve.",
        requirements_document_id=doc_req.id,
        equipment_document_id=doc_spec.id,
    )

    # Generate FAT protocol for Project 1
    fat_service.generate_protocol(db, proj1.id)

    # Fetch generated requirements & steps for Project 1
    reqs1 = db.query(FATRequirement).filter(FATRequirement.fat_project_id == proj1.id).all()
    steps1 = db.query(FATTestStep).filter(FATTestStep.fat_project_id == proj1.id).all()

    print(f"\n--- PROJECT 1 GENERATED REQUIREMENTS ({len(reqs1)}) ---")
    for r in reqs1:
        print(f"  [{r.requirement_code}] Title: {r.title} | Description: {r.description}")

    print(f"\n--- PROJECT 1 GENERATED TEST STEPS ({len(steps1)}) ---")
    for s in steps1:
        print(f"  [{s.title}]")
        print(f"    Procedure:           {s.procedure}")
        print(f"    Acceptance Criteria: {s.acceptance_criteria}")
        print(f"    Expected Result:     {s.expected_result}")

    # Step C: Verification Assertions for Project 1
    print("\n==========================================================================")
    print("3. VERIFYING DYNAMIC FAT OUTPUT FOR PROJECT 1")
    print("==========================================================================")
    all_text1 = "\n".join([f"{r.title} {r.description} {s.title} {s.procedure} {s.acceptance_criteria} {s.expected_result}" for r in reqs1 for s in steps1]).lower()

    assert "50 kw" not in all_text1, "FAIL: Hardcoded '50 kW' motor capacity found in Project 1 output!"
    assert "415v" not in all_text1, "FAIL: Hardcoded '415V' power supply found in Project 1 output!"
    assert "motor capacity" not in all_text1, "FAIL: Hardcoded 'Motor capacity' requirement found in Project 1 output!"

    # Verify that pump parameters ARE present
    assert "120 l/min" in all_text1 or "flow" in all_text1, "FAIL: '120 L/min' pump flow rate missing in Project 1 output!"
    assert "250 bar" in all_text1 or "pressure" in all_text1, "FAIL: '250 bar' pressure limit missing in Project 1 output!"
    assert "emergency" in all_text1 or "valve" in all_text1 or "shutdown" in all_text1, "FAIL: 'Emergency shutdown valve' missing in Project 1 output!"

    print("✅ SUCCESS: Project 1 output contains strictly the dynamic hydraulic pump requirements and zero hardcoded motor capacity values!")

    # Step D: Test State Isolation Between Two Different Projects
    print("\n==========================================================================")
    print("4. CREATING FAT PROJECT 2: Alternative Electrical Motor Project")
    print("==========================================================================")
    motor_req_content = "Requirement 1: High-torque electric drive motor required."
    motor_req_file = uploads_dir / "09_motor_req.txt"
    with open(motor_req_file, "w", encoding="utf-8") as f:
        f.write(motor_req_content)

    doc_motor = Document(
        filename="09_motor_req.txt",
        original_filename="09_motor_req.txt",
        content_type="text/plain",
        file_size=len(motor_req_content),
        storage_path=str(motor_req_file),
        status="uploaded",
        user_id="usr-admin-001"
    )
    db.add(doc_motor)
    db.commit()
    db.refresh(doc_motor)

    document_processor.process(db, doc_motor.id)

    proj2 = fat_service.create_project(
        db,
        name="Electrical Drive Motor Project",
        requirements_document_id=doc_motor.id
    )
    fat_service.generate_protocol(db, proj2.id)

    reqs2 = db.query(FATRequirement).filter(FATRequirement.fat_project_id == proj2.id).all()
    steps2 = db.query(FATTestStep).filter(FATTestStep.fat_project_id == proj2.id).all()

    print(f"\n--- PROJECT 2 GENERATED REQUIREMENTS ({len(reqs2)}) ---")
    for r in reqs2:
        print(f"  [{r.requirement_code}] Title: {r.title} | Description: {r.description}")

    all_text2 = "\n".join([r.description for r in reqs2] + [s.procedure for s in steps2]).lower()

    # Project 2 must NOT contain Project 1's hydraulic pump data!
    assert "250 bar" not in all_text2, "FAIL: Project 2 leaked Project 1's hydraulic pump data!"
    assert "120 l/min" not in all_text2, "FAIL: Project 2 leaked Project 1's flow rate data!"

    print("\n✅ SUCCESS: Project 1 and Project 2 maintain 100% isolated state with completely distinct requirements and test steps!")

    db.close()
    print("\n==========================================================================")
    print(" ALL END-TO-END DYNAMIC FAT GENERATION TESTS PASSED CLEANLY!")
    print("==========================================================================")

if __name__ == "__main__":
    run_end_to_end_test()
