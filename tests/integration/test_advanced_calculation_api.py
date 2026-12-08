"""Integration tests for advanced calculation API endpoints."""

import pytest

from app.models.calculation import Calculation
from app.models.user import User


# ============================================================
# AUTHENTICATION FIXTURE
# ============================================================

@pytest.fixture
def authenticated_client(client, test_user):
    """Provide an authenticated API client."""

    token = User.create_access_token(
        {"sub": str(test_user.id)}
    )

    client.headers["Authorization"] = f"Bearer {token}"

    try:
        yield client
    finally:
        client.headers.pop("Authorization", None)


# ============================================================
# STANDALONE API: VALID OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "endpoint,a,b,expected",
    [
        ("/power", 2, 5, 32),
        ("/power", 2, -3, 0.125),
        ("/power", 9, 0.5, 3),
        ("/power", -2, 3, -8),
        ("/power", 0, 0, 1),
        ("/modulus", 17, 5, 2),
        ("/modulus", -17, 5, 3),
        ("/modulus", 17, -5, -3),
        ("/modulus", 5.5, 2, 1.5),
        ("/modulus", 10, 5, 0),
    ],
)
def test_standalone_advanced_operations(
    client,
    db_session,
    endpoint,
    a,
    b,
    expected,
):
    """Verify public advanced operations without persistence."""

    assert "Authorization" not in client.headers

    count_before = db_session.query(Calculation).count()

    response = client.post(
        endpoint,
        json={"a": a, "b": b},
    )

    assert response.status_code == 200
    assert response.json()["result"] == pytest.approx(
        expected
    )

    # Public operations must not create database records.
    count_after = db_session.query(Calculation).count()

    assert count_after == count_before


# ============================================================
# STANDALONE API: INVALID OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "endpoint,payload",
    [
        ("/power", {"a": 0, "b": -1}),
        ("/power", {"a": -4, "b": 0.5}),
        ("/power", {"a": 10, "b": 1000}),
        ("/power", {"a": "NaN", "b": 2}),
        ("/power", {"a": 2, "b": "Infinity"}),
        ("/power", {"a": "invalid", "b": 2}),
        ("/modulus", {"a": 10, "b": 0}),
        ("/modulus", {"a": 10, "b": -0.0}),
        ("/modulus", {"a": "NaN", "b": 5}),
        ("/modulus", {"a": 5, "b": "Infinity"}),
        ("/modulus", {"a": 10}),
        ("/modulus", {"a": 10, "b": "invalid"}),
    ],
)
def test_standalone_advanced_operations_invalid(
    client,
    endpoint,
    payload,
):
    """Reject invalid standalone calculation requests."""

    response = client.post(
        endpoint,
        json=payload,
    )

    assert response.status_code == 400
    assert "error" in response.json()


# ============================================================
# BREAD API: INVALID CREATE REQUESTS
# ============================================================

INVALID_CALCULATIONS = [
    {"a": 0, "b": -1, "type": "Power"},
    {"a": -4, "b": 0.5, "type": "Power"},
    {"a": 10, "b": 1000, "type": "Power"},
    {"a": 10, "b": 0, "type": "Mod"},
    {"a": "NaN", "b": 2, "type": "Power"},
    {"a": 5, "b": "Infinity", "type": "Mod"},
]


@pytest.mark.parametrize(
    "payload",
    INVALID_CALCULATIONS,
)
def test_invalid_advanced_calculation_not_saved(
    authenticated_client,
    db_session,
    payload,
):
    """Invalid calculations must not be persisted."""

    count_before = db_session.query(Calculation).count()

    response = authenticated_client.post(
        "/calculations",
        json=payload,
    )

    assert response.status_code == 400
    assert "error" in response.json()

    db_session.expire_all()

    count_after = db_session.query(Calculation).count()

    assert count_after == count_before


# ============================================================
# BREAD API: INVALID UPDATES
# ============================================================

@pytest.mark.parametrize(
    "payload",
    INVALID_CALCULATIONS,
)
def test_invalid_advanced_update_preserves_record(
    authenticated_client,
    db_session,
    payload,
):
    """Failed updates must preserve existing calculation data."""

    created = authenticated_client.post(
        "/calculations",
        json={
            "a": 2,
            "b": 5,
            "type": "Power",
        },
    )

    assert created.status_code == 201

    original = created.json()
    calculation_id = original["id"]

    response = authenticated_client.put(
        f"/calculations/{calculation_id}",
        json=payload,
    )

    assert response.status_code == 400
    assert "error" in response.json()

    # Verify that the API still returns the original record.
    response = authenticated_client.get(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 200
    assert response.json() == original

    # Verify that the database record also remains unchanged.
    db_session.expire_all()

    stored = db_session.get(
        Calculation,
        calculation_id,
    )

    assert stored is not None
    assert stored.type == "Power"
    assert stored.a == 2
    assert stored.b == 5
    assert stored.result == pytest.approx(32)


# ============================================================
# AUTHENTICATION: MISSING OR INVALID JWT
# ============================================================

@pytest.mark.parametrize(
    "operation,a,b",
    [
        ("Power", 2, 5),
        ("Mod", 17, 5),
    ],
)
@pytest.mark.parametrize(
    "authorization",
    [
        None,
        "Bearer invalid-token",
    ],
)
@pytest.mark.parametrize(
    "method",
    ["POST", "PUT"],
)
def test_advanced_calculation_requires_authentication(
    authenticated_client,
    db_session,
    operation,
    a,
    b,
    authorization,
    method,
):
    """Protect advanced calculation creation and updates."""

    # Create an existing record while authenticated.
    created = authenticated_client.post(
        "/calculations",
        json={
            "a": 10,
            "b": 5,
            "type": "Add",
        },
    )

    assert created.status_code == 201

    calculation_id = created.json()["id"]

    count_before = db_session.query(Calculation).count()

    # Remove the valid JWT.
    authenticated_client.headers.pop(
        "Authorization",
        None,
    )

    if authorization is not None:
        authenticated_client.headers[
            "Authorization"
        ] = authorization

    path = (
        "/calculations"
        if method == "POST"
        else f"/calculations/{calculation_id}"
    )

    response = authenticated_client.request(
        method,
        path,
        json={
            "a": a,
            "b": b,
            "type": operation,
        },
    )

    assert response.status_code == 401
    assert "error" in response.json()

    # Verify unauthorized requests did not change the database.
    db_session.expire_all()

    assert db_session.query(Calculation).count() == count_before

    stored = db_session.get(
        Calculation,
        calculation_id,
    )

    assert stored is not None
    assert stored.type == "Add"
    assert stored.a == 10
    assert stored.b == 5
    assert stored.result == pytest.approx(15)


# ============================================================
# AUTHORIZATION: USER OWNERSHIP
# ============================================================

@pytest.mark.parametrize(
    "seed_users",
    [1],
    indirect=True,
)
@pytest.mark.parametrize(
    "operation,a,b,expected",
    [
        ("Power", 2, 5, 32),
        ("Mod", 17, 5, 2),
    ],
)
def test_advanced_calculation_user_isolation(
    authenticated_client,
    test_user,
    seed_users,
    operation,
    a,
    b,
    expected,
):
    """Prevent other users from accessing advanced calculations."""

    client = authenticated_client

    owner_authorization = client.headers["Authorization"]

    # Create a calculation as the first user.
    created = client.post(
        "/calculations",
        json={
            "a": a,
            "b": b,
            "type": operation,
        },
    )

    assert created.status_code == 201

    original = created.json()
    calculation_id = original["id"]

    assert original["user_id"] == str(test_user.id)
    assert original["result"] == pytest.approx(expected)

    # Authenticate as a different user.
    second_user = seed_users[0]

    second_token = User.create_access_token(
        {"sub": str(second_user.id)}
    )

    client.headers["Authorization"] = (
        f"Bearer {second_token}"
    )

    try:
        # BROWSE: Owner's calculations must not be visible.
        response = client.get("/calculations")

        assert response.status_code == 200
        assert response.json() == []

        # READ: Cannot access another user's calculation.
        response = client.get(
            f"/calculations/{calculation_id}"
        )

        assert response.status_code == 404

        # EDIT: Cannot change another user's calculation.
        response = client.put(
            f"/calculations/{calculation_id}",
            json={
                "a": 100,
                "b": 2,
                "type": "Power",
            },
        )

        assert response.status_code == 404

        # DELETE: Cannot delete another user's calculation.
        response = client.delete(
            f"/calculations/{calculation_id}"
        )

        assert response.status_code == 404

        # The second user can create their own calculation.
        second_calculation = client.post(
            "/calculations",
            json={
                "a": 17,
                "b": 5,
                "type": "Mod",
            },
        )

        assert second_calculation.status_code == 201

        second_data = second_calculation.json()

        assert second_data["user_id"] == str(second_user.id)
        assert second_data["result"] == pytest.approx(2)

        # Only the second user's calculation should appear.
        response = client.get("/calculations")

        assert response.status_code == 200

        assert {
            item["id"] for item in response.json()
        } == {second_data["id"]}

    finally:
        # Restore the original owner's authorization.
        client.headers["Authorization"] = owner_authorization

    # Verify the original record remains unchanged.
    response = client.get(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 200
    assert response.json() == original
