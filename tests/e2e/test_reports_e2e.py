
"""End-to-end tests for the calculation reporting dashboard."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from playwright.sync_api import expect
from sqlalchemy import null

from app.models.calculation import Calculation
from app.models.user import User


BASE_URL = "http://localhost:8000"


# ==========================================
# Test helpers and fixtures
# ==========================================


def create_report_user(page, db_session):
    """Register a disposable user through the real API."""

    suffix = uuid4().hex[:12]

    username = f"report_{suffix}"

    response = page.request.post(
        f"{BASE_URL}/register",
        data={
            "first_name": "Report",
            "last_name": "Tester",
            "username": username,
            "email": f"{username}@example.com",
            "password": "ReportTest123!",
        },
    )

    assert response.status in (200, 201), response.text()

    return db_session.query(User).filter(
        User.username == username
    ).one()


def authenticate_report_user(page, user):
    """Initialize browser authentication with a real JWT."""

    token = User.create_access_token(
        {"sub": str(user.id)}
    )

    page.goto(f"{BASE_URL}/login")

    page.evaluate(
        """token => {
            localStorage.setItem("access_token", token);
        }""",
        token,
    )


def open_reports(page):
    """Open the dashboard and wait for reporting data."""

    page.goto(f"{BASE_URL}/reports")

    expect(page).to_have_url(f"{BASE_URL}/reports")

    expect(
        page.get_by_role(
            "heading",
            name="Calculation Reports",
            exact=True,
        )
    ).to_be_visible()

    wait_for_reports(page)


def wait_for_reports(page):
    """Wait until reporting requests complete successfully."""

    expect(
        page.locator("#report-content")
    ).to_have_attribute("aria-busy", "false")

    expect(
        page.locator("#loading-state")
    ).to_be_hidden()

    expect(
        page.locator("#total-calculations")
    ).not_to_have_text("—")

    expect(
        page.locator("#apply-filters")
    ).to_be_enabled()

    expect(
        page.locator("#message")
    ).not_to_have_class("error")


def apply_filters(page):
    """Submit filters and wait for both API responses."""

    with page.expect_response(
        lambda response: (
            "/calculations/stats" in response.url
            and response.request.method == "GET"
        )
    ) as statistics_response:
        with page.expect_response(
            lambda response: (
                "/calculations/history" in response.url
                and response.request.method == "GET"
            )
        ) as history_response:
            page.locator("#apply-filters").click()

    assert statistics_response.value.status == 200
    assert history_response.value.status == 200

    wait_for_reports(page)


def assert_total(page, total):
    """Verify the displayed calculation count."""

    expect(
        page.locator("#total-calculations")
    ).to_have_text(str(total))


def assert_history_count(page, count):
    """Verify the number of visible calculation records."""

    expect(
        page.locator("#history-list tr")
    ).to_have_count(count)


@pytest.fixture
def report_user(page, fastapi_server, db_session):
    """Create and authenticate a reporting test user."""

    user = create_report_user(page, db_session)

    authenticate_report_user(page, user)

    return user


@pytest.fixture
def report_records(db_session, report_user):
    """Seed deterministic calculation history for browser tests."""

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
            user_id=report_user.id,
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


# ==========================================
# Statistics and distribution rendering
# ==========================================


def test_report_dashboard_statistics(
    page,
    report_records,
):
    """Verify the dashboard renders real report statistics."""

    open_reports(page)

    assert_total(page, 6)

    expect(
        page.locator("#average-result")
    ).to_have_text("17.666667")

    expect(
        page.locator("#minimum-result")
    ).to_have_text("2")

    expect(
        page.locator("#maximum-result")
    ).to_have_text("50")

    for operation in (
        "Add",
        "Sub",
        "Multiply",
        "Divide",
        "Power",
        "Mod",
    ):
        expect(
            page.locator(f"#count-{operation}")
        ).to_have_text("1 (16.7%)")

        width = page.locator(
            f"#bar-{operation}"
        ).evaluate(
            "element => parseFloat(element.style.width)"
        )

        assert width == pytest.approx(100 / 6, abs=0.0001)

    assert_history_count(page, 6)

    expect(
        page.locator("#page-info")
    ).to_have_text("Page 1 of 1")

    expect(
        page.locator("#previous-page")
    ).to_be_disabled()

    expect(
        page.locator("#next-page")
    ).to_be_disabled()

    expected_ids = [
        report_records["Power"],
        report_records["Divide"],
        report_records["Multiply"],
        report_records["Sub"],
        report_records["Add"],
        report_records["Mod"],
    ]

    actual_ids = page.locator(
        "#history-list tr"
    ).evaluate_all(
        "rows => rows.map(row => Number(row.dataset.id))"
    )

    assert actual_ids == expected_ids

    expect(
        page.locator("#history-list tr").last.locator("td").last
    ).to_have_text("Unknown")

    expect(
        page.locator("#history-list tr").first.locator("td").last
    ).to_have_text("2026-12-02 00:00:00 UTC")


# ==========================================
# Operation and date filtering
# ==========================================


@pytest.mark.parametrize(
    "operation,label,result",
    [
        ("Add", "Addition", "15"),
        ("Sub", "Subtraction", "5"),
        ("Multiply", "Multiplication", "50"),
        ("Divide", "Division", "2"),
        ("Power", "Exponentiation", "32"),
        ("Mod", "Modulus", "2"),
    ],
)
def test_report_operation_filter(
    page,
    report_records,
    operation,
    label,
    result,
):
    """Verify every operation filter updates both report sections."""

    open_reports(page)

    page.locator("#operation-filter").select_option(
        operation
    )

    apply_filters(page)

    assert_total(page, 1)
    assert_history_count(page, 1)

    expect(
        page.locator("#average-result")
    ).to_have_text(result)

    expect(
        page.locator("#minimum-result")
    ).to_have_text(result)

    expect(
        page.locator("#maximum-result")
    ).to_have_text(result)

    expect(
        page.locator(f"#count-{operation}")
    ).to_have_text("1 (100.0%)")

    row = page.locator("#history-list tr").first

    expect(
        row.locator("td").nth(1)
    ).to_have_text(label)

    expect(
        row.locator("td").nth(4)
    ).to_have_text(result)

    assert row.get_attribute("data-id") == str(
        report_records[operation]
    )

    for other_operation in report_records:
        if other_operation != operation:
            expect(
                page.locator(f"#count-{other_operation}")
            ).to_have_text("0 (0.0%)")


def test_report_utc_date_filter(
    page,
    report_records,
):
    """Verify inclusive UTC date filtering."""

    open_reports(page)

    page.locator("#start-date").fill("2026-12-01")
    page.locator("#end-date").fill("2026-12-01")

    apply_filters(page)

    assert_total(page, 3)
    assert_history_count(page, 3)

    expect(
        page.locator("#average-result")
    ).to_have_text("19")

    expect(
        page.locator("#minimum-result")
    ).to_have_text("2")

    expect(
        page.locator("#maximum-result")
    ).to_have_text("50")

    actual_ids = page.locator(
        "#history-list tr"
    ).evaluate_all(
        "rows => rows.map(row => Number(row.dataset.id))"
    )

    assert actual_ids == [
        report_records["Divide"],
        report_records["Multiply"],
        report_records["Sub"],
    ]


def test_report_combined_filters(
    page,
    report_records,
):
    """Verify operation and date filters work together."""

    open_reports(page)

    page.locator("#operation-filter").select_option(
        "Power"
    )

    page.locator("#start-date").fill("2026-12-02")
    page.locator("#end-date").fill("2026-12-02")

    apply_filters(page)

    assert_total(page, 1)
    assert_history_count(page, 1)

    expect(
        page.locator("#average-result")
    ).to_have_text("32")

    assert page.locator(
        "#history-list tr"
    ).first.get_attribute("data-id") == str(
        report_records["Power"]
    )


# ==========================================
# Pagination and reset behavior
# ==========================================


def test_report_pagination(
    page,
    report_records,
):
    """Verify page-size changes and pagination controls."""

    open_reports(page)

    page.locator("#page-size").select_option("5")

    expect(
        page.locator("#page-info")
    ).to_have_text("Page 1 of 2")

    wait_for_reports(page)

    assert_history_count(page, 5)

    expect(
        page.locator("#record-count")
    ).to_have_text("Showing 1–5 of 6 calculations")

    expect(
        page.locator("#previous-page")
    ).to_be_disabled()

    expect(
        page.locator("#next-page")
    ).to_be_enabled()

    page.locator("#next-page").click()

    expect(
        page.locator("#page-info")
    ).to_have_text("Page 2 of 2")

    wait_for_reports(page)

    assert_total(page, 6)
    assert_history_count(page, 1)

    expect(
        page.locator("#record-count")
    ).to_have_text("Showing 6–6 of 6 calculations")

    expect(
        page.locator("#next-page")
    ).to_be_disabled()

    expect(
        page.locator("#previous-page")
    ).to_be_enabled()

    assert page.locator(
        "#history-list tr"
    ).first.get_attribute("data-id") == str(
        report_records["Mod"]
    )

    page.locator("#previous-page").click()

    expect(
        page.locator("#page-info")
    ).to_have_text("Page 1 of 2")

    wait_for_reports(page)

    assert_history_count(page, 5)

    # Applying filters resets pagination.
    page.locator("#next-page").click()

    expect(
        page.locator("#page-info")
    ).to_have_text("Page 2 of 2")

    wait_for_reports(page)

    page.locator("#operation-filter").select_option(
        "Power"
    )

    apply_filters(page)

    expect(
        page.locator("#page-info")
    ).to_have_text("Page 1 of 1")

    assert_history_count(page, 1)


def test_report_reset_filters(
    page,
    report_records,
):
    """Verify reset restores the default reporting state."""

    open_reports(page)

    page.locator("#page-size").select_option("5")

    expect(
        page.locator("#page-info")
    ).to_have_text("Page 1 of 2")

    wait_for_reports(page)

    page.locator("#operation-filter").select_option(
        "Power"
    )

    page.locator("#start-date").fill("2026-12-02")
    page.locator("#end-date").fill("2026-12-02")

    apply_filters(page)

    assert_total(page, 1)

    page.locator("#reset-filters").click()

    assert_total(page, 6)

    wait_for_reports(page)

    assert_history_count(page, 6)

    expect(
        page.locator("#operation-filter")
    ).to_have_value("")

    expect(
        page.locator("#start-date")
    ).to_have_value("")

    expect(
        page.locator("#end-date")
    ).to_have_value("")

    expect(
        page.locator("#page-size")
    ).to_have_value("10")

    expect(
        page.locator("#page-info")
    ).to_have_text("Page 1 of 1")


# ==========================================
# Validation and empty states
# ==========================================


def test_report_invalid_date_range(
    page,
    report_records,
):
    """Reject reversed date ranges without replacing valid results."""

    open_reports(page)

    page.locator("#start-date").fill("2026-12-08")
    page.locator("#end-date").fill("2026-12-01")

    page.locator("#apply-filters").click()

    expect(
        page.locator("#message")
    ).to_contain_text(
        "Start date cannot be after end date."
    )

    expect(
        page.locator("#message")
    ).to_have_class("error")

    assert_total(page, 6)
    assert_history_count(page, 6)

    expect(
        page.locator("#apply-filters")
    ).to_be_enabled()


def test_report_empty_account(
    page,
    report_user,
):
    """Verify a new account displays a meaningful empty report."""

    open_reports(page)

    assert_total(page, 0)
    assert_history_count(page, 0)

    for selector in (
        "#average-result",
        "#minimum-result",
        "#maximum-result",
    ):
        expect(
            page.locator(selector)
        ).to_have_text("—")

    expect(
        page.locator("#empty-state")
    ).to_be_visible()

    expect(
        page.locator("#empty-state")
    ).to_have_text(
        "No calculations match the selected filters."
    )

    expect(
        page.locator("#page-info")
    ).to_have_text("Page 0 of 0")

    expect(
        page.locator("#record-count")
    ).to_have_text("0 calculations")

    expect(
        page.locator("#previous-page")
    ).to_be_disabled()

    expect(
        page.locator("#next-page")
    ).to_be_disabled()

    for operation in (
        "Add",
        "Sub",
        "Multiply",
        "Divide",
        "Power",
        "Mod",
    ):
        expect(
            page.locator(f"#count-{operation}")
        ).to_have_text("0 (0.0%)")


def test_report_no_matching_records(
    page,
    report_records,
):
    """Verify a filter with no matches displays an empty state."""

    open_reports(page)

    page.locator("#start-date").fill("2099-01-01")
    page.locator("#end-date").fill("2099-12-31")

    apply_filters(page)

    assert_total(page, 0)
    assert_history_count(page, 0)

    expect(
        page.locator("#empty-state")
    ).to_be_visible()

    expect(
        page.locator("#page-info")
    ).to_have_text("Page 0 of 0")

    page.locator("#reset-filters").click()

    assert_total(page, 6)

    wait_for_reports(page)

    assert_history_count(page, 6)

    expect(
        page.locator("#empty-state")
    ).to_be_hidden()


# ==========================================
# Navigation and authentication
# ==========================================


def test_report_dashboard_navigation(
    page,
    report_records,
):
    """Verify navigation among all authenticated dashboards."""

    page.goto(f"{BASE_URL}/my-calculations")

    expect(
        page.locator("#reports-link")
    ).to_be_visible()

    page.locator("#reports-link").click()

    expect(page).to_have_url(f"{BASE_URL}/reports")

    wait_for_reports(page)

    assert_total(page, 6)

    page.locator("#profile-link").click()

    expect(page).to_have_url(f"{BASE_URL}/profile")

    expect(
        page.locator("#profile-content")
    ).to_be_visible()

    page.locator("#reports-link").click()

    expect(page).to_have_url(f"{BASE_URL}/reports")

    wait_for_reports(page)

    page.locator("#calculations-link").click()

    expect(page).to_have_url(
        f"{BASE_URL}/my-calculations"
    )

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    )


def test_report_requires_authentication(
    page,
    fastapi_server,
):
    """Redirect unauthenticated users to the login page."""

    page.goto(f"{BASE_URL}/login")

    page.evaluate(
        "localStorage.removeItem('access_token')"
    )

    page.goto(f"{BASE_URL}/reports")

    expect(page).to_have_url(f"{BASE_URL}/login")


def test_report_invalid_token(
    page,
    fastapi_server,
):
    """Reject an invalid browser authentication token."""

    page.goto(f"{BASE_URL}/login")

    page.evaluate(
        """() => {
            localStorage.setItem(
                "access_token",
                "invalid-token"
            );
        }"""
    )

    page.goto(f"{BASE_URL}/reports")

    expect(page).to_have_url(f"{BASE_URL}/login")

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is None


def test_report_logout(
    page,
    report_records,
):
    """Verify logout removes authentication and protects reports."""

    open_reports(page)

    page.locator("#logout").click()

    expect(page).to_have_url(f"{BASE_URL}/login")

    assert page.evaluate(
        "localStorage.getItem('access_token')"
    ) is None

    page.goto(f"{BASE_URL}/reports")

    expect(page).to_have_url(f"{BASE_URL}/login")


# ==========================================
# Account isolation
# ==========================================


def test_report_cross_account_isolation(
    page,
    db_session,
    report_user,
    report_records,
):
    """Verify reports never display another user's calculations."""

    other_user = create_report_user(
        page,
        db_session,
    )

    other_record = Calculation(
        user_id=other_user.id,
        a=900,
        b=99,
        type="Add",
        result=999,
    )

    db_session.add(other_record)
    db_session.commit()

    other_record_id = other_record.id

    # First user's dashboard.
    open_reports(page)

    assert_total(page, 6)

    expect(
        page.locator("#maximum-result")
    ).to_have_text("50")

    expect(
        page.locator(
            f'#history-list tr[data-id="{other_record_id}"]'
        )
    ).to_have_count(0)

    # Second user's dashboard.
    authenticate_report_user(page, other_user)

    open_reports(page)

    assert_total(page, 1)
    assert_history_count(page, 1)

    expect(
        page.locator("#average-result")
    ).to_have_text("999")

    expect(
        page.locator("#maximum-result")
    ).to_have_text("999")

    assert page.locator(
        "#history-list tr"
    ).first.get_attribute("data-id") == str(
        other_record_id
    )


# ==========================================
# Responsive layout
# ==========================================


def test_report_mobile_layout(
    page,
    report_records,
):
    """Verify reporting remains usable on a mobile viewport."""

    page.set_viewport_size(
        {
            "width": 375,
            "height": 812,
        }
    )

    open_reports(page)

    assert_total(page, 6)

    expect(
        page.locator("#operation-filter")
    ).to_be_visible()

    expect(
        page.locator("#apply-filters")
    ).to_be_visible()

    expect(
        page.locator("#reset-filters")
    ).to_be_visible()

    has_horizontal_overflow = page.evaluate(
        """() => (
            document.documentElement.scrollWidth >
            window.innerWidth
        )"""
    )

    assert not has_horizontal_overflow

    page.locator("#operation-filter").select_option(
        "Power"
    )

    apply_filters(page)

    assert_total(page, 1)
    assert_history_count(page, 1)
