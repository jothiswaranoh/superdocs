# System Architecture

The **SuperDocs AI Assistant** is a full-stack web application designed for document indexing, AI-powered semantic research, and Model Context Protocol (MCP) integrations.

## High-Level Architecture

```mermaid
graph TD
    Client[Web Browser] -->|HTTP / REST| API[FastAPI Backend]
    API --> DB[(Database / Storage)]
    API --> AI[AI Models / SuperDocs API]
    API --> MCP[MCP Servers]
```

## Frontend Architecture

The frontend is a **Single Page Application (SPA)** built with:
- **React 19 & TypeScript**: Provides a robust, type-safe UI component model.
- **Vite**: Used for lightning-fast HMR (Hot Module Replacement) and optimized production builds.
- **Tailwind CSS & shadcn/ui**: Used for styling. The application follows a modern glassmorphism aesthetic.
- **TanStack Query (React Query)**: Handles all asynchronous state management, caching, and background data synchronization.
- **React Router**: Manages client-side routing across pages like Dashboard, Documents, Chat, Reports, and Settings.

## Backend Architecture

The backend is built with **FastAPI** (Python 3.12+), providing high performance and auto-generated OpenAPI documentation.

### Core Components
1. **API Routers (`app/api/endpoints/`)**: Distinct modular routers handling different domains:
   - Authentication & Users (`auth.py`, `users.py`)
   - Document Management (`documents.py`, `upload.py`)
   - AI & Analysis (`analyze.py`, `chat.py`, `summarize.py`, `agent.py`)
   - Reporting (`reports.py`, `project_report.py`)
2. **Services (`app/services/`)**: Contains the core business logic, separating it from the HTTP transport layer.
3. **Schemas (`app/schemas/`)**: Pydantic v2 models that strictly define and validate the shape of request and response payloads.
4. **MCP Integration (`app/mcp/`)**: Connects to Model Context Protocol servers to dynamically extend AI capabilities with external tools.

## Data Flow

1. **Uploads**: Users upload documents via the React frontend. The file is sent via `multipart/form-data` to the FastAPI backend, where it is persisted to the `uploads/` directory and queued for processing (generating a Job ID).
2. **AI Chat & Analysis**: When a user queries the AI, the frontend sends the prompt to the backend. The backend constructs the context using retrieved document metadata and communicates with the underlying LLM/SuperDocs API to stream or return the response.
