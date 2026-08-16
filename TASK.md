# SuperDocs AI Assistant — Project Tasks & Capabilities Roadmap

## Core Capabilities Status

- [x] **Phase 1: Document Upload & Storage**
  - PostgreSQL storage, chunking, file management.
- [x] **Phase 2: Document Parsing & Provenance**
  - PDF/DOCX/TXT text extraction, chunking with page and section provenance.
- [x] **Phase 3: Semantic Retrieval & Embeddings**
  - pgvector vector similarity search with source attribution.
- [x] **Phase 4: AI Research Analyst Agent**
  - LangGraph 4-node research workflow (`retrieve`, `analyze`, `generate`, `validate`).
- [x] **Phase 5: Human Review & Approval Gate**
  - Item-level claim approval/rejection before result commitment.
- [x] **Phase 6: Checkpointing, Recovery & Resume**
  - Persistent workflow checkpoints & automatic restart recovery (`SELECT ... FOR UPDATE SKIP LOCKED`).
- [x] **Phase 7: MCP Machine Interface**
  - Real Model Context Protocol (MCP) JSON-RPC 2.0 & HTTP server with 12 tools and audit log.
- [x] **Phase 8: Document Fact Extraction & Conflict Detection**
  - Fact extraction, comparative value normalization (`50 kW` vs `50 kilowatts`), candidate matching conflict engine, Conflict Center UI, MCP tools.
- [x] **Phase 9: Configurable Compliance & Rule Evaluation Engine**
  - Data-driven rule sets (Equipment Safety Checklist), rule versioning, evidence-first evaluation, prompt injection protection, MCP tools.
- [x] **FINAL PHASE: Factory Acceptance Test (FAT) Protocol Builder**
  - End-to-end FAT commissioning protocol builder, equipment spec + customer requirements extraction, numbered test step generation, dynamic requirement-to-test traceability matrix, coverage validation, test result execution, photo attachments, auto-deviation creation on `FAIL` (`DEV-001`), supplier & customer sign-offs, final record copy PDF export.
