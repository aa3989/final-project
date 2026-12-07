
"""End-to-end tests for user profile and password management."""

import re
from uuid import uuid4

import pytest
from playwright.sync_api import expect


BASE_URL = "http://localhost:8000"

OLD_PASSWORD = "SecurePass123"
NEW_PASSWORD = "NewSecurePass456"

pytestmark = pytest.mark.e2e


# --------------------------------------------------
# Test helpers
# --------------------------------------------------

def create_test_user(page):
    """Register a unique account for each browser test."""

    unique = uuid4().hex[:12]

    user = {
        "first_name": "Test",
        "last_name": "User",
        "username": f"profile_{unique}",
        "email": f"profile_{unique}@example.com",
        "password": OLD_PASSWORD,
    }

    response = page.request.post(
        f"{BASE_URL}/users/register",
        data=user,
    )

    assert response.status == 201, response.text()

    return user


def login(page, email, password):
    """Submit credentials through the existing login page."""

    page.goto(f"{BASE_URL}/login")

    page.fill("#email", email)
    page.fill("#password", password)

    page.get_by_role(
        "button",
        name="Login",
        exact=True,
    ).click()


def open_profile(page, user):
    """Login and navigate to the profile page."""

    login(
        page,
        user["email"],
        user["password"],
    )

    expect(
        page.locator("#message")
    ).to_have_text("Login successful!")

    page.locator("#calculations-link").click()

    expect(page).to_have_url(
        f"{BASE_URL}/my-calculations"
    )

    page.locator("#profile-link").click()

    expect(page).to_have_url(
        f"{BASE_URL}/profile"
    )

    expect(
        page.locator("#profile-content")
    ).to_be_visible()


def fill_password_form(
    page,
    current_password,
    new_password,
    confirmation,
):
    """Complete and submit the password change form."""

    page.fill(
        "#current_password",
        current_password,
    )

    page.fill(
        "#new_password",
        new_password,
    )

    page.fill(
        "#confirm_password",
        confirmation,
    )

    page.locator("#change-password").click()


# --------------------------------------------------
# Profile navigation and loading
# --------------------------------------------------

def test_profile_navigation(page, fastapi_server):
    """Navigate between calculations and profile pages."""

    user = create_test_user(page)

    open_profile(page, user)

    expect(
        page.get_by_role(
            "heading",
            name="My Profile",
            exact=True,
        )
    ).to_be_visible()

    expect(
        page.locator("#username")
    ).to_have_value(user["username"])

    expect(
        page.locator("#email")
    ).to_have_value(user["email"])

    page.get_by_role(
        "link",
        name="Back to My Calculations",
    ).click()

    expect(page).to_have_url(
        f"{BASE_URL}/my-calculations"
    )

    expect(
        page.locator("#profile-link")
    ).to_be_visible()


# --------------------------------------------------
# Profile update tests
# --------------------------------------------------

def test_update_profile(page, fastapi_server):
    """Update profile information and verify persistence."""

    user = create_test_user(page)

    open_profile(page, user)

    unique = uuid4().hex[:12]

    new_username = f"updated_{unique}"
    new_email = f"{new_username}@example.com"

    page.fill("#username", new_username)
    page.fill("#email", new_email)

    page.fill(
        "#profile-password",
        OLD_PASSWORD,
    )

    page.locator("#save-profile").click()

    expect(
        page.locator("#message")
    ).to_have_text(
        "Profile updated successfully!"
    )

    # Verify the password field is cleared.
    expect(
        page.locator("#profile-password")
    ).to_have_value("")

    # Reload and verify changes persisted.
    page.reload()

    expect(
        page.locator("#username")
    ).to_have_value(new_username)

    expect(
        page.locator("#email")
    ).to_have_value(new_email)

    # Verify the updated email works during login.
    page.locator("#logout").click()

    expect(page).to_have_url(
        f"{BASE_URL}/login"
    )

    login(page, new_email, OLD_PASSWORD)

    expect(
        page.locator("#message")
    ).to_have_text("Login successful!")


def test_profile_wrong_password(page, fastapi_server):
    """Reject profile changes using an incorrect password."""

    user = create_test_user(page)

    open_profile(page, user)

    page.fill("#username", "unauthorizedchange")

    page.fill(
        "#profile-password",
        "WrongPassword123",
    )

    page.locator("#save-profile").click()

    expect(
        page.locator("#message")
    ).to_have_text(
        "Current password is incorrect"
    )

    # Verify the original profile remains unchanged.
    page.reload()

    expect(
        page.locator("#username")
    ).to_have_value(user["username"])

    expect(
        page.locator("#email")
    ).to_have_value(user["email"])


# --------------------------------------------------
# Password validation tests
# --------------------------------------------------

def test_password_confirmation_mismatch(
    page,
    fastapi_server,
):
    """Reject password confirmation mismatches."""

    user = create_test_user(page)

    open_profile(page, user)

    fill_password_form(
        page,
        OLD_PASSWORD,
        NEW_PASSWORD,
        "DifferentPass123",
    )

    expect(
        page.locator("#message")
    ).to_have_text(
        "Passwords do not match."
    )


def test_weak_new_password(page, fastapi_server):
    """Reject passwords that fail strength requirements."""

    user = create_test_user(page)

    open_profile(page, user)

    # At least eight characters so browser minlength
    # validation does not prevent our JavaScript test.
    weak_password = "weakpass"

    fill_password_form(
        page,
        OLD_PASSWORD,
        weak_password,
        weak_password,
    )

    expect(
        page.locator("#message")
    ).to_have_text(
        "New password does not meet the requirements."
    )


def test_wrong_current_password(
    page,
    fastapi_server,
):
    """Reject password changes with invalid credentials."""

    user = create_test_user(page)

    open_profile(page, user)

    fill_password_form(
        page,
        "WrongPassword123",
        NEW_PASSWORD,
        NEW_PASSWORD,
    )

    expect(
        page.locator("#message")
    ).to_have_text(
        "Current password is incorrect"
    )


# --------------------------------------------------
# Complete password change workflow
# --------------------------------------------------

def test_password_change_and_relogin(
    page,
    fastapi_server,
):
    """Change password, logout and verify new credentials."""

    user = create_test_user(page)

    open_profile(page, user)

    fill_password_form(
        page,
        OLD_PASSWORD,
        NEW_PASSWORD,
        NEW_PASSWORD,
    )

    expect(
        page.locator("#message")
    ).to_have_text(
        "Password changed successfully!"
    )

    # Verify all password fields are cleared.
    expect(
        page.locator("#current_password")
    ).to_have_value("")

    expect(
        page.locator("#new_password")
    ).to_have_value("")

    expect(
        page.locator("#confirm_password")
    ).to_have_value("")

    # Logout after changing the password.
    page.locator("#logout").click()

    expect(page).to_have_url(
        f"{BASE_URL}/login"
    )

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is None

    # Attempt login using the old password.
    login(
        page,
        user["email"],
        OLD_PASSWORD,
    )

    expect(
        page.locator("#message")
    ).to_contain_text(
        re.compile(
            r"invalid|incorrect|failed",
            re.IGNORECASE,
        )
    )

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is None

    # Login using the new password.
    login(
        page,
        user["email"],
        NEW_PASSWORD,
    )

    expect(
        page.locator("#message")
    ).to_have_text("Login successful!")

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is not None

    # Verify the user can access the dashboard.
    page.locator("#calculations-link").click()

    expect(page).to_have_url(
        f"{BASE_URL}/my-calculations"
    )

    page.locator("#profile-link").click()

    expect(
        page.locator("#profile-content")
    ).to_be_visible()


# --------------------------------------------------
# Authentication protection
# --------------------------------------------------

def test_unauthenticated_profile(
    page,
    fastapi_server,
):
    """Redirect unauthenticated visitors to login."""

    page.goto(f"{BASE_URL}/profile")

    expect(page).to_have_url(
        f"{BASE_URL}/login"
    )

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is None
