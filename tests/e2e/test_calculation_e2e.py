from uuid import uuid4

import pytest
from playwright.sync_api import expect


BASE_URL = "http://localhost:8000"

pytestmark = pytest.mark.e2e


def create_test_user(page):
    """Register a unique user for calculation testing."""

    unique_id = uuid4().hex[:12]

    user = {
        "first_name": "Test",
        "last_name": "User",
        "username": f"user_{unique_id}",
        "email": f"user_{unique_id}@example.com",
        "password": "SecurePass123",
    }

    response = page.request.post(
        f"{BASE_URL}/register",
        data=user,
    )

    assert response.status == 201

    return user


def login_user(page, user):
    """Log in and navigate to the calculation dashboard."""

    page.goto(f"{BASE_URL}/login")

    page.fill("#email", user["email"])
    page.fill("#password", user["password"])

    page.get_by_role(
        "button",
        name="Login",
        exact=True,
    ).click()

    expect(
        page.locator("#message")
    ).to_have_text("Login successful!")

    page.locator("#calculations-link").click()

    expect(page).to_have_url(
        f"{BASE_URL}/my-calculations"
    )

    expect(
        page.get_by_role(
            "heading",
            name="My Calculations",
            exact=True,
        )
    ).to_be_visible()


def create_calculation(
    page, a="10", b="5", operation="Add"
):
    """Create a calculation through the dashboard."""

    page.fill("#a", a)
    page.fill("#b", b)
    page.select_option("#type", operation)

    page.locator("#save-button").click()

    expect(
        page.locator("#message")
    ).to_have_text(
        "Calculation created successfully!"
    )


# ============================================================
# POSITIVE BREAD END-TO-END TEST
# ============================================================

def test_calculation_bread(
    page, fastapi_server, db_session
):
    """Verify all five BREAD operations through the UI."""

    user = create_test_user(page)
    login_user(page, user)

    # Verify that a new user has no calculations.
    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)

    # ADD
    create_calculation(page)

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(1)

    row = page.locator("#calculation-list tr").first

    expect(
        row.locator("td").nth(4)
    ).to_have_text("15")

    calculation_id = row.get_attribute("data-id")

    assert calculation_id is not None

    row = page.locator(
        f'tr[data-id="{calculation_id}"]'
    )

    # BROWSE
    # Refresh to verify persistence in PostgreSQL.
    page.reload()

    expect(row).to_be_visible()

    expect(
        row.locator("td").nth(4)
    ).to_have_text("15")

    # READ
    row.get_by_role(
        "button",
        name="View",
        exact=True,
    ).click()

    expect(
        page.locator("#details")
    ).to_contain_text("Result: 15")

    expect(
        page.locator("#details")
    ).to_contain_text(f"ID: {calculation_id}")

    # EDIT
    row.get_by_role(
        "button",
        name="Edit",
        exact=True,
    ).click()

    expect(
        page.locator("#form-title")
    ).to_have_text("Edit Calculation")

    expect(
        page.locator("#a")
    ).to_have_value("10")

    expect(
        page.locator("#b")
    ).to_have_value("5")

    expect(
        page.locator("#type")
    ).to_have_value("Add")

    page.fill("#a", "20")
    page.fill("#b", "4")

    page.select_option(
        "#type", "Multiply"
    )

    page.locator("#save-button").click()

    expect(
        page.locator("#message")
    ).to_have_text(
        "Calculation updated successfully!"
    )

    expect(
        row.locator("td").nth(4)
    ).to_have_text("80")

    # Verify no duplicate calculation was created.
    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(1)

    # Verify updated values persist.
    page.reload()

    expect(
        row.locator("td").nth(4)
    ).to_have_text("80")

    # Create another record to verify deletion isolation.
    create_calculation(
        page,
        a="8",
        b="5",
        operation="Multiply",
    )

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(2)

    # DELETE
    page.once(
        "dialog",
        lambda dialog: dialog.accept(),
    )

    row.get_by_role(
        "button",
        name="Delete",
        exact=True,
    ).click()

    expect(
        page.locator("#message")
    ).to_have_text(
        "Calculation deleted successfully!"
    )

    expect(row).to_have_count(0)

    # Verify that the second calculation remains.
    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(1)

    expect(
        page.locator("#calculation-list tr")
        .first.locator("td").nth(4)
    ).to_have_text("40")

    # Verify deletion persists after refreshing.
    page.reload()

    expect(row).to_have_count(0)

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(1)

    expect(
        page.locator("#calculation-list tr")
        .first.locator("td").nth(4)
    ).to_have_text("40")


# ============================================================
# SUPPORTED CALCULATION OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "a,b,operation,expected",
    [
        ("10", "5", "Add", "15"),
        ("20", "5", "Sub", "15"),
        ("8", "5", "Multiply", "40"),
        ("20", "4", "Divide", "5"),
        ("2.5", "3.5", "Add", "6"),
        ("-10", "5", "Multiply", "-50"),
        ("0", "5", "Add", "5"),

        # Advanced calculation operations
        ("2", "5", "Power", "32"),
        ("2", "-3", "Power", "0.125"),
        ("9", "0.5", "Power", "3"),
        ("-2", "3", "Power", "-8"),
        ("0", "0", "Power", "1"),
        ("17", "5", "Mod", "2"),
        ("-17", "5", "Mod", "3"),
        ("5.5", "2", "Mod", "1.5"),
    ],
)
def test_calculation_operations(
    page,
    fastapi_server,
    db_session,
    a,
    b,
    operation,
    expected,
):
    """Verify supported operations through the dashboard."""

    user = create_test_user(page)
    login_user(page, user)

    create_calculation(
        page,
        a=a,
        b=b,
        operation=operation,
    )

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(1)

    row = page.locator(
        "#calculation-list tr"
    ).first

    expect(
        row.locator("td").nth(3)
    ).to_have_text(operation)

    expect(
        row.locator("td").nth(4)
    ).to_have_text(expected)


# ============================================================
# NEGATIVE PLAYWRIGHT E2E TESTS
# ============================================================

def test_division_by_zero(
    page, fastapi_server, db_session
):
    """Verify client-side division-by-zero validation."""

    user = create_test_user(page)
    login_user(page, user)

    page.fill("#a", "10")
    page.fill("#b", "0")
    page.select_option("#type", "Divide")

    page.locator("#save-button").click()

    expect(
        page.locator("#message")
    ).to_have_text("Cannot divide by zero.")

    expect(
        page.locator("#message")
    ).to_have_class("error")

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)


@pytest.mark.parametrize(
    "a,b,missing_field",
    [
        ("", "5", "#a"),
        ("10", "", "#b"),
    ],
)
def test_missing_operand(
    page, fastapi_server, db_session,
    a, b, missing_field
):
    """Verify that both operands are required."""

    user = create_test_user(page)
    login_user(page, user)

    page.fill("#a", a)
    page.fill("#b", b)

    page.locator("#save-button").click()

    assert page.locator(missing_field).evaluate(
        "(element) => element.validity.valueMissing"
    )

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)


@pytest.mark.parametrize(
    "payload",
    [
        {"a": "invalid", "b": 5, "type": "Add"},
        {"a": 10, "b": 5, "type": "Unknown"},
        {"a": 10, "b": 0, "type": "Divide"},
    ],
)
def test_invalid_api_input(
    page, fastapi_server, db_session, payload
):
    """Verify backend rejection of invalid inputs."""

    user = create_test_user(page)
    login_user(page, user)

    token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    assert token is not None

    response = page.request.post(
        f"{BASE_URL}/calculations",
        headers={
            "Authorization": f"Bearer {token}"
        },
        data=payload,
    )

    assert response.status == 400
    assert "error" in response.json()

    page.reload()

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)


# ============================================================
# AUTHENTICATION AND AUTHORIZATION
# ============================================================

def test_unauthorized_access(
    page, fastapi_server, db_session
):
    """Verify that unauthenticated access is rejected."""

    page.goto(f"{BASE_URL}/login")

    page.evaluate(
        "localStorage.removeItem('access_token')"
    )

    page.goto(f"{BASE_URL}/my-calculations")

    expect(page).to_have_url(
        f"{BASE_URL}/login"
    )

    # Unauthorized Browse request
    response = page.request.get(
        f"{BASE_URL}/calculations"
    )

    assert response.status == 401

    # Unauthorized Add request
    response = page.request.post(
        f"{BASE_URL}/calculations",
        data={
            "a": 10,
            "b": 5,
            "type": "Add",
        },
    )

    assert response.status == 401


def test_calculation_logout(
    page, fastapi_server, db_session
):
    """Verify that logout removes dashboard access."""

    user = create_test_user(page)
    login_user(page, user)

    create_calculation(page)

    page.locator("#logout").click()

    expect(page).to_have_url(
        f"{BASE_URL}/login"
    )

    token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    assert token is None

    page.goto(f"{BASE_URL}/my-calculations")

    expect(page).to_have_url(
        f"{BASE_URL}/login"
    )


def test_calculation_user_isolation(
    page, fastapi_server, db_session
):
    """Verify that users cannot access another user's data."""

    # Register and authenticate the first user.
    first_user = create_test_user(page)
    login_user(page, first_user)

    create_calculation(page)

    row = page.locator(
        "#calculation-list tr"
    ).first

    calculation_id = row.get_attribute("data-id")

    assert calculation_id is not None

    # Logout the first user.
    page.locator("#logout").click()

    expect(page).to_have_url(
        f"{BASE_URL}/login"
    )

    # Register and authenticate the second user.
    second_user = create_test_user(page)
    login_user(page, second_user)

    token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    assert token is not None

    headers = {
        "Authorization": f"Bearer {token}"
    }

    # BROWSE - Second user cannot see first user's data.
    response = page.request.get(
        f"{BASE_URL}/calculations",
        headers=headers,
    )

    assert response.status == 200
    assert response.json() == []

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)

    url = (
        f"{BASE_URL}/calculations/{calculation_id}"
    )

    # READ - Cannot retrieve first user's calculation.
    response = page.request.get(
        url,
        headers=headers,
    )

    assert response.status == 404

    # EDIT - Cannot modify first user's calculation.
    response = page.request.put(
        url,
        headers=headers,
        data={
            "a": 100,
            "b": 5,
            "type": "Multiply",
        },
    )

    assert response.status == 404

    # DELETE - Cannot remove first user's calculation.
    response = page.request.delete(
        url,
        headers=headers,
    )

    assert response.status == 404

    # Logout the second user.
    page.locator("#logout").click()

    expect(page).to_have_url(
        f"{BASE_URL}/login"
    )

    # Login again as the original owner.
    login_user(page, first_user)

    # Verify original calculation remains unchanged.
    row = page.locator(
        f'tr[data-id="{calculation_id}"]'
    )

    expect(row).to_be_visible()

    expect(
        row.locator("td").nth(4)
    ).to_have_text("15")


# ============================================================
# ERROR RESPONSE TESTS
# ============================================================

def test_calculation_not_found(
    page, fastapi_server, db_session
):
    """Verify error responses for nonexistent calculations."""

    user = create_test_user(page)
    login_user(page, user)

    token = page.evaluate(
        "localStorage.getItem('access_token')"
    )

    headers = {
        "Authorization": f"Bearer {token}"
    }

    url = f"{BASE_URL}/calculations/999999"

    response = page.request.get(
        url,
        headers=headers,
    )

    assert response.status == 404

    response = page.request.put(
        url,
        headers=headers,
        data={
            "a": 10,
            "b": 5,
            "type": "Add",
        },
    )

    assert response.status == 404

    response = page.request.delete(
        url,
        headers=headers,
    )

    assert response.status == 404


def test_invalid_calculation_update(
    page, fastapi_server, db_session
):
    """Verify that invalid edits preserve the original record."""

    user = create_test_user(page)
    login_user(page, user)

    create_calculation(page)

    row = page.locator(
        "#calculation-list tr"
    ).first

    row.get_by_role(
        "button", name="Edit", exact=True
    ).click()

    expect(
        page.locator("#form-title")
    ).to_have_text("Edit Calculation")

    page.fill("#a", "20")
    page.fill("#b", "0")
    page.select_option("#type", "Divide")

    page.locator("#save-button").click()

    expect(
        page.locator("#message")
    ).to_have_text("Cannot divide by zero.")

    expect(
        row.locator("td").nth(4)
    ).to_have_text("15")

    page.reload()

    expect(
        row.locator("td").nth(4)
    ).to_have_text("15")


def test_cancel_calculation_deletion(
    page, fastapi_server, db_session
):
    """Verify that cancelling deletion preserves data."""

    user = create_test_user(page)
    login_user(page, user)

    create_calculation(page)

    row = page.locator(
        "#calculation-list tr"
    ).first

    page.once(
        "dialog",
        lambda dialog: dialog.dismiss(),
    )

    row.get_by_role(
        "button", name="Delete", exact=True
    ).click()

    expect(row).to_be_visible()

    expect(
        row.locator("td").nth(4)
    ).to_have_text("15")

    page.reload()

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(1)

    expect(
        row.locator("td").nth(4)
    ).to_have_text("15")



# ============================================================
# ADVANCED PUBLIC CALCULATOR: VALID OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "a,b,operation,expected",
    [
        ("2", "5", "Power", "32"),
        ("2", "-3", "Power", "0.125"),
        ("9", "0.5", "Power", "3"),
        ("-2", "3", "Power", "-8"),
        ("0", "0", "Power", "1"),
        ("17", "5", "Modulus", "2"),
        ("-17", "5", "Modulus", "3"),
        ("5.5", "2", "Modulus", "1.5"),
    ],
)
def test_public_advanced_calculator(
    page,
    fastapi_server,
    db_session,
    a,
    b,
    operation,
    expected,
):
    """Verify advanced operations on the public calculator."""

    page.goto(f"{BASE_URL}/")

    # Public calculations must not require authentication.
    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is None

    page.fill("#a", a)
    page.fill("#b", b)

    page.get_by_role(
        "button",
        name=operation,
        exact=True,
    ).click()

    expect(
        page.locator("#result")
    ).to_have_text(f"Result: {expected}")

    expect(
        page.locator("#result")
    ).to_have_class("result success")


# ============================================================
# ADVANCED PUBLIC CALCULATOR: INVALID OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "a,b,operation,message",
    [
        (
            "0",
            "-1",
            "Power",
            "Zero cannot be raised to a negative power.",
        ),
        (
            "-4",
            "0.5",
            "Power",
            "Complex number results are not supported.",
        ),
        (
            "10",
            "1000",
            "Power",
            "Result exceeds the supported numeric range.",
        ),
        (
            "10",
            "0",
            "Modulus",
            "Cannot calculate modulus by zero.",
        ),
        (
            "",
            "5",
            "Power",
            "Enter valid numbers.",
        ),
        (
            "10",
            "",
            "Modulus",
            "Enter valid numbers.",
        ),
    ],
)
def test_public_advanced_calculator_invalid(
    page,
    fastapi_server,
    db_session,
    a,
    b,
    operation,
    message,
):
    """Verify public calculator validation and error feedback."""

    page.goto(f"{BASE_URL}/")

    page.fill("#a", a)
    page.fill("#b", b)

    page.get_by_role(
        "button",
        name=operation,
        exact=True,
    ).click()

    expect(
        page.locator("#result")
    ).to_contain_text(message)

    expect(
        page.locator("#result")
    ).to_have_class("result error")


# ============================================================
# ADVANCED DASHBOARD: INVALID OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "a,b,operation,message",
    [
        (
            "0",
            "-1",
            "Power",
            "Zero cannot be raised to a negative power.",
        ),
        (
            "-4",
            "0.5",
            "Power",
            "Complex number results are not supported.",
        ),
        (
            "10",
            "1000",
            "Power",
            "Result exceeds the supported numeric range.",
        ),
        (
            "10",
            "0",
            "Mod",
            "Cannot calculate modulus by zero.",
        ),
    ],
)
def test_dashboard_invalid_advanced_calculation(
    page,
    fastapi_server,
    db_session,
    a,
    b,
    operation,
    message,
):
    """Reject invalid advanced calculations through the UI."""

    user = create_test_user(page)
    login_user(page, user)

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)

    page.fill("#a", a)
    page.fill("#b", b)
    page.select_option("#type", operation)

    page.locator("#save-button").click()

    expect(
        page.locator("#message")
    ).to_contain_text(message)

    expect(
        page.locator("#message")
    ).to_have_class("error")

    # Verify no invalid calculation appears in the history.
    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)

    # Verify no invalid calculation persists in PostgreSQL.
    page.reload()

    expect(
        page.locator("#calculation-list tr")
    ).to_have_count(0)


# ============================================================
# ADVANCED CALCULATIONS: COMPLETE BREAD LIFECYCLE
# ============================================================

@pytest.mark.parametrize(
    "a,b,operation,expected,"
    "updated_a,updated_b,updated_type,updated_result",
    [
        (
            "2", "5", "Power", "32",
            "17", "5", "Mod", "2",
        ),
        (
            "17", "5", "Mod", "2",
            "2", "5", "Power", "32",
        ),
    ],
)
def test_advanced_calculation_bread(
    page,
    fastapi_server,
    db_session,
    a,
    b,
    operation,
    expected,
    updated_a,
    updated_b,
    updated_type,
    updated_result,
):
    """Verify the complete advanced calculation lifecycle."""

    user = create_test_user(page)
    login_user(page, user)

    rows = page.locator("#calculation-list tr")

    expect(rows).to_have_count(0)

    # ADD
    create_calculation(
        page,
        a=a,
        b=b,
        operation=operation,
    )

    expect(rows).to_have_count(1)

    calculation_id = rows.first.get_attribute("data-id")

    assert calculation_id is not None

    row = page.locator(
        f'tr[data-id="{calculation_id}"]'
    )

    expect(
        row.locator("td").nth(3)
    ).to_have_text(operation)

    expect(
        row.locator("td").nth(4)
    ).to_have_text(expected)

    # BROWSE: Verify persistence after refreshing.
    page.reload()

    expect(row).to_be_visible()

    expect(
        row.locator("td").nth(4)
    ).to_have_text(expected)

    # READ
    row.get_by_role(
        "button",
        name="View",
        exact=True,
    ).click()

    expect(
        page.locator("#details")
    ).to_contain_text(f"Operation: {operation}")

    expect(
        page.locator("#details")
    ).to_contain_text(f"Result: {expected}")

    # EDIT
    row.get_by_role(
        "button",
        name="Edit",
        exact=True,
    ).click()

    expect(
        page.locator("#form-title")
    ).to_have_text("Edit Calculation")

    expect(
        page.locator("#a")
    ).to_have_value(a)

    expect(
        page.locator("#b")
    ).to_have_value(b)

    expect(
        page.locator("#type")
    ).to_have_value(operation)

    page.fill("#a", updated_a)
    page.fill("#b", updated_b)

    page.select_option(
        "#type",
        updated_type,
    )

    page.locator("#save-button").click()

    expect(
        page.locator("#message")
    ).to_have_text(
        "Calculation updated successfully!"
    )

    # Verify the same record was updated.
    expect(rows).to_have_count(1)

    expect(
        row.locator("td").nth(3)
    ).to_have_text(updated_type)

    expect(
        row.locator("td").nth(4)
    ).to_have_text(updated_result)

    # Verify the updated calculation persists.
    page.reload()

    expect(row).to_be_visible()

    expect(
        row.locator("td").nth(3)
    ).to_have_text(updated_type)

    expect(
        row.locator("td").nth(4)
    ).to_have_text(updated_result)

    # DELETE: Accept the confirmation dialog.
    page.once(
        "dialog",
        lambda dialog: dialog.accept(),
    )

    row.get_by_role(
        "button",
        name="Delete",
        exact=True,
    ).click()

    expect(
        page.locator("#message")
    ).to_have_text(
        "Calculation deleted successfully!"
    )

    expect(rows).to_have_count(0)

    # Verify deletion persists after refreshing.
    page.reload()

    expect(rows).to_have_count(0)


# ============================================================
# ADVANCED CALCULATIONS: INVALID EDIT PROTECTION
# ============================================================

@pytest.mark.parametrize(
    "invalid_a,invalid_b,invalid_type,message",
    [
        (
            "17",
            "0",
            "Mod",
            "Cannot calculate modulus by zero.",
        ),
        (
            "10",
            "1000",
            "Power",
            "Result exceeds the supported numeric range.",
        ),
    ],
)
def test_invalid_advanced_edit_preserves_calculation(
    page,
    fastapi_server,
    db_session,
    invalid_a,
    invalid_b,
    invalid_type,
    message,
):
    """Verify invalid edits preserve existing saved data."""

    user = create_test_user(page)
    login_user(page, user)

    create_calculation(
        page,
        a="2",
        b="5",
        operation="Power",
    )

    rows = page.locator("#calculation-list tr")

    expect(rows).to_have_count(1)

    calculation_id = rows.first.get_attribute("data-id")

    assert calculation_id is not None

    row = page.locator(
        f'tr[data-id="{calculation_id}"]'
    )

    row.get_by_role(
        "button",
        name="Edit",
        exact=True,
    ).click()

    # Wait for the asynchronous edit request to complete.
    expect(
        page.locator("#form-title")
    ).to_have_text("Edit Calculation")

    expect(
        page.locator("#save-button")
    ).to_have_text("Update Calculation")

    # Confirm that the original calculation has been loaded.
    expect(
        page.locator("#a")
    ).to_have_value("2")

    expect(
        page.locator("#b")
    ).to_have_value("5")

    expect(
        page.locator("#type")
    ).to_have_value("Power")

    # Enter invalid calculation values only after
    # the asynchronous edit operation has completed.
    page.fill("#a", invalid_a)
    page.fill("#b", invalid_b)

    page.select_option(
        "#type",
        invalid_type,
    )

    # Confirm the intended invalid values before submission.
    expect(
        page.locator("#a")
    ).to_have_value(invalid_a)

    expect(
        page.locator("#b")
    ).to_have_value(invalid_b)

    expect(
        page.locator("#type")
    ).to_have_value(invalid_type)

    page.locator("#save-button").click()

    expect(
        page.locator("#message")
    ).to_contain_text(message)

    expect(
        page.locator("#message")
    ).to_have_class("error")

    # Original calculation must remain unchanged.
    expect(
        row.locator("td").nth(1)
    ).to_have_text("2")

    expect(
        row.locator("td").nth(2)
    ).to_have_text("5")

    expect(
        row.locator("td").nth(3)
    ).to_have_text("Power")

    expect(
        row.locator("td").nth(4)
    ).to_have_text("32")

    # Cancel the invalid edit.
    page.locator("#cancel-edit").click()

    expect(
        page.locator("#form-title")
    ).to_have_text("Add Calculation")

    # Verify the original values persist after refreshing.
    page.reload()

    expect(rows).to_have_count(1)

    expect(row).to_be_visible()

    expect(
        row.locator("td").nth(1)
    ).to_have_text("2")

    expect(
        row.locator("td").nth(2)
    ).to_have_text("5")

    expect(
        row.locator("td").nth(3)
    ).to_have_text("Power")

    expect(
        row.locator("td").nth(4)
    ).to_have_text("32")
