# Development Guide

This guide outlines how to set up the SuperDocs AI Assistant for local development and the recommended workflows.

## Prerequisites
- **Node.js** >= 18
- **Python** >= 3.12
- **Docker** & **Docker Compose** (optional, but recommended)

## Containerized Setup (Docker Compose)

The easiest way to get started is by running the entire stack using Docker Compose. This ensures environment parity and handles all dependencies automatically.

```bash
# From the root of superdocs-ai-assistant/
docker-compose up --build
```
- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000`
- Swagger Docs: `http://localhost:8000/docs`

## Manual Local Setup

If you prefer to run the services directly on your host machine for debugging or development:

### 1. Backend Setup

```bash
cd backend

# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install requirements
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env

# Run the server with hot-reload
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start the Vite development server
npm run dev
```

## Adding New Features

### Frontend
- **UI Components**: Use the existing `shadcn/ui` primitives in `frontend/src/components/ui/`. If you need a new primitive, ensure it matches the glassmorphism styling defined in `index.css`.
- **Data Fetching**: Use TanStack Query hooks located in `frontend/src/hooks/`. Add new Axios service calls to `frontend/src/services/`.

### Backend
- **New Endpoints**: Add new routes in `backend/app/api/endpoints/` and register them in `backend/app/api/router.py`.
- **Data Models**: Define any new Pydantic models in `backend/app/schemas/` to ensure strict validation.
- **Logic**: Keep business logic out of the routers. Implement it in `backend/app/services/`.
