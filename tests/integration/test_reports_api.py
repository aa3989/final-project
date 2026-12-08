
"""Integration tests for authenticated reporting endpoints."""

from datetime import datetime, timezone

import pytest

from app.models.calculation import Calculation
from app.models.user import User


@pytest.fixture
def authenticated_client(client, test_user):
    """Authenticate requests as the existing test user."""

    token = User.create_access_token(
        {"sub": str(test_user.id)}
    )

    client.headers.update(
        {"Authorization": f"Bearer {token}"}
    )

    try:
        yield client
    finally:
        client.headers.pop("Authorization", None)


@pytest.fixture
def saved_report_calculations(db_session, test_user):
    """Create two saved calculations for reporting tests."""

    records = [
        Calculation(
            user_id=test_user.id,
            a=10,
            b=5,
            type="Add",
            result=15,
            created_at=datetime(
                2026, 12, 1, 12, 0,
                tzinfo=timezone.utc,
            ),
        ),
        Calculation(
            user_id=test_user.id,
            a=2,
            b=5,
            type="Power",
            result=32,
            created_at=datetime(
                2026, 12, 2, 12, 0,
                tzinfo=timezone.utc,
            ),
        ),
    ]

    db_session.add_all(records)
    db_session.commit()

    return [record.id for record in records]


def test_statistics_endpoint(
    authenticated_client,
    saved_report_calculations,
):
    """Verify authenticated statistics and operation filtering."""

    response = authenticated_client.get(
        "/calculations/stats"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_calculations"] == 2
    assert data["average_result"] == 23.5
    assert data["minimum_result"] == 15
    assert data["maximum_result"] == 32

    distribution = {
        item["type"]: item
        for item in data["operation_distribution"]
    }

    assert len(distribution) == 6

    assert distribution["Add"]["count"] == 1
    assert distribution["Add"]["percentage"] == 50

    assert distribution["Power"]["count"] == 1
    assert distribution["Power"]["percentage"] == 50

    assert distribution["Mod"]["count"] == 0

    filtered_response = authenticated_client.get(
        "/calculations/stats",
        params={"operation": "Power"},
    )

    assert filtered_response.status_code == 200

    filtered = filtered_response.json()

    assert filtered["total_calculations"] == 1
    assert filtered["average_result"] == 32
    assert filtered["minimum_result"] == 32
    assert filtered["maximum_result"] == 32


def test_history_endpoint(
    authenticated_client,
    saved_report_calculations,
):
    """Verify authenticated history and pagination."""

    response = authenticated_client.get(
        "/calculations/history",
        params={
            "page": 1,
            "page_size": 1,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert data["page"] == 1
    assert data["page_size"] == 1
    assert data["total_pages"] == 2

    assert len(data["items"]) == 1

    item = data["items"][0]

    assert item["id"] == saved_report_calculations[1]
    assert item["type"] == "Power"
    assert item["result"] == 32
    assert item["created_at"] is not None

    second_response = authenticated_client.get(
        "/calculations/history",
        params={
            "page": 2,
            "page_size": 1,
        },
    )

    assert second_response.status_code == 200

    second_page = second_response.json()

    assert second_page["page"] == 2

    assert (
        second_page["items"][0]["id"]
        == saved_report_calculations[0]
    )

    # Existing BREAD route must remain accessible.
    read_response = authenticated_client.get(
        f"/calculations/{saved_report_calculations[0]}"
    )

    assert read_response.status_code == 200
    assert read_response.json()["result"] == 15


@pytest.mark.parametrize(
    "endpoint,params",
    [
        (
            "/calculations/stats",
            {"operation": "Unknown"},
        ),
        (
            "/calculations/stats",
            {"start_date": "invalid"},
        ),
        (
            "/calculations/stats",
            {"end_date": "2026-02-30"},
        ),
        (
            "/calculations/stats",
            {
                "start_date": "2026-12-08",
                "end_date": "2026-12-01",
            },
        ),
        (
            "/calculations/stats",
            {"user_id": "unauthorized"},
        ),
        (
            "/calculations/stats",
            {"page": 1},
        ),
        (
            "/calculations/history",
            {"operation": "Unknown"},
        ),
        (
            "/calculations/history",
            {"page": 0},
        ),
        (
            "/calculations/history",
            {"page_size": 101},
        ),
        (
            "/calculations/history",
            {"page_size": "invalid"},
        ),
        (
            "/calculations/history",
            {
                "start_date": "2026-12-08",
                "end_date": "2026-12-01",
            },
        ),
        (
            "/calculations/history",
            {"user_id": "unauthorized"},
        ),
    ],
)
def test_invalid_reporting_parameters(
    authenticated_client,
    endpoint,
    params,
):
    """Reject invalid and unexpected report filters."""

    response = authenticated_client.get(
        endpoint,
        params=params,
    )

    # The application's custom validation handler
    # converts request validation errors to HTTP 400.
    assert response.status_code == 400
    assert "error" in response.json()


@pytest.mark.parametrize(
    "endpoint",
    [
        "/calculations/stats",
        "/calculations/history",
    ],
)
@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer invalid-token"},
    ],
)
def test_reporting_requires_authentication(
    client,
    endpoint,
    headers,
):
    """Reject missing or invalid authentication tokens."""

    response = client.get(
        endpoint,
        headers=headers,
    )

    assert response.status_code == 401
