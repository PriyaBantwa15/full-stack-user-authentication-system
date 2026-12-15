from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.services.auth_service import login_rate_limiter
from app.services.email_service import email_service

VALID_PASSWORD = "Password123"


def _register_user(
    client: TestClient,
    *,
    name: str = "Alice Developer",
    email: str = "alice@example.com",
    password: str = VALID_PASSWORD,
):
    return client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )


def _extract_token_from_last_email() -> str:
    assert email_service.outbox, "Expected an email in the outbox"
    url = email_service.outbox[-1].action_url
    parsed = urlparse(url)
    tokens = parse_qs(parsed.query).get("token", [])
    assert tokens, f"No token query parameter found in {url}"
    return tokens[0]


def test_register_hashes_password_and_hides_sensitive_fields(
    client: TestClient, db_session: Session
) -> None:
    response = _register_user(client)
    assert response.status_code == 201

    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["name"] == "Alice Developer"
    assert data["role"] == "user"
    assert data["is_verified"] is False
    assert "hashed_password" not in data
    assert "password" not in data

    user_in_db = UserRepository(db_session).get_by_email("alice@example.com")
    assert user_in_db is not None
    assert user_in_db.hashed_password != VALID_PASSWORD
    assert user_in_db.hashed_password.startswith("$argon2")


def test_register_duplicate_email_returns_409_conflict(client: TestClient) -> None:
    first = _register_user(client, email="Alice@Example.com")
    assert first.status_code == 201

    duplicate = _register_user(client, email="alice@example.com")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"


def test_register_weak_password_returns_422(client: TestClient) -> None:
    response = _register_user(client, password="weak")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_login_issues_tokens_and_httponly_cookies(client: TestClient) -> None:
    _register_user(client)

    res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": VALID_PASSWORD},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["email"] == "alice@example.com"
    assert "access_token" in res.cookies
    assert "refresh_token" in res.cookies


def test_login_invalid_credentials_returns_401(client: TestClient) -> None:
    _register_user(client)

    res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword1"},
    )
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_protected_profile_requires_auth_and_returns_user_data(client: TestClient) -> None:
    unauth = client.get("/api/v1/users/me")
    assert unauth.status_code == 401

    _register_user(client)
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": VALID_PASSWORD},
    )
    access_token = login_res.json()["access_token"]

    me_cookie = client.get("/api/v1/users/me")
    assert me_cookie.status_code == 200
    assert me_cookie.json()["email"] == "alice@example.com"
    assert "created_at" in me_cookie.json()

    # Also verify Bearer token works independently of cookies
    client.cookies.clear()
    me_bearer = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_bearer.status_code == 200
    assert me_bearer.json()["name"] == "Alice Developer"


def test_refresh_rotates_token_and_detects_reuse(client: TestClient) -> None:
    _register_user(client)
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": VALID_PASSWORD},
    )
    first_refresh = login_res.json()["refresh_token"]

    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh},
    )
    assert refresh_res.status_code == 200
    rotated_refresh = refresh_res.json()["refresh_token"]
    assert rotated_refresh != first_refresh

    # Reusing the previously rotated refresh token must fail and revoke active sessions
    reuse_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first_refresh},
    )
    assert reuse_res.status_code == 401
    assert reuse_res.json()["error"]["code"] == "REFRESH_TOKEN_REVOKED"

    # The rotated token is now also invalidated due to reuse detection
    after_theft = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": rotated_refresh},
    )
    assert after_theft.status_code == 401


def test_logout_invalidates_refresh_token(client: TestClient) -> None:
    _register_user(client)
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": VALID_PASSWORD},
    )
    refresh_token = login_res.json()["refresh_token"]

    logout_res = client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200

    refresh_after_logout = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_after_logout.status_code == 401
    assert refresh_after_logout.json()["error"]["code"] == "REFRESH_TOKEN_REVOKED"


def test_rbac_admin_only_user_list(client: TestClient, db_session: Session) -> None:
    _register_user(client, email="regular@example.com")
    client.post(
        "/api/v1/auth/login",
        json={"email": "regular@example.com", "password": VALID_PASSWORD},
    )
    forbidden = client.get("/api/v1/users")
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "ADMIN_REQUIRED"

    # Create admin directly in DB and log in
    admin = User(
        name="Admin User",
        email="admin@example.com",
        hashed_password=hash_password(VALID_PASSWORD),
        role=UserRole.ADMIN.value,
        is_verified=True,
    )
    db_session.add(admin)
    db_session.commit()

    client.cookies.clear()
    client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": VALID_PASSWORD},
    )
    allowed = client.get("/api/v1/users")
    assert allowed.status_code == 200
    assert allowed.json()["total"] == 2


def test_login_rate_limiting_blocks_brute_force(client: TestClient) -> None:
    _register_user(client)

    for _ in range(login_rate_limiter.max_attempts):
        attempt = client.post(
            "/api/v1/auth/login",
            json={"email": "alice@example.com", "password": "WrongPassword1"},
        )
        assert attempt.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": VALID_PASSWORD},
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
    assert "Retry-After" in blocked.headers


def test_email_verification_unlocks_verified_resource(client: TestClient) -> None:
    _register_user(client)
    verify_token = _extract_token_from_last_email()

    client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": VALID_PASSWORD},
    )

    locked = client.get("/api/v1/users/verified-workspace")
    assert locked.status_code == 403
    assert locked.json()["error"]["code"] == "EMAIL_NOT_VERIFIED"

    verify_res = client.post("/api/v1/auth/verify-email", json={"token": verify_token})
    assert verify_res.status_code == 200
    assert verify_res.json()["is_verified"] is True

    unlocked = client.get("/api/v1/users/verified-workspace")
    assert unlocked.status_code == 200


def test_password_reset_updates_password_and_revokes_sessions(client: TestClient) -> None:
    _register_user(client)
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": VALID_PASSWORD},
    )
    old_refresh = login_res.json()["refresh_token"]

    forgot_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "alice@example.com"},
    )
    assert forgot_res.status_code == 200
    reset_token = _extract_token_from_last_email()

    new_password = "NewPassword456"
    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": new_password},
    )
    assert reset_res.status_code == 200

    # Existing refresh token must be revoked after password reset
    refresh_res = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert refresh_res.status_code == 401

    # Old password fails, new password succeeds
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": VALID_PASSWORD},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": new_password},
    )
    assert new_login.status_code == 200


def test_database_url_normalizes_postgresql_scheme() -> None:
    assert (
        Settings(DATABASE_URL="postgresql://user:pass@localhost:5432/db").sqlalchemy_database_url
        == "postgresql+psycopg://user:pass@localhost:5432/db"
    )
    assert (
        Settings(DATABASE_URL="postgres://user:pass@localhost:5432/db").sqlalchemy_database_url
        == "postgresql+psycopg://user:pass@localhost:5432/db"
    )
    assert (
        Settings(DATABASE_URL="sqlite://").sqlalchemy_database_url
        == "sqlite://"
    )
