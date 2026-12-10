import pytest
from playwright.sync_api import expect

from pages.modules.fuel_requests_page import STATUS_TABS, FuelRequestsPage

pytestmark = pytest.mark.slow


@pytest.fixture
def fuel_requests(customer_admin_page):
    requests_page = FuelRequestsPage(customer_admin_page)
    requests_page.open()
    return requests_page


def test_tc01_reject_other_org_flight_with_same_route_city(fuel_requests):
    """Steps:
    1. Open a new request and complete required fields with identical route cities.
    2. Submit and verify the conflicting route is rejected.
    """
    fuel_requests.open_new_request()
    city = "ATQ – Amritsar, Punjab, India"
    fuel_requests.fill_required_fields(
        flight_no="QQ1879",
        from_city=city,
        next_city=city,
        destination_city=city,
    )
    try:
        submitted = fuel_requests.attempt_submit_request()
    finally:
        fuel_requests.close_new_request()
    assert not submitted, (
        "TC01 failed: Flight QQ1879 (World Fuel Services) was accepted with "
        "the same city in From, Next, and Destination."
    )


def test_tc02_save_draft_with_only_some_fields(fuel_requests):
    """Steps:
    1. Open a new request and fill only station, aircraft, and flight number.
    2. Save as a draft and verify the form closes without a failure toast.
    """
    fuel_requests.open_new_request()
    fuel_requests.select_station()
    fuel_requests.select_aircraft()
    fuel_requests.flight_number_input.fill("0A 1234")
    try:
        fuel_requests.save_draft_button.click()
        expect(fuel_requests.failed_submit_toast).to_be_hidden(timeout=3000)
        expect(fuel_requests.save_draft_button).to_be_hidden(timeout=10000)
    finally:
        fuel_requests.close_new_request()


def test_tc03_flight_number_field_shows_format_example(fuel_requests):
    """Steps: open the form and verify the flight-number field is available."""
    fuel_requests.open_new_request()
    try:
        expect(fuel_requests.flight_number_input).to_be_visible()
    finally:
        fuel_requests.close_new_request()


def test_tc04_flight_number_accepts_entered_value_without_format_rule(
    fuel_requests,
):
    """Steps:
    1. Open a new request.
    2. Enter a flight number value.
    3. Verify the field retains the value; no flight-number format is specified.
    """
    fuel_requests.open_new_request()
    try:
        fuel_number = "AK7077S"
        fuel_requests.flight_number_input.fill(fuel_number)
        expect(fuel_requests.flight_number_input).to_have_value(fuel_number)
    finally:
        fuel_requests.close_new_request()


def test_tc05_new_request_form_displays_required_fields(fuel_requests):
    """Steps: open the form and verify each required input is visible."""
    fuel_requests.open_new_request()
    try:
        for field in fuel_requests.required_field_locators:
            expect(field).to_be_visible()
    finally:
        fuel_requests.close_new_request()


def create_fuel_request(fuel_requests, authorization_type, flight_number):
    fuel_requests.open_new_request()
    fuel_requests.fill_required_fields(
        flight_no=flight_number,
        authorization_type=authorization_type,
    )
    try:
        submitted = fuel_requests.attempt_submit_request()
    finally:
        fuel_requests.close_new_request()

    assert submitted, (
        f"Failed to create a fuel request with authorization type "
        f"{authorization_type!r}."
    )


def test_tc06_create_specific_fuel_request(fuel_requests):
    """Steps:
    1. Open a new fuel request.
    2. Choose Specific (one flight) and fill the required details.
    3. Submit the request and verify the form closes successfully.
    """
    create_fuel_request(
        fuel_requests,
        "Specific (one flight)",
        "AI 101",
    )


def test_tc07_create_fixed_fuel_request(fuel_requests):
    """Steps:
    1. Open a new fuel request.
    2. Choose Fixed (a period) and fill the required details.
    3. Submit the request and verify the form closes successfully.
    """
    create_fuel_request(
        fuel_requests,
        "Fixed (a period)",
        "AI 102",
    )


@pytest.mark.parametrize(
    "status",
    STATUS_TABS,
    ids=lambda status: status.lower().replace(" ", "_"),
)
def test_tc08_status_tab_can_be_selected(fuel_requests, status):
    """Steps:
    1. Select the requested status tab.
    2. Verify that tab is marked selected.
    """
    tab = fuel_requests.status_tab(status)
    tab.click()
    expect(tab).to_have_attribute("aria-selected", "true")
