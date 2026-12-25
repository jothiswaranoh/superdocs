# SuperDocs AI Assistant — Factory Acceptance Test (FAT) Protocol Builder

`superdocs-ai-assistant` is an enterprise AI assistant and Factory Acceptance Test (FAT) Protocol Builder for equipment builders and systems integrators.

---

## 🌟 Implemented Phases & Capabilities

- **Phase 1–3**: Document upload, PostgreSQL storage, PDF/DOCX/TXT chunk parsing with page/section provenance, pgvector semantic search.
- **Phase 4**: LangGraph 4-node AI Research Analyst agent (`retrieve`, `analyze`, `generate`, `validate`).
- **Phase 5**: Item-level human review gate (approving/rejecting individual claims before result commitment).
- **Phase 6**: Checkpointing, startup recovery scan, and resumable research runs (`SELECT ... FOR UPDATE SKIP LOCKED`).
- **Phase 7**: Real Model Context Protocol (MCP) server exposing machine tools via JSON-RPC 2.0 and REST API with audit logging.
- **Phase 8**: Document fact extraction, value normalization (`50 kW` vs `50 kilowatts`), $O(n)$ candidate matching conflict detection engine, Conflict Center UI, and MCP tools.
- **Phase 9**: Configurable compliance & rule evaluation engine, data-driven rules (Equipment Safety Checklist), rule versioning, evidence-first evaluation, prompt injection protection.
- **FINAL PHASE (Phase 10)**: Factory Acceptance Test (FAT) Protocol Builder:
  - Equipment specification & customer requirement extraction.
  - Numbered test step generation with procedures, acceptance criteria, and expected results.
  - Dynamic Requirement-to-Test Traceability Matrix.
  - Coverage validation (detecting uncovered requirements).
  - Human review gate.
  - Execution interface with actual result recording, photo attachments, auto-deviation logging on `FAIL` (`DEV-001`), and sign-off blocks.
  - Final Record Copy PDF Export.

---

## 🚀 Quick Start (Docker Compose)

```bash
git clone https://github.com/jothiswaranoh/superdocs.git
cd superdocs

# Set OPENAI_API_KEY, SEED_ADMIN_PASSWORD and SEED_USER_PASSWORD in .env
cp .env.example .env

# Run with Docker Compose
docker compose up --build
```

- **Frontend**: [http://localhost:5173](http://localhost:5173)
- **Backend API**: [http://localhost:8000](http://localhost:8000)
- **Swagger Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **MCP Server RPC**: [http://localhost:8000/api/mcp/rpc](http://localhost:8000/api/mcp/rpc)

---

## 🧪 Running Automated Tests

Run backend unit tests inside container:

```bash
docker exec superdocs-backend pytest /app/tests -v
```

Tests run without requiring a live paid model API key!

---

## 🎬 End-to-End FAT Demo Scenario

1. Open [http://localhost:5173](http://localhost:5173).
2. Upload equipment spec (`01_equipment_spec_v1.pdf`) and customer requirements (`03_compliance_checklist.txt`).
3. Click **FAT Protocol Builder** top tab.
4. Click **New FAT Project** and enter project name: `"Equipment FAT — Demo Project"`.
5. Click **Generate FAT Protocol**.
6. Inspect the dynamic **Requirement-to-Test Traceability Matrix** (`REQ-001` -> `TEST-001`, `REQ-002` -> `TEST-002`...).
7. Click **Approve Protocol (Human Review Gate)**.
8. Execute test steps:
   - For `TEST-001`: enter actual result `"55 kW"`, click **PASS**. Attach a result photo.
   - For `TEST-002`: enter actual result `"410V"`, click **FAIL**. Observe automatic creation of deviation **`DEV-001`** in the Deviations Log!
9. Click **Resolve** on `DEV-001`.
10. Enter **Supplier Representative** name and **Customer Representative** name, then click **Sign**.
11. Click **Export Final Record Copy PDF** to download the complete, approved FAT protocol document.
