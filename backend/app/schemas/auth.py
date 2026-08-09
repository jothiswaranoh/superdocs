import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Payload for POST /api/auth/login."""
    email: str = Field(..., description="User email address")
    password: str = Field(..., description="User password")


class SignupRequest(BaseModel):
    """Payload for POST /api/auth/signup."""
    full_name: str = Field(..., description="User full name")
    email: str = Field(..., description="User email address")
    password: str = Field(..., description="User password (min 6 chars)")


class UserProfile(BaseModel):
    """Schema for user profile stored in SuperDocs source of truth."""
    id: str = Field(..., description="Unique user ID in SuperDocs")
    full_name: str = Field(..., description="Full name of the user")
    email: str = Field(..., description="User email address")
    role: str = Field(default="user", description="User role: 'user' or 'admin'")
    status: str = Field(default="active", description="Account status: 'active' or 'disabled'")
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z", description="ISO creation timestamp")
    avatar_url: Optional[str] = Field(default=None, description="Optional avatar URL")


class AuthTokenResponse(BaseModel):
    """Response payload returned upon successful login or signup."""
    access_token: str = Field(..., description="SuperDocs Bearer access token")
    token_type: str = Field(default="bearer", description="Token type")
    user: UserProfile = Field(..., description="User profile data")


class UserListResponse(BaseModel):
    """Response payload for GET /api/users (Admin only)."""
    success: bool = True
    total_count: int = Field(..., description="Total users count")
    data: List[UserProfile] = Field(default_factory=list, description="List of user profiles")
