# SuperDocs AI Research Assistant - Project Scaffold

`superdocs-ai-assistant` is a modern full-stack web application scaffold for document indexing, AI-powered semantic research, and Model Context Protocol (MCP) integrations.

---

## 🌟 Key Features & Tech Stack

### Frontend
- **React 19** & **TypeScript** with Vite for ultra-fast HMR and building.
- **Tailwind CSS** & **shadcn/ui** design patterns with sleek glassmorphism aesthetic and responsive dark theme.
- **React Router v6/v7** for single-page client routing.
- **TanStack Query v5** for declarative data fetching, caching, and state management.
- **Axios** HTTP client pre-configured with base URL proxying.
- **Pages**:
  - **Dashboard (Home)**: High-level metrics (`Total Documents`, `Collections`, `Reports Generated`, `AI Tasks`), recent system activity logs, and quick launch cards.
  - **Import Documents**: Drag-and-drop file upload interface with upload queue progress tracking (`POST /api/upload`).
  - **Documents**: Filterable document library with tag pills, search bar, and detailed document metadata modal (`GET /api/documents`).
  - **AI Chat**: Contextual AI research assistant chat UI with prompt suggestions and cited document sources.
  - **Reports**: Executive research brief generator and report viewer with export options.
  - **Settings**: Configuration panel for API keys (`OPENAI_API_KEY`, `SUPERDOCS_API_KEY`), MCP server URL, and upload directory settings.

### Backend
- **FastAPI** on **Python 3.12+** with **Uvicorn**.
- **Pydantic v2** for strict data validation and API response contracts.
- **Loguru** for structured, colorized terminal and background logging.
- **CORS Middleware** configured for local development.
- **Endpoints**:
  - `GET /health` (System status and service connectivity check)
  - `POST /api/upload` (Multipart file upload with disk persistence & job ID generation)
  - `GET /api/jobs/{job_id}` (Asynchronous processing job status and progress tracking)
  - `GET /api/documents` (Document library retrieval with mock metadata)

---

## 📁 Project Directory Structure

```
superdocs-ai-assistant/
├── frontend/
│   ├── public/
│   │   └── favicon.svg
│   ├── src/
│   │   ├── components/
│   │   │   ├── ui/               # Reusable UI primitives (Button, Card, Badge, Input, Modal, Progress)
│   │   │   ├── Header.tsx        # Navbar with search & backend health pill
│   │   │   └── Sidebar.tsx       # Collapsible navigation menu
│   │   ├── pages/
│   │   │   ├── HomePage.tsx      # Dashboard metrics & active activity
│   │   │   ├── ImportPage.tsx    # Drag-and-drop file import
│   │   │   ├── DocumentsPage.tsx # Filterable document library
│   │   │   ├── ChatPage.tsx      # AI research chat interface
│   │   │   ├── ReportsPage.tsx   # Research reports & synthesis
│   │   │   └── SettingsPage.tsx  # API & service configurations
│   │   ├── layouts/
│   │   │   └── DashboardLayout.tsx # Responsive app shell
│   │   ├── hooks/                # TanStack query hooks (useHealth, useDocuments, useUpload)
│   │   ├── services/             # Axios API client setup
│   │   ├── types/                # TypeScript interfaces
│   │   ├── App.tsx               # App routing & query provider
│   │   ├── index.css             # Tailwind setup & glassmorphism utilities
│   │   └── main.tsx              # DOM entrypoint
│   ├── Dockerfile
│   ├── package.json
│   └── vite.config.ts
│
├── backend/
│   ├── app/
│   │   ├── api/                  # FastAPI routers & endpoints
│   │   │   ├── endpoints/
│   │   │   │   ├── health.py
│   │   │   │   ├── upload.py
│   │   │   │   ├── jobs.py
│   │   │   │   └── documents.py
│   │   │   └── router.py
│   │   ├── services/             # Storage, SuperDocs & MCP service stubs
│   │   ├── schemas/              # Pydantic v2 data validation schemas
│   │   ├── mcp/                  # MCP protocol client & tool definitions
│   │   ├── core/                 # App settings (Pydantic BaseSettings) & Loguru logging
│   │   ├── utils/                # Helper functions (timestamps, file formatting)
│   │   └── main.py               # FastAPI entrypoint
│   ├── uploads/                  # Uploaded document storage directory
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
│
├── README.md
├── docker-compose.yml
└── .gitignore
```

---

## 🚀 Getting Started

### 1. Docker Compose (Recommended)

To run both backend and frontend in containerized local development mode:

```bash
# Clone or navigate to the repository
cd superdocs-ai-assistant

# Start containers with Docker Compose
docker-compose up --build
```

- **Frontend**: Accessible at [http://localhost:5173](http://localhost:5173)
- **Backend API**: Accessible at [http://localhost:8000](http://localhost:8000)
- **Interactive Swagger Docs**: Accessible at [http://localhost:8000/docs](http://localhost:8000/docs)

---

### 2. Local Development (Without Docker)

#### Prerequisites
- Node.js >= 18
- Python >= 3.12

#### Backend Setup

```bash
cd backend

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file from example
cp .env.example .env

# Run FastAPI server with Uvicorn reload
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Frontend Setup

```bash
cd frontend

# Install Node dependencies
npm install

# Start Vite development server
npm run dev
```

Visit `http://localhost:5173` in your browser.

---

## 🧪 API Verification & Testing

You can query the mock endpoints directly:

- **Health Check**:
  ```bash
  curl http://localhost:8000/health
  ```

- **Document Library List**:
  ```bash
  curl http://localhost:8000/api/documents
  ```

- **Job Status Lookup**:
  ```bash
  curl http://localhost:8000/api/jobs/job-101
  ```

- **File Upload**:
  ```bash
  curl -X POST "http://localhost:8000/api/upload" \
    -F "file=@/path/to/sample.pdf"
  ```

---

## 📜 License & Notes

Designed for **SuperDocs AI Assistant**. Ready for business logic expansion, vector database connections, and custom MCP tool execution.
