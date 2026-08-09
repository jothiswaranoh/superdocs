from typing import List, Optional
from loguru import logger
from app.schemas.auth import UserProfile
from app.services.auth_service import auth_service


class UserService:
    """SuperDocs User Management Service (Admin operations)."""

    def list_users(self) -> List[UserProfile]:
        """Fetches all registered users from SuperDocs source of truth."""
        users_list = list(auth_service.users.values())
        logger.info(f"[UserService] Retreived {len(users_list)} users from SuperDocs User API.")
        return users_list

    def get_user_by_id(self, user_id: str) -> Optional[UserProfile]:
        """Finds a user profile by ID."""
        for user in auth_service.users.values():
            if user.id == user_id:
                return user
        return None

    def update_user_status(self, user_id: str, new_status: str) -> UserProfile:
        """Updates user account status ('active' or 'disabled') in SuperDocs."""
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError(f"User with ID '{user_id}' not found.")

        if new_status not in ["active", "disabled"]:
            raise ValueError("Status must be either 'active' or 'disabled'.")

        user.status = new_status
        logger.info(f"[UserService] Updated user '{user.email}' status to '{new_status}' in SuperDocs.")
        return user

    def update_user_role(self, user_id: str, new_role: str) -> UserProfile:
        """Updates user role ('user' or 'admin') in SuperDocs."""
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError(f"User with ID '{user_id}' not found.")

        if new_role not in ["user", "admin"]:
            raise ValueError("Role must be either 'user' or 'admin'.")

        user.role = new_role
        logger.info(f"[UserService] Updated user '{user.email}' role to '{new_role}' in SuperDocs.")
        return user

    def delete_user(self, user_id: str) -> bool:
        """Deletes user account from SuperDocs repository."""
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError(f"User with ID '{user_id}' not found.")

        del auth_service.users[user.email]
        if user.email in auth_service.passwords:
            del auth_service.passwords[user.email]

        logger.info(f"[UserService] Deleted user '{user.email}' (ID: {user_id}) from SuperDocs.")
        return True


user_service = UserService()
