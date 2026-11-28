from uuid import uuid4

import pytest
from playwright.sync_api import expect


BASE_URL = "http://localhost:8000"

pytestmark = pytest.mark.e2e


def create_user_data():
    """Generate unique registration data."""
    unique_id = uuid4().hex[:12]

    return {
        "first_name": "Test",
        "last_name": "User",
        "username": f"user_{unique_id}",
        "email": f"user_{unique_id}@example.com",
        "password": "SecurePass123",
    }


def fill_registration_form(page, user, password=None):
    """Fill the registration form using Playwright."""

    if password is None:
        password = user["password"]

    page.fill("#first_name", user["first_name"])
    page.fill("#last_name", user["last_name"])
    page.fill("#username", user["username"])
    page.fill("#email", user["email"])
    page.fill("#password", password)
    page.fill("#confirm_password", password)


def register_test_user(page, user):
    """Create a user through the API for login tests."""

    response = page.request.post(
        f"{BASE_URL}/register",
        data=user,
    )

    assert response.status == 201


def test_register_valid_user(page, fastapi_server):
    """Valid registration displays a success message."""

    user = create_user_data()

    page.goto(f"{BASE_URL}/register")

    fill_registration_form(page, user)

    with page.expect_response(
        lambda response:
            response.url.endswith("/register")
            and response.request.method == "POST"
    ) as response_info:

        page.get_by_role(
            "button",
            name="Register",
            exact=True,
        ).click()

    assert response_info.value.status == 201

    expect(
        page.locator("#message")
    ).to_have_text("Registration successful!")


def test_login_valid_user(page, fastapi_server):
    """Correct credentials produce a stored, valid JWT."""

    user = create_user_data()
    register_test_user(page, user)

    page.goto(f"{BASE_URL}/login")

    page.fill("#email", user["email"])
    page.fill("#password", user["password"])

    with page.expect_response(
        lambda response:
            response.url.endswith("/users/me")
            and response.request.method == "GET"
    ) as profile_info:

        with page.expect_response(
            lambda response:
                response.url.endswith("/login")
                and response.request.method == "POST"
        ) as response_info:

            page.get_by_role(
                "button",
                name="Login",
                exact=True,
            ).click()

    assert response_info.value.status == 200
    assert profile_info.value.status == 200

    expect(
        page.locator("#message")
    ).to_have_text("Login successful!")

    token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    assert token is not None
    assert len(token.split(".")) == 3

    profile = profile_info.value.json()
    assert profile["email"] == user["email"]

def test_register_short_password(page, fastapi_server):
    """Short passwords display a validation error."""

    user = create_user_data()

    page.goto(f"{BASE_URL}/register")

    fill_registration_form(
        page,
        user,
        password="Ab1",
    )

    page.get_by_role(
        "button",
        name="Register",
        exact=True,
    ).click()

    expect(
        page.locator("#message")
    ).to_have_text(
        "Password must be at least 6 characters."
    )

    expect(
        page.locator("#message")
    ).to_have_class("error")


def test_login_wrong_password(page, fastapi_server):
    """Incorrect credentials return HTTP 401."""

    user = create_user_data()
    register_test_user(page, user)

    page.goto(f"{BASE_URL}/login")

    page.fill("#email", user["email"])
    page.fill("#password", "WrongPassword123")

    with page.expect_response(
        lambda response:
            response.url.endswith("/login")
            and response.request.method == "POST"
    ) as response_info:

        page.get_by_role(
            "button",
            name="Login",
            exact=True,
        ).click()

    assert response_info.value.status == 401

    expect(
        page.locator("#message")
    ).to_have_text("Invalid email or password.")

    expect(
        page.locator("#message")
    ).to_have_class("error")

    token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    assert token is None