# API Reference

The backend exposes a REST API powered by FastAPI. When running locally, you can access the interactive Swagger documentation at `http://localhost:8000/docs`.

## Core Endpoints

### 1. System Health
- **`GET /health`**
  - **Description**: Returns the system status and checks connectivity for underlying services.
  - **Response**: `{"status": "ok", "version": "1.0.0"}`

### 2. Document Management
- **`POST /api/upload`**
  - **Description**: Uploads a file via `multipart/form-data`. The file is saved to the disk and queued for asynchronous processing.
  - **Response**: `{"job_id": "job-12345", "filename": "example.pdf"}`

- **`GET /api/documents`**
  - **Description**: Retrieves the library of imported documents and their metadata (tags, status, upload date).

### 3. Job Tracking
- **`GET /api/jobs/{job_id}`**
  - **Description**: Polls the status of an asynchronous processing job (like document indexing or report generation).
  - **Response**: `{"job_id": "job-12345", "status": "completed", "progress": 100}`

### 4. AI & Analysis
- **`POST /api/chat`**
  - **Description**: Interacts with the AI research assistant.
  - **Payload**: `{"message": "Summarize the key points of the uploaded document.", "context": [...]}`
  
- **`POST /api/analyze`**
  - **Description**: Triggers a deeper semantic analysis of the selected document library.

### 5. Reports
- **`GET /api/reports`**
  - **Description**: Lists all generated executive research briefs and reports.
- **`POST /api/project-report`**
  - **Description**: Generates a comprehensive project report based on the provided parameters.
