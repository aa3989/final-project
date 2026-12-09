
"""Integration tests for authenticated reporting endpoints."""

from datetime import datetime, timedelta, timezone
from sys import float_info
from uuid import uuid4

import pytest
from sqlalchemy import null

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


# ==========================================
# Comprehensive reporting integration tests
# ==========================================


@pytest.fixture
def report_dataset(db_session, test_user):
    """Create all six operation types and UTC date boundaries."""

    values = [
        (
            "Add", 10, 5, 15,
            "2026-11-30T23:59:59.999999+00:00",
        ),
        (
            "Sub", 10, 5, 5,
            "2026-12-01T00:00:00+00:00",
        ),
        (
            "Multiply", 10, 5, 50,
            "2026-12-01T12:00:00+00:00",
        ),
        (
            "Divide", 10, 5, 2,
            "2026-12-01T23:59:59.999999+00:00",
        ),
        (
            "Power", 2, 5, 32,
            "2026-12-02T00:00:00+00:00",
        ),
        (
            "Mod", 17, 5, 2,
            None,
        ),
    ]

    records = {}

    for operation, a, b, result, timestamp in values:
        calculation = Calculation(
            user_id=test_user.id,
            a=a,
            b=b,
            type=operation,
            result=result,
            created_at=(
                datetime.fromisoformat(timestamp)
                if timestamp is not None
                else null()
            ),
        )

        db_session.add(calculation)
        db_session.flush()

        records[operation] = calculation.id

    db_session.commit()

    return records


def read_reports(client, params=None):
    """Retrieve both reporting responses using the same filters."""

    statistics_response = client.get(
        "/calculations/stats",
        params=params,
    )

    history_response = client.get(
        "/calculations/history",
        params=params,
    )

    assert statistics_response.status_code == 200, (
        statistics_response.text
    )

    assert history_response.status_code == 200, (
        history_response.text
    )

    return (
        statistics_response.json(),
        history_response.json(),
    )


def assert_report_consistency(
    statistics,
    history,
    expected_total,
):
    """Verify that statistics and history agree."""

    assert statistics["total_calculations"] == expected_total
    assert history["total"] == expected_total

    distribution = statistics["operation_distribution"]

    assert len(distribution) == 6

    assert sum(
        item["count"] for item in distribution
    ) == expected_total

    assert sum(
        item["percentage"] for item in distribution
    ) == pytest.approx(
        100 if expected_total else 0
    )

    assert len(history["items"]) <= history["page_size"]


@pytest.mark.parametrize(
    "operation,expected_result",
    [
        ("Add", 15),
        ("Sub", 5),
        ("Multiply", 50),
        ("Divide", 2),
        ("Power", 32),
        ("Mod", 2),
    ],
)
def test_report_operation_filters(
    authenticated_client,
    report_dataset,
    operation,
    expected_result,
):
    """Verify each operation across both reporting endpoints."""

    statistics, history = read_reports(
        authenticated_client,
        {"operation": operation},
    )

    assert_report_consistency(
        statistics,
        history,
        1,
    )

    assert statistics["average_result"] == expected_result
    assert statistics["minimum_result"] == expected_result
    assert statistics["maximum_result"] == expected_result

    assert len(history["items"]) == 1

    record = history["items"][0]

    assert record["id"] == report_dataset[operation]
    assert record["type"] == operation
    assert record["result"] == expected_result

    for item in statistics["operation_distribution"]:
        if item["type"] == operation:
            assert item["count"] == 1
            assert item["percentage"] == 100
        else:
            assert item["count"] == 0
            assert item["percentage"] == 0


@pytest.mark.parametrize(
    "params,expected_operations",
    [
        (
            {
                "start_date": "2026-12-01",
                "end_date": "2026-12-01",
            },
            ["Divide", "Multiply", "Sub"],
        ),
        (
            {"start_date": "2026-12-02"},
            ["Power"],
        ),
        (
            {"end_date": "2026-11-30"},
            ["Add"],
        ),
        (
            {"end_date": "9999-12-31"},
            ["Power", "Divide", "Multiply", "Sub", "Add"],
        ),
        (
            {
                "start_date": "2099-01-01",
                "end_date": "2099-12-31",
            },
            [],
        ),
    ],
)
def test_report_date_filters(
    authenticated_client,
    report_dataset,
    params,
    expected_operations,
):
    """Verify inclusive UTC date filtering."""

    statistics, history = read_reports(
        authenticated_client,
        params,
    )

    assert_report_consistency(
        statistics,
        history,
        len(expected_operations),
    )

    assert [
        item["type"]
        for item in history["items"]
    ] == expected_operations

    assert [
        item["id"]
        for item in history["items"]
    ] == [
        report_dataset[operation]
        for operation in expected_operations
    ]

    assert all(
        item["created_at"] is not None
        for item in history["items"]
    )


@pytest.mark.parametrize(
    "selected_date,expected_total",
    [
        ("2026-12-02", 1),
        ("2026-12-01", 0),
    ],
)
def test_report_combined_filters(
    authenticated_client,
    report_dataset,
    selected_date,
    expected_total,
):
    """Verify operation and date filtering together."""

    statistics, history = read_reports(
        authenticated_client,
        {
            "operation": "Power",
            "start_date": selected_date,
            "end_date": selected_date,
        },
    )

    assert_report_consistency(
        statistics,
        history,
        expected_total,
    )

    if expected_total:
        assert statistics["average_result"] == 32

        assert history["items"][0]["id"] == (
            report_dataset["Power"]
        )
    else:
        assert statistics["average_result"] is None
        assert statistics["minimum_result"] is None
        assert statistics["maximum_result"] is None
        assert history["items"] == []


def test_empty_reporting_account(authenticated_client):
    """Verify reports for an account without calculations."""

    statistics, history = read_reports(
        authenticated_client
    )

    assert_report_consistency(
        statistics,
        history,
        0,
    )

    assert statistics["average_result"] is None
    assert statistics["minimum_result"] is None
    assert statistics["maximum_result"] is None

    assert history["items"] == []
    assert history["page"] == 1
    assert history["page_size"] == 10
    assert history["total_pages"] == 0


@pytest.mark.parametrize(
    "page,expected_operations",
    [
        (1, ["Power", "Divide", "Multiply", "Sub", "Add"]),
        (2, ["Mod"]),
        (3, []),
    ],
)
def test_report_pagination_boundaries(
    authenticated_client,
    report_dataset,
    page,
    expected_operations,
):
    """Verify full, partial and out-of-range pages."""

    response = authenticated_client.get(
        "/calculations/history",
        params={
            "page": page,
            "page_size": 5,
        },
    )

    assert response.status_code == 200

    history = response.json()

    assert history["total"] == 6
    assert history["page"] == page
    assert history["page_size"] == 5
    assert history["total_pages"] == 2

    assert [
        item["type"]
        for item in history["items"]
    ] == expected_operations


def test_report_legacy_timestamp(
    authenticated_client,
    report_dataset,
):
    """Verify legacy records retain unknown timestamps."""

    statistics, history = read_reports(
        authenticated_client
    )

    assert_report_consistency(
        statistics,
        history,
        6,
    )

    legacy = history["items"][-1]

    assert legacy["id"] == report_dataset["Mod"]
    assert legacy["created_at"] is None

    assert all(
        item["created_at"] is not None
        for item in history["items"][:-1]
    )

    filtered_statistics, filtered_history = read_reports(
        authenticated_client,
        {"start_date": "2026-11-01"},
    )

    assert_report_consistency(
        filtered_statistics,
        filtered_history,
        5,
    )

    assert all(
        item["id"] != report_dataset["Mod"]
        for item in filtered_history["items"]
    )


@pytest.fixture
def other_report_user(db_session, client):
    """Register a separate real user for isolation tests."""

    suffix = uuid4().hex[:12]

    username = f"report_{suffix}"

    response = client.post(
        "/register",
        json={
            "first_name": "Report",
            "last_name": "Tester",
            "username": username,
            "email": f"{username}@example.com",
            "password": "ReportTest123!",
        },
    )

    assert response.status_code in (200, 201), (
        response.text
    )

    user = db_session.query(User).filter(
        User.username == username
    ).one()

    return user


def test_reporting_cross_account_isolation(
    authenticated_client,
    db_session,
    test_user,
    report_dataset,
    other_report_user,
):
    """Verify that two real users receive separate reports."""

    other_record = Calculation(
        user_id=other_report_user.id,
        a=900,
        b=99,
        type="Add",
        result=999,
    )

    db_session.add(other_record)
    db_session.commit()

    other_record_id = other_record.id

    # User A must only see their six calculations.
    statistics, history = read_reports(
        authenticated_client
    )

    assert_report_consistency(
        statistics,
        history,
        6,
    )

    assert statistics["average_result"] == pytest.approx(
        106 / 6
    )

    assert statistics["maximum_result"] == 50

    assert all(
        item["user_id"] == str(test_user.id)
        for item in history["items"]
    )

    assert other_record_id not in [
        item["id"] for item in history["items"]
    ]

    # User B must only see their single calculation.
    other_token = User.create_access_token(
        {"sub": str(other_report_user.id)}
    )

    headers = {
        "Authorization": f"Bearer {other_token}"
    }

    other_statistics_response = authenticated_client.get(
        "/calculations/stats",
        headers=headers,
    )

    other_history_response = authenticated_client.get(
        "/calculations/history",
        headers=headers,
    )

    assert other_statistics_response.status_code == 200
    assert other_history_response.status_code == 200

    other_statistics = other_statistics_response.json()
    other_history = other_history_response.json()

    assert_report_consistency(
        other_statistics,
        other_history,
        1,
    )

    assert other_statistics["average_result"] == 999
    assert other_statistics["minimum_result"] == 999
    assert other_statistics["maximum_result"] == 999

    assert other_history["items"][0]["id"] == (
        other_record_id
    )

    assert other_history["items"][0]["user_id"] == (
        str(other_report_user.id)
    )


@pytest.mark.parametrize(
    "endpoint",
    [
        "/calculations/stats",
        "/calculations/history",
    ],
)
def test_report_rejects_other_user_id(
    authenticated_client,
    other_report_user,
    endpoint,
):
    """Reject attempts to select another user's identity."""

    response = authenticated_client.get(
        endpoint,
        params={
            "user_id": str(other_report_user.id)
        },
    )

    assert response.status_code == 400


@pytest.mark.parametrize(
    "endpoint",
    [
        "/calculations/stats",
        "/calculations/history",
    ],
)
def test_report_expired_token(
    client,
    test_user,
    endpoint,
):
    """Reject expired authentication tokens."""

    token = User.create_access_token(
        {"sub": str(test_user.id)},
        expires_delta=timedelta(minutes=-5),
    )

    response = client.get(
        endpoint,
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    [
        "/calculations/stats",
        "/calculations/history",
    ],
)
def test_report_nonexistent_user(
    client,
    endpoint,
):
    """Reject a valid token referencing an unknown user."""

    token = User.create_access_token(
        {"sub": str(uuid4())}
    )

    response = client.get(
        endpoint,
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "endpoint",
    [
        "/calculations/stats",
        "/calculations/history",
    ],
)
def test_report_inactive_user(
    client,
    db_session,
    test_user,
    endpoint,
):
    """Reject reporting requests from inactive accounts."""

    test_user.is_active = False
    db_session.commit()

    token = User.create_access_token(
        {"sub": str(test_user.id)}
    )

    response = client.get(
        endpoint,
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 400


def test_reports_after_bread_operations(
    authenticated_client,
):
    """Verify reports reflect create, edit and delete operations."""

    # Initially empty.
    statistics, history = read_reports(
        authenticated_client
    )

    assert_report_consistency(
        statistics,
        history,
        0,
    )

    # ADD: create a calculation.
    create_response = authenticated_client.post(
        "/calculations",
        json={
            "a": 10.0,
            "b": 5.0,
            "type": "Add",
        },
    )

    assert create_response.status_code == 201

    calculation_id = create_response.json()["id"]

    statistics, history = read_reports(
        authenticated_client
    )

    assert_report_consistency(
        statistics,
        history,
        1,
    )

    assert statistics["average_result"] == 15

    assert history["items"][0]["id"] == calculation_id
    assert history["items"][0]["result"] == 15

    original_timestamp = history["items"][0]["created_at"]

    assert original_timestamp is not None

    # EDIT: change the calculation type and result.
    update_response = authenticated_client.put(
        f"/calculations/{calculation_id}",
        json={
            "a": 2.0,
            "b": 5.0,
            "type": "Power",
        },
    )

    assert update_response.status_code == 200

    statistics, history = read_reports(
        authenticated_client
    )

    assert_report_consistency(
        statistics,
        history,
        1,
    )

    assert statistics["average_result"] == 32
    assert statistics["minimum_result"] == 32
    assert statistics["maximum_result"] == 32

    updated = history["items"][0]

    assert updated["id"] == calculation_id
    assert updated["type"] == "Power"
    assert updated["result"] == 32

    # Editing must preserve the original creation date.
    assert updated["created_at"] == original_timestamp

    distribution = {
        item["type"]: item
        for item in statistics["operation_distribution"]
    }

    assert distribution["Add"]["count"] == 0
    assert distribution["Power"]["count"] == 1

    # DELETE: remove the calculation.
    delete_response = authenticated_client.delete(
        f"/calculations/{calculation_id}"
    )

    assert delete_response.status_code == 204

    statistics, history = read_reports(
        authenticated_client
    )

    assert_report_consistency(
        statistics,
        history,
        0,
    )

    assert statistics["average_result"] is None
    assert statistics["minimum_result"] is None
    assert statistics["maximum_result"] is None

    assert history["items"] == []
    assert history["total_pages"] == 0


def test_report_extreme_finite_results(
    authenticated_client,
    db_session,
    test_user,
):
    """Verify large finite results remain serializable."""

    for _ in range(2):
        db_session.add(
            Calculation(
                user_id=test_user.id,
                a=float_info.max,
                b=0,
                type="Add",
                result=float_info.max,
            )
        )

    db_session.commit()

    statistics, history = read_reports(
        authenticated_client
    )

    assert_report_consistency(
        statistics,
        history,
        2,
    )

    assert statistics["average_result"] == float_info.max
    assert statistics["minimum_result"] == float_info.max
    assert statistics["maximum_result"] == float_info.max

    assert all(
        item["result"] == float_info.max
        for item in history["items"]
    )


@pytest.mark.parametrize(
    "endpoint,params",
    [
        (
            "/calculations/history",
            {"page": 1000001},
        ),
        (
            "/calculations/history",
            {"page_size": 0},
        ),
        (
            "/calculations/history",
            {"page": "1.5"},
        ),
        (
            "/calculations/stats",
            {"page_size": 10},
        ),
        (
            "/calculations/history",
            {"unexpected_parameter": "value"},
        ),
        (
            "/calculations/stats",
            {"operation": "power"},
        ),
    ],
)
def test_additional_report_validation(
    authenticated_client,
    endpoint,
    params,
):
    """Verify pagination bounds and strict query parameters."""

    response = authenticated_client.get(
        endpoint,
        params=params,
    )

    assert response.status_code == 400
    assert "error" in response.json()
