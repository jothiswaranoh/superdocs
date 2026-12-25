import json

import pytest

from app.core.config import settings
from app.services.auth_service import AuthService, hash_password, verify_password


@pytest.fixture
def service(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(settings, "SEED_ADMIN_PASSWORD", "seed-pass")
    monkeypatch.setattr(settings, "SEED_USER_PASSWORD", "")
    return AuthService()


def test_hash_is_salted_and_verifies():
    first, second = hash_password("abc"), hash_password("abc")
    assert first != second
    assert verify_password("abc", first)
    assert not verify_password("abd", first)
    assert not verify_password("abc", "abc")


def test_seed_account_needs_a_password(service):
    assert service.login("admin@superdocs.app", "seed-pass").user.role == "admin"
    with pytest.raises(ValueError):
        service.login("user@superdocs.app", "")


def test_unknown_tokens_are_rejected(service):
    assert service.get_current_user("sd_tok_made_up") is None
    assert service.get_current_user("superdocs_token_admin_stark") is None


def test_signup_does_not_store_plain_text(service):
    token = service.signup("Test", "test@example.com", "my-secret").access_token
    assert "my-secret" not in service.store_path.read_text()
    assert AuthService().get_current_user(token).email == "test@example.com"


def test_old_plain_text_store_is_hashed_on_load(service):
    service.signup("Test", "test@example.com", "my-secret")
    data = json.loads(service.store_path.read_text())
    data["passwords"]["test@example.com"] = "my-secret"
    data["tokens"]["superdocs_token_admin_stark"] = "usr-admin-001"
    service.store_path.write_text(json.dumps(data))

    restored = AuthService()
    assert restored.passwords["test@example.com"] != "my-secret"
    assert restored.login("test@example.com", "my-secret")
    assert restored.get_current_user("superdocs_token_admin_stark") is None
