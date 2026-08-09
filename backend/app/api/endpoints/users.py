from typing import Dict, Any
from fastapi import APIRouter, HTTPException, Depends, status
from pydantic import BaseModel, Field
from loguru import logger
from app.schemas.auth import UserListResponse, UserProfile
from app.services.user_service import user_service
from app.api.middleware.auth_middleware import require_admin_role

router = APIRouter()


class UpdateStatusRequest(BaseModel):
    status: str = Field(..., description="'active' or 'disabled'")


class UpdateRoleRequest(BaseModel):
    role: str = Field(..., description="'user' or 'admin'")


@router.get("/users", response_model=UserListResponse, tags=["Admin User Management"])
async def list_users(admin: UserProfile = Depends(require_admin_role)):
    """
    GET /api/users (Admin only)
    Retrieves list of all users from SuperDocs User API repository.
    """
    users = user_service.list_users()
    return UserListResponse(
        success=True,
        total_count=len(users),
        data=users
    )


@router.patch("/users/{user_id}/status", response_model=UserProfile, tags=["Admin User Management"])
async def update_user_status(
    user_id: str,
    payload: UpdateStatusRequest,
    admin: UserProfile = Depends(require_admin_role)
):
    """
    PATCH /api/users/{user_id}/status (Admin only)
    Enables or disables user account in SuperDocs.
    """
    try:
        updated_user = user_service.update_user_status(user_id, payload.status)
        return updated_user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/users/{user_id}/role", response_model=UserProfile, tags=["Admin User Management"])
async def update_user_role(
    user_id: str,
    payload: UpdateRoleRequest,
    admin: UserProfile = Depends(require_admin_role)
):
    """
    PATCH /api/users/{user_id}/role (Admin only)
    Changes user role ('user' <-> 'admin') in SuperDocs.
    """
    try:
        updated_user = user_service.update_user_role(user_id, payload.role)
        return updated_user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/users/{user_id}", tags=["Admin User Management"])
async def delete_user(
    user_id: str,
    admin: UserProfile = Depends(require_admin_role)
):
    """
    DELETE /api/users/{user_id} (Admin only)
    Deletes user account from SuperDocs repository.
    """
    try:
        success = user_service.delete_user(user_id)
        return {"success": success, "message": f"User '{user_id}' deleted from SuperDocs."}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
