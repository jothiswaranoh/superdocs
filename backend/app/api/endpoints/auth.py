from fastapi import APIRouter, HTTPException, Depends, status
from loguru import logger
from app.schemas.auth import LoginRequest, SignupRequest, AuthTokenResponse, UserProfile
from app.services.auth_service import auth_service
from app.api.middleware.auth_middleware import get_current_user, security
from fastapi.security import HTTPAuthorizationCredentials

router = APIRouter()


@router.post("/auth/login", response_model=AuthTokenResponse, tags=["Authentication"])
async def login(payload: LoginRequest):
    """
    POST /api/auth/login
    Authenticates user credentials using SuperDocs API and returns Bearer token.
    """
    try:
        token_resp = auth_service.login(payload.email, payload.password)
        return token_resp
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


@router.post("/auth/signup", response_model=AuthTokenResponse, tags=["Authentication"])
async def signup(payload: SignupRequest):
    """
    POST /api/auth/signup
    Registers a new user in SuperDocs source of truth and returns Bearer token.
    """
    try:
        token_resp = auth_service.signup(payload.full_name, payload.email, payload.password)
        return token_resp
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/auth/logout", tags=["Authentication"])
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    POST /api/auth/logout
    Invalidates current SuperDocs authentication session token.
    """
    token = credentials.credentials if credentials else ""
    auth_service.revoke_token(token)
    return {"success": True, "message": "Successfully logged out."}


@router.get("/auth/me", response_model=UserProfile, tags=["Authentication"])
async def get_current_user_profile(current_user: UserProfile = Depends(get_current_user)):
    """
    GET /api/auth/me
    Retrieves current authenticated user profile from SuperDocs API.
    """
    return current_user
