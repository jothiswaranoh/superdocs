from fastapi import APIRouter
from app.api.endpoints import (
    health,
    auth,
    users,
    upload,
    jobs,
    documents,
    analyze,
    summarize,
    action_items,
    superdocs_ai,
    project_report,
    reports,
    chat,
    agent,
)

api_router = APIRouter()

# Include endpoint sub-routers
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(upload.router)
api_router.include_router(jobs.router)
api_router.include_router(documents.router)
api_router.include_router(analyze.router)
api_router.include_router(summarize.router)
api_router.include_router(action_items.router)
api_router.include_router(superdocs_ai.router)
api_router.include_router(project_report.router)
api_router.include_router(reports.router)
api_router.include_router(chat.router)
api_router.include_router(agent.router)
