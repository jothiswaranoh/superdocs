from typing import Optional
from fastapi import Depends, HTTPException, status, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.schemas.auth import UserProfile
from app.services.auth_service import auth_service

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    token: Optional[str] = Query(None)
) -> UserProfile:
    """FastAPI Dependency: Extracts Bearer token or query token and validates user session with SuperDocs."""
    raw_token = credentials.credentials if (credentials and credentials.credentials) else token

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token missing.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = auth_service.get_current_user(raw_token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid, expired, or revoked SuperDocs authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def require_admin_role(
    current_user: UserProfile = Depends(get_current_user)
) -> UserProfile:
    """FastAPI Dependency: Enforces that the current user has 'admin' role privileges."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required to access this resource."
        )

    return current_user
