"""Integration tests for Calculation BREAD API endpoints."""

import pytest

from app.models.calculation import Calculation
from app.models.user import User
from app.operations.factory import CalculationFactory

def sample_calculation():
    """Return a valid calculation request."""
    return {
        "a": 10.0,
        "b": 5.0,
        "type": "Add",
    }


@pytest.fixture(autouse=True)
def authenticate_client(client, test_user):
    """Authenticate calculation API requests."""

    token = User.create_access_token(
        {"sub": str(test_user.id)}
    )

    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    yield

    client.headers.pop("Authorization", None)


# ============================================================
# ADD - POST /calculations
# ============================================================



def test_create_calculation(client, db_session, test_user):
    """Create a calculation and verify database persistence."""

    response = client.post(
        "/calculations",
        json=sample_calculation(),
    )

    assert response.status_code == 201

    data = response.json()

    assert "id" in data
    assert data["user_id"] == str(test_user.id)
    assert data["a"] == 10.0
    assert data["b"] == 5.0
    assert data["type"] == "Add"
    assert data["result"] == 15.0

    stored = db_session.get(Calculation, data["id"])

    assert stored is not None
    assert stored.result == 15.0
    assert stored.type == "Add"
    assert stored.user_id == test_user.id


# ============================================================
# BROWSE - GET /calculations
# ============================================================

def test_browse_calculations(client, test_user):
    """Retrieve calculations belonging to the logged-in user."""

    first = client.post(
        "/calculations",
        json={"a": 10.0, "b": 5.0, "type": "Add"},
    )

    second = client.post(
        "/calculations",
        json={"a": 20.0, "b": 4.0, "type": "Divide"},
    )

    assert first.status_code == 201
    assert second.status_code == 201

    response = client.get("/calculations")

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)
    assert len(data) == 2
    assert all(
        item["user_id"] == str(test_user.id)
        for item in data
    )    
    ids = {item["id"] for item in data}

    assert first.json()["id"] in ids
    assert second.json()["id"] in ids


# ============================================================
# READ - GET /calculations/{id}
# ============================================================

def test_read_calculation(client, test_user):
    """Retrieve one calculation by its ID."""

    created = client.post(
        "/calculations",
        json=sample_calculation(),
    )

    assert created.status_code == 201
    calculation_id = created.json()["id"]

    response = client.get(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == calculation_id
    assert data["user_id"] == str(test_user.id)
    assert data["a"] == 10.0
    assert data["b"] == 5.0
    assert data["type"] == "Add"
    assert data["result"] == 15.0


# ============================================================
# EDIT - PUT /calculations/{id}
# ============================================================

def test_update_calculation(client, db_session, test_user):
    """Update calculation inputs and recompute the result."""

    created = client.post(
        "/calculations",
        json=sample_calculation(),
    )

    assert created.status_code == 201
    calculation_id = created.json()["id"]

    response = client.put(
        f"/calculations/{calculation_id}",
        json={
            "a": 20.0,
            "b": 4.0,
            "type": "Divide",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == calculation_id
    assert data["user_id"] == str(test_user.id)
    assert data["a"] == 20.0
    assert data["b"] == 4.0
    assert data["type"] == "Divide"
    assert data["result"] == 5.0

    # Verify the database contains the updated record.
    db_session.expire_all()
    stored = db_session.get(Calculation, calculation_id)

    assert stored is not None
    assert stored.type == "Divide"
    assert stored.result == 5.0
    assert stored.user_id == test_user.id


# ============================================================
# DELETE - DELETE /calculations/{id}
# ============================================================

def test_delete_calculation(client, db_session):
    """Delete a calculation from the database."""

    created = client.post(
        "/calculations",
        json=sample_calculation(),
    )

    assert created.status_code == 201
    calculation_id = created.json()["id"]

    response = client.delete(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 204
    assert response.content == b""

    # Confirm the record no longer exists.
    db_session.expire_all()

    stored = db_session.get(Calculation, calculation_id)

    assert stored is None

    # Reading the deleted record should return 404.
    missing = client.get(
        f"/calculations/{calculation_id}"
    )

    assert missing.status_code == 404


# ============================================================
# TEST ALL ARITHMETIC OPERATIONS
# ============================================================

@pytest.mark.parametrize(
    "operation,expected",
    [
        ("Add", 15.0),
        ("Sub", 5.0),
        ("Multiply", 50.0),
        ("Divide", 2.0),
        ("Power", 100000.0),
        ("Mod", 0.0),
    ],
)
def test_arithmetic_operations(client, operation, expected):
    """Verify all supported calculation operations."""

    response = client.post(
        "/calculations",
        json={
            "a": 10.0,
            "b": 5.0,
            "type": operation,
        },
    )

    assert response.status_code == 201
    assert response.json()["type"] == operation
    assert response.json()["result"] == expected


# ============================================================
# INVALID REQUEST VALIDATION
# ============================================================

@pytest.mark.parametrize(
    "payload",
    [
        {"a": 10.0, "b": 0.0, "type": "Divide"},
        {"a": 10.0, "b": 5.0, "type": "Unknown"},
        {"a": "invalid", "b": 5.0, "type": "Add"},
        {"a": 10.0, "type": "Add"},
        {"a": 10.0, "b": 5.0},
    ],
)
def test_invalid_calculation(client, payload):
    """Invalid calculation requests should return 400."""

    response = client.post(
        "/calculations",
        json=payload,
    )

    assert response.status_code == 400
    assert "error" in response.json()


# ============================================================
# NONEXISTENT CALCULATION
# ============================================================

def test_read_nonexistent_calculation(client):
    """Reading a missing calculation returns 404."""

    response = client.get("/calculations/999999")

    assert response.status_code == 404
    assert response.json()["error"] == "Calculation not found"


def test_update_nonexistent_calculation(client):
    """Updating a missing calculation returns 404."""

    response = client.put(
        "/calculations/999999",
        json=sample_calculation(),
    )

    assert response.status_code == 404


def test_delete_nonexistent_calculation(client):
    """Deleting a missing calculation returns 404."""

    response = client.delete("/calculations/999999")

    assert response.status_code == 404


# ============================================================
# INVALID UPDATE SHOULD PRESERVE SAVED DATA
# ============================================================

def test_invalid_update_preserves_calculation(client):
    """Reject division by zero without changing stored data."""

    created = client.post(
        "/calculations",
        json=sample_calculation(),
    )

    assert created.status_code == 201
    calculation_id = created.json()["id"]

    invalid_update = client.put(
        f"/calculations/{calculation_id}",
        json={
            "a": 20.0,
            "b": 0.0,
            "type": "Divide",
        },
    )

    assert invalid_update.status_code == 400

    # Original calculation must remain unchanged.
    response = client.get(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 200
    assert response.json()["type"] == "Add"
    assert response.json()["result"] == 15.0


# ============================================================
# INVALID PATH PARAMETER
# ============================================================

def test_invalid_calculation_id(client):
    """Non-integer calculation IDs should return 400."""

    response = client.get("/calculations/not-a-number")

    assert response.status_code == 400
    assert "error" in response.json()


def test_create_calculation_factory_error(
    client, monkeypatch
):
    """Unexpected calculation ValueError returns 400."""

    def mock_calculate(*args, **kwargs):
        raise ValueError("Calculation failed")

    monkeypatch.setattr(
        CalculationFactory,
        "calculate",
        mock_calculate,
    )

    response = client.post(
        "/calculations",
        json=sample_calculation(),
    )

    assert response.status_code == 400
    assert response.json()["error"] == "Calculation failed"


def test_update_calculation_factory_error(
    client, monkeypatch
):
    """Failed recalculation returns 400."""

    created = client.post(
        "/calculations",
        json=sample_calculation(),
    )

    assert created.status_code == 201
    calculation_id = created.json()["id"]

    def mock_calculate(*args, **kwargs):
        raise ValueError("Update calculation failed")

    monkeypatch.setattr(
        CalculationFactory,
        "calculate",
        mock_calculate,
    )

    response = client.put(
        f"/calculations/{calculation_id}",
        json={
            "a": 20.0,
            "b": 4.0,
            "type": "Divide",
        },
    )

    assert response.status_code == 400
    assert response.json()["error"] == (
        "Update calculation failed"
    )


# ============================================================
# UNAUTHORIZED ACCESS
# ============================================================

@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/calculations"),
        ("GET", "/calculations/1"),
        ("POST", "/calculations"),
        ("PUT", "/calculations/1"),
        ("DELETE", "/calculations/1"),
    ],
)
@pytest.mark.parametrize(
    "authorization",
    [None, "Bearer invalid-token"],
)
def test_unauthorized_calculations(
    client, method, path, authorization
):
    """Reject requests with missing or invalid JWT tokens."""

    client.headers.pop("Authorization", None)

    if authorization is not None:
        client.headers["Authorization"] = authorization

    if method in ("POST", "PUT"):
        response = client.request(
            method,
            path,
            json=sample_calculation(),
        )
    else:
        response = client.request(method, path)

    assert response.status_code == 401
    assert "error" in response.json()


# ============================================================
# USER OWNERSHIP AND DATA ISOLATION
# ============================================================

@pytest.mark.parametrize(
    "seed_users", [1], indirect=True
)
def test_calculation_user_isolation(
    client, test_user, seed_users
):
    """Users cannot access another user's calculations."""

    # Save the first user's authorization header.
    owner_authorization = client.headers["Authorization"]

    # Create a calculation as the first user.
    created = client.post(
        "/calculations",
        json=sample_calculation(),
    )

    assert created.status_code == 201

    calculation_id = created.json()["id"]

    assert created.json()["user_id"] == str(test_user.id)

    # Authenticate as the second user.
    second_user = seed_users[0]

    second_token = User.create_access_token(
        {"sub": str(second_user.id)}
    )

    client.headers["Authorization"] = (
        f"Bearer {second_token}"
    )

    # BROWSE - First user's calculations must not appear.
    response = client.get("/calculations")

    assert response.status_code == 200
    assert response.json() == []

    # ADD - Second user creates their own calculation.
    second_calculation = client.post(
        "/calculations",
        json={
            "a": 8.0,
            "b": 5.0,
            "type": "Multiply",
        },
    )

    assert second_calculation.status_code == 201

    assert second_calculation.json()["user_id"] == str(
        second_user.id
    )

    # BROWSE - Only the second user's calculation appears.
    response = client.get("/calculations")

    assert response.status_code == 200
    assert len(response.json()) == 1

    assert response.json()[0]["id"] == (
        second_calculation.json()["id"]
    )

    # READ - Cannot read the first user's calculation.
    response = client.get(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 404

    # EDIT - Cannot update the first user's calculation.
    response = client.put(
        f"/calculations/{calculation_id}",
        json={
            "a": 100.0,
            "b": 5.0,
            "type": "Multiply",
        },
    )

    assert response.status_code == 404

    # DELETE - Cannot delete the first user's calculation.
    response = client.delete(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 404

    # Switch back to the first user.
    client.headers["Authorization"] = owner_authorization

    # Verify the original calculation remains unchanged.
    response = client.get(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 200
    assert response.json()["result"] == 15.0
    assert response.json()["type"] == "Add"

    # Verify the first user only sees their own calculation.
    response = client.get("/calculations")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == calculation_id


# ============================================================
# NONFINITE CALCULATION RESULTS
# ============================================================

def test_create_nonfinite_calculation(client):
    """Reject calculation results that overflow."""

    response = client.post(
        "/calculations",
        json={
            "a": 1e308,
            "b": 1e308,
            "type": "Multiply",
        },
    )

    assert response.status_code == 400
    assert response.json()["error"] == (
        "Result must be finite"
    )

    # Verify the invalid calculation was not saved.
    response = client.get("/calculations")

    assert response.status_code == 200
    assert response.json() == []


def test_update_nonfinite_calculation(client):
    """Reject overflow without changing existing data."""

    created = client.post(
        "/calculations",
        json=sample_calculation(),
    )

    assert created.status_code == 201

    calculation_id = created.json()["id"]

    response = client.put(
        f"/calculations/{calculation_id}",
        json={
            "a": 1e308,
            "b": 1e308,
            "type": "Multiply",
        },
    )

    assert response.status_code == 400
    assert response.json()["error"] == (
        "Result must be finite"
    )

    # Verify that the original calculation is unchanged.
    response = client.get(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 200
    assert response.json()["a"] == 10.0
    assert response.json()["b"] == 5.0
    assert response.json()["type"] == "Add"
    assert response.json()["result"] == 15.0


@pytest.mark.parametrize(
    "operation,a,b,expected",
    [
        ("Power", 2, 5, 32),
        ("Mod", 17, 5, 2),
    ],
)
def test_advanced_calculation_bread(
    client,
    db_session,
    test_user,
    operation,
    a,
    b,
    expected,
):
    """Verify the complete advanced calculation lifecycle."""

    # ADD
    created = client.post(
        "/calculations",
        json={
            "a": a,
            "b": b,
            "type": operation,
        },
    )

    assert created.status_code == 201
    data = created.json()

    calculation_id = data["id"]

    assert data["type"] == operation
    assert data["result"] == pytest.approx(expected)
    assert data["user_id"] == str(test_user.id)

    # Verify database persistence.
    stored = db_session.get(Calculation, calculation_id)

    assert stored is not None
    assert stored.type == operation
    assert stored.result == pytest.approx(expected)

    # BROWSE
    response = client.get("/calculations")

    assert response.status_code == 200
    assert calculation_id in {
        item["id"] for item in response.json()
    }

    # READ
    response = client.get(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 200
    assert response.json()["result"] == pytest.approx(
        expected
    )

    # EDIT
    if operation == "Power":
        updated_type = "Mod"
        updated_a = 17
        updated_b = 5
        updated_result = 2
    else:
        updated_type = "Power"
        updated_a = 2
        updated_b = 5
        updated_result = 32

    response = client.put(
        f"/calculations/{calculation_id}",
        json={
            "a": updated_a,
            "b": updated_b,
            "type": updated_type,
        },
    )

    assert response.status_code == 200
    assert response.json()["type"] == updated_type
    assert response.json()["result"] == pytest.approx(
        updated_result
    )

    db_session.expire_all()
    stored = db_session.get(Calculation, calculation_id)

    assert stored.type == updated_type
    assert stored.result == pytest.approx(updated_result)

    # DELETE
    response = client.delete(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 204

    db_session.expire_all()

    assert db_session.get(
        Calculation, calculation_id
    ) is None

    response = client.get(
        f"/calculations/{calculation_id}"
    )

    assert response.status_code == 404
