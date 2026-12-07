
"""Unit tests for profile validation and password management."""

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.models.user import User
from app.routers.users import get_profile_user
from app.schemas.user import ProfileUpdate, PasswordChange


OLD_PASSWORD = "SecurePass123"
NEW_PASSWORD = "NewSecurePass456"


# --------------------------------------------------
# Test helper
# --------------------------------------------------

def create_test_user():
    """Create a temporary user without saving it to the database."""

    return User(
        username="testuser",
        email="test@example.com",
        password_hash=User.hash_password(OLD_PASSWORD),
    )


# --------------------------------------------------
# Password change logic tests
# --------------------------------------------------

def test_change_password_success():
    """A valid password change replaces the stored hash."""

    user = create_test_user()
    original_hash = user.password_hash

    user.change_password(
        OLD_PASSWORD,
        NEW_PASSWORD,
    )

    assert user.password_hash != original_hash
    assert user.password_hash != NEW_PASSWORD

    assert user.verify_password(NEW_PASSWORD)
    assert not user.verify_password(OLD_PASSWORD)


def test_change_password_wrong_current():
    """Reject an incorrect current password."""

    user = create_test_user()
    original_hash = user.password_hash

    with pytest.raises(
        ValueError,
        match="Current password is incorrect",
    ):
        user.change_password(
            "WrongPassword123",
            NEW_PASSWORD,
        )

    assert user.password_hash == original_hash
    assert user.verify_password(OLD_PASSWORD)


def test_change_password_same_password():
    """Reject attempts to reuse the current password."""

    user = create_test_user()
    original_hash = user.password_hash

    with pytest.raises(
        ValueError,
        match="New password must differ",
    ):
        user.change_password(
            OLD_PASSWORD,
            OLD_PASSWORD,
        )

    assert user.password_hash == original_hash


# --------------------------------------------------
# ProfileUpdate schema tests
# --------------------------------------------------

def test_valid_profile_update():
    """Accept valid username, email and current password."""

    profile = ProfileUpdate(
        username="updateduser",
        email="updated@example.com",
        current_password=OLD_PASSWORD,
    )

    assert profile.username == "updateduser"
    assert profile.email == "updated@example.com"
    assert profile.current_password == OLD_PASSWORD


def test_profile_update_trims_username():
    """Remove leading and trailing username whitespace."""

    profile = ProfileUpdate(
        username="  updateduser  ",
        email="updated@example.com",
        current_password=OLD_PASSWORD,
    )

    assert profile.username == "updateduser"


@pytest.mark.parametrize(
    "username",
    [
        "",
        "ab",
        "   ",
        "a" * 51,
    ],
)
def test_profile_invalid_username(username):
    """Reject usernames outside the allowed length."""

    with pytest.raises(ValidationError):
        ProfileUpdate(
            username=username,
            email="updated@example.com",
            current_password=OLD_PASSWORD,
        )


def test_profile_invalid_email():
    """Reject incorrectly formatted email addresses."""

    with pytest.raises(ValidationError):
        ProfileUpdate(
            username="updateduser",
            email="invalid-email",
            current_password=OLD_PASSWORD,
        )


def test_profile_missing_current_password():
    """Require the current password for profile updates."""

    with pytest.raises(ValidationError):
        ProfileUpdate(
            username="updateduser",
            email="updated@example.com",
        )


def test_profile_empty_current_password():
    """Reject an empty current password."""

    with pytest.raises(ValidationError):
        ProfileUpdate(
            username="updateduser",
            email="updated@example.com",
            current_password="",
        )


def test_profile_rejects_extra_fields():
    """Prevent unexpected fields from being submitted."""

    with pytest.raises(ValidationError):
        ProfileUpdate(
            username="updateduser",
            email="updated@example.com",
            current_password=OLD_PASSWORD,
            is_active=False,
        )


# --------------------------------------------------
# PasswordChange schema tests
# --------------------------------------------------

def test_valid_password_change():
    """Accept a replacement password that meets requirements."""

    payload = PasswordChange(
        current_password=OLD_PASSWORD,
        new_password=NEW_PASSWORD,
    )

    assert payload.current_password == OLD_PASSWORD
    assert payload.new_password == NEW_PASSWORD


@pytest.mark.parametrize(
    "password",
    [
        "Ab1",
        "alllower123",
        "ALLUPPER123",
        "NoDigitsHere",
        "Ab1" + "a" * 70,
        "Ab1" + "é" * 40,
    ],
    ids=[
        "too-short",
        "missing-uppercase",
        "missing-lowercase",
        "missing-number",
        "too-many-characters",
        "exceeds-bcrypt-byte-limit",
    ],
)
def test_invalid_new_password(password):
    """Reject weak or excessively long passwords."""

    with pytest.raises(ValidationError):
        PasswordChange(
            current_password=OLD_PASSWORD,
            new_password=password,
        )


def test_password_change_missing_current_password():
    """Require the existing password."""

    with pytest.raises(ValidationError):
        PasswordChange(
            new_password=NEW_PASSWORD,
        )


def test_password_change_empty_current_password():
    """Reject an empty current password."""

    with pytest.raises(ValidationError):
        PasswordChange(
            current_password="",
            new_password=NEW_PASSWORD,
        )


def test_password_change_missing_new_password():
    """Require a replacement password."""

    with pytest.raises(ValidationError):
        PasswordChange(
            current_password=OLD_PASSWORD,
        )


def test_password_change_rejects_extra_fields():
    """Reject unexpected password change request fields."""

    with pytest.raises(ValidationError):
        PasswordChange(
            current_password=OLD_PASSWORD,
            new_password=NEW_PASSWORD,
            user_id="another-user",
        )


# --------------------------------------------------
# Profile user helper tests
# --------------------------------------------------

def test_get_profile_user_success():
    """Retrieve the authenticated user's database record."""

    db = MagicMock()
    expected_user = create_test_user()

    db.get.return_value = expected_user

    current_user = SimpleNamespace(id="test-user-id")

    result = get_profile_user(db, current_user)

    assert result is expected_user

    db.get.assert_called_once_with(
        User,
        current_user.id,
    )


def test_get_profile_user_missing():
    """Reject authentication when the user no longer exists."""

    db = MagicMock()
    db.get.return_value = None

    current_user = SimpleNamespace(id="missing-user-id")

    with pytest.raises(HTTPException) as exc:
        get_profile_user(db, current_user)

    assert exc.value.status_code == 401
    assert exc.value.detail == "Could not validate credentials"
