
"""Integration tests for user profile and password management APIs."""

from uuid import uuid4

import pytest

from app.models.user import User


OLD_PASSWORD = "SecurePass123"
NEW_PASSWORD = "NewSecurePass456"


# --------------------------------------------------
# Test helpers
# --------------------------------------------------

def register_and_login(client):
    """Register a unique test user and return JWT headers."""

    unique = uuid4().hex[:12]

    payload = {
        "first_name": "Test",
        "last_name": "User",
        "username": f"user_{unique}",
        "email": f"user_{unique}@example.com",
        "password": OLD_PASSWORD,
    }

    response = client.post(
        "/users/register",
        json=payload,
    )

    assert response.status_code == 201

    login = client.post(
        "/users/login",
        json={
            "username": payload["email"],
            "password": OLD_PASSWORD,
        },
    )

    assert login.status_code == 200

    headers = {
        "Authorization":
            f"Bearer {login.json()['access_token']}"
    }

    return payload, headers


# --------------------------------------------------
# Successful profile update tests
# --------------------------------------------------

def test_update_profile(client, db_session):
    """Update username and email and verify database persistence."""

    original, headers = register_and_login(client)

    response = client.put(
        "/users/me",
        headers=headers,
        json={
            "username": "updateduser",
            "email": "updated@example.com",
            "current_password": OLD_PASSWORD,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["username"] == "updateduser"
    assert data["email"] == "updated@example.com"
    assert "password_hash" not in data
    assert "password" not in data

    # Verify the updated database record.
    stored = db_session.query(User).filter_by(
        email="updated@example.com"
    ).one()

    db_session.refresh(stored)

    assert stored.username == "updateduser"
    assert stored.verify_password(OLD_PASSWORD)

    # Verify the authenticated profile reflects the changes.
    profile = client.get(
        "/users/me",
        headers=headers,
    )

    assert profile.status_code == 200
    assert profile.json()["email"] == "updated@example.com"

    # Verify login works using the updated email.
    login = client.post(
        "/users/login",
        json={
            "username": "updated@example.com",
            "password": OLD_PASSWORD,
        },
    )

    assert login.status_code == 200


def test_update_profile_same_email(client):
    """Allow username changes without changing the email."""

    original, headers = register_and_login(client)

    response = client.put(
        "/users/me",
        headers=headers,
        json={
            "username": "newusername",
            "email": original["email"],
            "current_password": OLD_PASSWORD,
        },
    )

    assert response.status_code == 200
    assert response.json()["username"] == "newusername"
    assert response.json()["email"] == original["email"]


def test_update_email_resets_verification(client, db_session):
    """Changing an email resets its verification status."""

    original, headers = register_and_login(client)

    user = db_session.query(User).filter_by(
        email=original["email"]
    ).one()

    user.is_verified = True
    db_session.commit()

    response = client.put(
        "/users/me",
        headers=headers,
        json={
            "username": original["username"],
            "email": "newverified@example.com",
            "current_password": OLD_PASSWORD,
        },
    )

    assert response.status_code == 200

    db_session.refresh(user)

    assert user.email == "newverified@example.com"
    assert user.is_verified is False


# --------------------------------------------------
# Invalid profile update tests
# --------------------------------------------------

def test_update_profile_wrong_password(client):
    """Reject profile changes with an incorrect password."""

    original, headers = register_and_login(client)

    response = client.put(
        "/users/me",
        headers=headers,
        json={
            "username": "unauthorizedchange",
            "email": original["email"],
            "current_password": "WrongPassword123",
        },
    )

    assert response.status_code == 400

    profile = client.get(
        "/users/me",
        headers=headers,
    )

    assert profile.status_code == 200
    assert profile.json()["username"] == original["username"]


@pytest.mark.parametrize(
    "field",
    ["username", "email"],
)
def test_duplicate_profile(client, field):
    """Reject duplicate usernames and email addresses."""

    original, headers = register_and_login(client)
    other, _ = register_and_login(client)

    payload = {
        "username": original["username"],
        "email": original["email"],
        "current_password": OLD_PASSWORD,
    }

    payload[field] = other[field]

    response = client.put(
        "/users/me",
        headers=headers,
        json=payload,
    )

    assert response.status_code == 409

    # Verify the failed transaction preserved both fields.
    profile = client.get(
        "/users/me",
        headers=headers,
    )

    assert profile.status_code == 200
    assert profile.json()["username"] == original["username"]
    assert profile.json()["email"] == original["email"]


def test_update_profile_invalid_email(client):
    """Reject invalid email addresses."""

    original, headers = register_and_login(client)

    response = client.put(
        "/users/me",
        headers=headers,
        json={
            "username": original["username"],
            "email": "invalid-email",
            "current_password": OLD_PASSWORD,
        },
    )

    assert response.status_code == 400


def test_update_profile_invalid_username(client):
    """Reject usernames that are too short."""

    original, headers = register_and_login(client)

    response = client.put(
        "/users/me",
        headers=headers,
        json={
            "username": "ab",
            "email": original["email"],
            "current_password": OLD_PASSWORD,
        },
    )

    assert response.status_code == 400


def test_profile_rejects_extra_fields(client):
    """Prevent unauthorized modification of account fields."""

    original, headers = register_and_login(client)

    response = client.put(
        "/users/me",
        headers=headers,
        json={
            "username": original["username"],
            "email": original["email"],
            "current_password": OLD_PASSWORD,
            "is_active": False,
        },
    )

    assert response.status_code == 400


# --------------------------------------------------
# Password change tests
# --------------------------------------------------

def test_change_password(client, db_session):
    """Change a password and verify hashing and re-login."""

    original, headers = register_and_login(client)

    user = db_session.query(User).filter_by(
        email=original["email"]
    ).one()

    old_hash = user.password_hash

    response = client.put(
        "/users/me/password",
        headers=headers,
        json={
            "current_password": OLD_PASSWORD,
            "new_password": NEW_PASSWORD,
        },
    )

    assert response.status_code == 200
    assert "password_hash" not in response.json()
    assert "password" not in response.json()

    # Verify the new password was securely persisted.
    db_session.refresh(user)

    assert user.password_hash != old_hash
    assert user.password_hash != NEW_PASSWORD
    assert user.verify_password(NEW_PASSWORD)
    assert not user.verify_password(OLD_PASSWORD)

    # Old password must no longer work.
    old_login = client.post(
        "/users/login",
        json={
            "username": original["email"],
            "password": OLD_PASSWORD,
        },
    )

    assert old_login.status_code == 401

    # New password must work.
    new_login = client.post(
        "/users/login",
        json={
            "username": original["email"],
            "password": NEW_PASSWORD,
        },
    )

    assert new_login.status_code == 200
    assert "access_token" in new_login.json()


@pytest.mark.parametrize(
    "current_password,new_password",
    [
        ("WrongPassword123", NEW_PASSWORD),
        (OLD_PASSWORD, OLD_PASSWORD),
        (OLD_PASSWORD, "weak"),
        (OLD_PASSWORD, "alllower123"),
        (OLD_PASSWORD, "ALLUPPER123"),
        (OLD_PASSWORD, "NoDigitsHere"),
    ],
    ids=[
        "incorrect-current-password",
        "password-reuse",
        "weak-password",
        "missing-uppercase",
        "missing-lowercase",
        "missing-number",
    ],
)
def test_invalid_password_change(
    client,
    db_session,
    current_password,
    new_password,
):
    """Reject invalid password changes without changing the hash."""

    original, headers = register_and_login(client)

    user = db_session.query(User).filter_by(
        email=original["email"]
    ).one()

    old_hash = user.password_hash

    response = client.put(
        "/users/me/password",
        headers=headers,
        json={
            "current_password": current_password,
            "new_password": new_password,
        },
    )

    assert response.status_code == 400

    db_session.refresh(user)

    assert user.password_hash == old_hash
    assert user.verify_password(OLD_PASSWORD)


# --------------------------------------------------
# JWT authentication tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "endpoint,payload",
    [
        (
            "/users/me",
            {
                "username": "updateduser",
                "email": "updated@example.com",
                "current_password": OLD_PASSWORD,
            },
        ),
        (
            "/users/me/password",
            {
                "current_password": OLD_PASSWORD,
                "new_password": NEW_PASSWORD,
            },
        ),
    ],
)
@pytest.mark.parametrize(
    "authorization",
    [None, "Bearer invalid-token"],
    ids=["missing-token", "invalid-token"],
)
def test_unauthenticated_updates(
    client,
    endpoint,
    payload,
    authorization,
):
    """Reject missing and invalid JWT credentials."""

    headers = {}

    if authorization is not None:
        headers["Authorization"] = authorization

    response = client.put(
        endpoint,
        headers=headers,
        json=payload,
    )

    assert response.status_code == 401


# --------------------------------------------------
# User isolation tests
# --------------------------------------------------

def test_profile_user_isolation(client):
    """Updating one account must not modify another account."""

    first_user, first_headers = register_and_login(client)
    second_user, second_headers = register_and_login(client)

    response = client.put(
        "/users/me",
        headers=first_headers,
        json={
            "username": "isolateduser",
            "email": first_user["email"],
            "current_password": OLD_PASSWORD,
        },
    )

    assert response.status_code == 200

    second_profile = client.get(
        "/users/me",
        headers=second_headers,
    )

    assert second_profile.status_code == 200

    assert (
        second_profile.json()["username"]
        == second_user["username"]
    )

    assert (
        second_profile.json()["email"]
        == second_user["email"]
    )


def test_password_change_user_isolation(client):
    """Changing one user's password must not affect other users."""

    first_user, first_headers = register_and_login(client)
    second_user, _ = register_and_login(client)

    response = client.put(
        "/users/me/password",
        headers=first_headers,
        json={
            "current_password": OLD_PASSWORD,
            "new_password": NEW_PASSWORD,
        },
    )

    assert response.status_code == 200

    # The second user's original password must still work.
    second_login = client.post(
        "/users/login",
        json={
            "username": second_user["email"],
            "password": OLD_PASSWORD,
        },
    )

    assert second_login.status_code == 200

    # The second user must not inherit the first user's password.
    invalid_login = client.post(
        "/users/login",
        json={
            "username": second_user["email"],
            "password": NEW_PASSWORD,
        },
    )

    assert invalid_login.status_code == 401
