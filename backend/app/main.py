import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.core.config import settings
from app.core.logging import setup_logging
from app.api.router import api_router
from app.api.endpoints.health import router as health_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifespan events."""
    # 1. Initialize Loguru Logging
    setup_logging()
    logger.info(f"Starting {settings.PROJECT_NAME} v{settings.VERSION}")
    logger.info(f"Upload directory target: {os.path.abspath(settings.UPLOAD_DIRECTORY)}")
    
    # 2. Run Database Migrations & Schema Verification
    try:
        from alembic.config import Config
        from alembic import command
        alembic_cfg = Config("alembic.ini")
        command.upgrade(alembic_cfg, "head")
        logger.info("Database migrations applied successfully.")
    except Exception as e:
        logger.error(f"Failed to apply database migrations: {e}")

    try:
        from app.core.database import engine
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE fat_projects ADD COLUMN IF NOT EXISTS research_run_id VARCHAR REFERENCES research_runs(id) ON DELETE SET NULL;"))
            conn.execute(text("ALTER TABLE fat_projects ADD COLUMN IF NOT EXISTS research_run_ids JSONB DEFAULT '[]'::jsonb;"))
            conn.commit()
        logger.info("Database schema columns verified (fat_projects.research_run_ids).")
    except Exception as err:
        logger.warning(f"Database column verification notice: {err}")

    # 3. Recover Interrupted Research Runs (Phase 6)
    try:
        from app.core.database import SessionLocal
        from app.services.research_service import research_service
        db = SessionLocal()
        count = research_service.recover_interrupted_runs(db)
        db.close()
        if count > 0:
            logger.info(f"Triggered startup recovery for {count} interrupted research run(s).")
    except Exception as e:
        logger.error(f"Failed to trigger startup research recovery: {e}")

    yield
    
    logger.info(f"Shutting down {settings.PROJECT_NAME}")


# Initialize FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="SuperDocs AI Research Assistant Backend API with FastAPI, Pydantic v2 & Loguru",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Root level GET /health endpoint requirement
app.include_router(health_router)

# Mount /api router prefix
app.include_router(api_router, prefix=settings.API_V1_STR)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
