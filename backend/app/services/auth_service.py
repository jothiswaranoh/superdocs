import hashlib
import hmac
import json
import os
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, Optional
from loguru import logger
from app.core.config import settings
from app.schemas.auth import UserProfile, AuthTokenResponse


HASH_PREFIX = "scrypt$"


def hash_password(password: str) -> str:
    """Returns a salted scrypt hash as scrypt$<salt hex>$<digest hex>."""
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{HASH_PREFIX}{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: Optional[str]) -> bool:
    if not stored or not stored.startswith(HASH_PREFIX):
        return False
    _, salt_hex, digest_hex = stored.split("$")
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1)
    return hmac.compare_digest(digest.hex(), digest_hex)


class AuthService:
    """
    SuperDocs Authentication Service.
    SuperDocs is the sole source of truth for authentication, sessions, and user profiles.
    Persists tokens and user profiles to disk so backend container restarts preserve session login.
    """

    def __init__(self):
        self.users: Dict[str, UserProfile] = {}
        self.tokens: Dict[str, str] = {}  # token -> user_id
        self.passwords: Dict[str, str] = {}  # email -> password hash
        self.store_path = Path("uploads/.auth_store.json")

        # Seed default Admin and User accounts
        self._seed_superdocs_users()
        # Restore active sessions from disk if available
        self._load_from_disk()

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

        # An account is only created when its password is set in the environment.
        for user, password in (
            (admin_user, settings.SEED_ADMIN_PASSWORD),
            (normal_user, settings.SEED_USER_PASSWORD),
        ):
            if not password:
                logger.info(f"[AuthService] No seed password set for '{user.email}', account not created.")
                continue
            self.users[user.email] = user
            self.passwords[user.email] = hash_password(password)

    def _save_to_disk(self):
        """Persists tokens, password hashes, and user profiles to uploads/.auth_store.json."""
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            data = {
                "users": {k: v.model_dump() for k, v in self.users.items()},
                "passwords": self.passwords,
                "tokens": self.tokens,
            }
            self.store_path.write_text(json.dumps(data, indent=2))
            logger.info("[AuthService] Auth sessions persisted to disk.")
        except Exception as e:
            logger.warning(f"[AuthService] Failed to save auth state to disk: {e}")

    def _load_from_disk(self):
        """Loads persisted tokens and user profiles from uploads/.auth_store.json."""
        if not self.store_path.exists():
            return
        try:
            content = self.store_path.read_text()
            data = json.loads(content)
            
            raw_users = data.get("users", {})
            for email, u_dict in raw_users.items():
                self.users[email] = UserProfile.model_validate(u_dict)

            raw_passwords = data.get("passwords", {})
            for email, stored in raw_passwords.items():
                # Older stores kept plain text passwords, so hash them on load.
                if not stored.startswith(HASH_PREFIX):
                    stored = hash_password(stored)
                self.passwords[email] = stored

            raw_tokens = data.get("tokens", {})
            self.tokens.update(raw_tokens)
            self.tokens.pop("superdocs_token_admin_stark", None)  # fixed token from older versions

            logger.info(f"[AuthService] Restored {len(self.tokens)} session tokens from disk persistence.")
        except Exception as e:
            logger.warning(f"[AuthService] Failed to load auth state from disk: {e}")

    def login(self, email: str, password: str) -> AuthTokenResponse:
        """Authenticates user credentials against SuperDocs Auth API."""
        email_clean = email.strip().lower()
        user = self.users.get(email_clean)

        if not user or not verify_password(password, self.passwords.get(email_clean)):
            logger.warning(f"[AuthService] Invalid login attempt for email: '{email_clean}'")
            raise ValueError("Invalid email or password.")

        if user.status != "active":
            logger.warning(f"[AuthService] Login blocked for disabled user: '{email_clean}'")
            raise ValueError("Account is disabled. Contact your SuperDocs administrator.")

        # Generate SuperDocs access token
        access_token = f"sd_tok_{uuid.uuid4().hex}"
        self.tokens[access_token] = user.id
        self._save_to_disk()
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
        self.passwords[email_clean] = hash_password(password)

        access_token = f"sd_tok_{uuid.uuid4().hex}"
        self.tokens[access_token] = new_user.id
        self._save_to_disk()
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

        clean_token = token.replace("Bearer ", "").strip()
        user_id = self.tokens.get(clean_token)

        if not user_id:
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
            self._save_to_disk()
            logger.info(f"[AuthService] Revoked SuperDocs token '{clean_token[:10]}...'")
            return True
        return True


auth_service = AuthService()
