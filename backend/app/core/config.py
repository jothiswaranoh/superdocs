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
    
    # Storage Config
    UPLOAD_DIRECTORY: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 50
    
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
