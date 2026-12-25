import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application Settings managed via Environment Variables."""
    
    PROJECT_NAME: str = "SuperDocs AI Assistant"
    API_V1_STR: str = "/api"
    VERSION: str = "1.0.0"
    
    # API Keys & Third Party Config
    OPENAI_API_KEY: str = ""
    SUPERDOCS_API_KEY: str = ""
    SUPERDOCS_BASE_URL: str = "https://api.superdocs.ai"
    MCP_SERVER_URL: str = "http://localhost:8001"
    
    # Demo accounts, created at startup only when a password is set
    SEED_ADMIN_PASSWORD: str = ""
    SEED_USER_PASSWORD: str = ""

    # Storage Config
    UPLOAD_DIRECTORY: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 50
    DATABASE_URL: str = "postgresql+psycopg2://superdocs_user:superdocs_pass@localhost:5432/superdocs"

    # Embedding / Vector Search Config
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMENSION: int = 1536
    EMBEDDING_TOP_K: int = 10
    SIMILARITY_THRESHOLD: float = 0.70

    # LLM Service Config
    LLM_PROVIDER: str = "openai"
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str = ""
    
    # CORS Configuration
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )


settings = Settings()
