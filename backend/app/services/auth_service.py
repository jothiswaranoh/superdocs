import uuid
from datetime import datetime
from typing import Dict, Optional
from loguru import logger
from app.schemas.auth import UserProfile, AuthTokenResponse


class AuthService:
    """
    SuperDocs Authentication Service.
    SuperDocs is the sole source of truth for authentication, sessions, and user profiles.
    """

    def __init__(self):
        # In-memory SuperDocs user repository (Simulating SuperDocs Auth API source of truth)
        self.users: Dict[str, UserProfile] = {}
        self.tokens: Dict[str, str] = {}  # token -> user_id
        self.passwords: Dict[str, str] = {}  # email -> password

        # Seed initial SuperDocs Admin and User accounts
        self._seed_superdocs_users()

    def _seed_superdocs_users(self):
        """Seed initial default Admin and User accounts in SuperDocs repository."""
        admin_id = "usr-admin-001"
        admin_user = UserProfile(
            id=admin_id,
            full_name="Stark Admin",
            email="admin@superdocs.app",
            role="admin",
            status="active",
            created_at="2026-01-01T00:00:00Z",
            avatar_url="https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150"
        )

        user_id = "usr-user-002"
        normal_user = UserProfile(
            id=user_id,
            full_name="Alex Rivera",
            email="user@superdocs.app",
            role="user",
            status="active",
            created_at="2026-02-15T00:00:00Z",
            avatar_url="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150"
        )

        self.users[admin_user.email] = admin_user
        self.users[normal_user.email] = normal_user

        self.passwords["admin@superdocs.app"] = "admin123"
        self.passwords["user@superdocs.app"] = "user123"

        # Pre-issue initial admin token
        admin_token = "superdocs_token_admin_stark"
        self.tokens[admin_token] = admin_user.id
        logger.info("[AuthService] SuperDocs Auth Service initialized with seeded Admin and User accounts.")

    def login(self, email: str, password: str) -> AuthTokenResponse:
        """Authenticates user credentials against SuperDocs Auth API."""
        email_clean = email.strip().lower()
        user = self.users.get(email_clean)

        if not user or self.passwords.get(email_clean) != password:
            logger.warning(f"[AuthService] Invalid login attempt for email: '{email_clean}'")
            raise ValueError("Invalid email or password.")

        if user.status != "active":
            logger.warning(f"[AuthService] Login blocked for disabled user: '{email_clean}'")
            raise ValueError("Account is disabled. Contact your SuperDocs administrator.")

        # Generate SuperDocs access token
        access_token = f"sd_tok_{uuid.uuid4().hex}"
        self.tokens[access_token] = user.id
        logger.info(f"[AuthService] User '{user.email}' logged in successfully via SuperDocs Auth API.")

        return AuthTokenResponse(
            access_token=access_token,
            token_type="bearer",
            user=user
        )

    def signup(self, full_name: str, email: str, password: str) -> AuthTokenResponse:
        """Registers a new user profile in SuperDocs source of truth."""
        email_clean = email.strip().lower()
        if email_clean in self.users:
            raise ValueError("An account with this email already exists.")

        user_id = f"usr-{uuid.uuid4().hex[:8]}"
        new_user = UserProfile(
            id=user_id,
            full_name=full_name.strip(),
            email=email_clean,
            role="user",
            status="active",
            created_at=datetime.utcnow().isoformat() + "Z",
            avatar_url=f"https://api.dicebear.com/7.x/avataaars/svg?seed={email_clean}"
        )

        self.users[email_clean] = new_user
        self.passwords[email_clean] = password

        access_token = f"sd_tok_{uuid.uuid4().hex}"
        self.tokens[access_token] = new_user.id
        logger.info(f"[AuthService] Registered new user '{email_clean}' in SuperDocs API repository.")

        return AuthTokenResponse(
            access_token=access_token,
            token_type="bearer",
            user=new_user
        )

    def get_current_user(self, token: str) -> Optional[UserProfile]:
        """Validates SuperDocs Bearer token and returns active UserProfile."""
        if not token:
            return None

        # Clean Bearer prefix if present
        clean_token = token.replace("Bearer ", "").strip()
        user_id = self.tokens.get(clean_token)

        if not user_id:
            # Fallback for seeded admin token
            if clean_token == "superdocs_token_admin_stark":
                return self.users.get("admin@superdocs.app")
            return None

        for user in self.users.values():
            if user.id == user_id:
                if user.status != "active":
                    return None
                return user

        return None

    def revoke_token(self, token: str) -> bool:
        """Invalidates a SuperDocs access token upon logout."""
        clean_token = token.replace("Bearer ", "").strip()
        if clean_token in self.tokens:
            del self.tokens[clean_token]
            logger.info(f"[AuthService] Revoked SuperDocs token '{clean_token[:10]}...'")
            return True
        return True


auth_service = AuthService()
