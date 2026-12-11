from datetime import datetime

import pytest
from playwright.sync_api import expect

from pages.modules.fuel_requests_page import STATUS_TABS, FuelRequestsPage

pytestmark = pytest.mark.slow


@pytest.fixture
def fuel_requests(customer_admin_page):
    requests_page = FuelRequestsPage(customer_admin_page)
    requests_page.open()
    return requests_page


def test_tc01_create_specific_request_with_same_route_city(fuel_requests):
    """Create one Specific request using the same city in all route fields."""
    same_city = "ATQ – Amritsar, Punjab, India"

    fuel_requests.open_new_request()
    fuel_requests.fill_required_fields(
        flight_no="QQ1879",
        from_city=same_city,
        next_city=same_city,
        destination_city=same_city,
        authorization_type="Specific (one flight)",
    )

    expect(fuel_requests.flight_number_input).to_have_value("QQ1879")
    assert fuel_requests.attempt_submit_request(), (
        "The Specific fuel request with the same city in all route fields "
        "was not submitted."
    )
    expect(fuel_requests.save_draft_button).to_be_hidden()


def test_tc02_save_partial_request_as_draft(fuel_requests):
    """Save one partial draft using the requested customer/station details."""
    fuel_requests.open_new_request()
    fuel_requests.select_station("4122 – Chandigarh AFS")
    fuel_requests.flight_number_input.fill("EWQEW")
    fuel_requests.select_aircraft("VTYAS")
    fuel_requests.select_flight_type("DOMESTIC")
    fuel_requests.expected_volume_input.fill("100")

    fuel_requests.save_draft()


def test_tc03_create_view_and_cancel_fixed_period_request(fuel_requests):
    """Create a Fixed request, view it, and cancel it."""
    flight_number = f"AI {datetime.now():%H%M%S}"

    fuel_requests.open_new_request()
    fuel_requests.fill_required_fields(
        flight_no=flight_number,
        authorization_type="Fixed (a period)",
    )

    assert fuel_requests.attempt_submit_request(), (
        "The Fixed (a period) fuel request was not submitted."
    )
    expect(fuel_requests.save_draft_button).to_be_hidden()
    fuel_requests.cancel_request(flight_number)


@pytest.mark.parametrize(
    "status",
    STATUS_TABS,
    ids=lambda status: status.lower().replace(" ", "_"),
)
def test_tc04_each_status_tab_can_be_selected(fuel_requests, status):
    """Select one status tab and verify that it is selected."""
    tab = fuel_requests.status_tab(status)
    tab.click()
    expect(tab).to_have_attribute("aria-selected", "true")


def test_tc05_download_all_fuel_requests_as_pdf(fuel_requests):
    """Select All requests and verify the exported file is a PDF."""
    all_tab = fuel_requests.status_tab("All")
    all_tab.click()
    expect(all_tab).to_have_attribute("aria-selected", "true")

    download = fuel_requests.download_pdf()
    assert download.failure() is None
    assert download.suggested_filename.lower().endswith(".pdf"), (
        f"Expected a PDF download, got {download.suggested_filename!r}."
    )
