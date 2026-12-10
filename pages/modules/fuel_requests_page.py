import re
from datetime import datetime, timedelta

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import expect

from pages.base_page import BasePage
from utils.config import BASE_URL


STATUS_TABS = (
    "Draft",
    "Pending review",
    "Accepted",
    "Declined",
    "Modification required",
    "Expired",
    "Cancelled",
    "All",
)


class FuelRequestsPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.fuel_requests_button = page.get_by_role(
            "button", name="Fuel Requests"
        )
        self.new_request_button = page.get_by_role(
            "button", name="New Fuel Request"
        )
        self.save_draft_button = page.get_by_role(
            "button", name="Save as Draft"
        )
        self.submit_button = page.get_by_role(
            "button", name="Submit Fuel Request"
        )
        self.confirm_submit_button = page.get_by_role(
            "button", name="Confirm & Proceed"
        )
        self.submit_anyway_button = page.get_by_role(
            "button", name="Submit anyway", exact=True
        )
        self.failed_submit_toast = page.get_by_text(
            "Failed to submit fuel request", exact=True
        )
        self.flight_number_input = page.get_by_role(
            "textbox", name=re.compile(r"^Flight no\.\s+\*$", re.I)
        )
        self.fueling_time_input = page.get_by_role(
            "textbox", name=re.compile(r"^Scheduled fueling time \*$", re.I)
        )
        self.arrival_time_input = page.get_by_role(
            "textbox", name=re.compile(r"^Expected arrival time \*$", re.I)
        )
        self.departure_time_input = page.get_by_role(
            "textbox", name=re.compile(r"^Expected departure time \*$", re.I)
        )
        self.expected_volume_input = page.get_by_role(
            "spinbutton", name=re.compile(r"^Expected volume \*$", re.I)
        )
        self.station_input = page.get_by_role(
            "combobox", name="Plant / Fueling Station *", exact=True
        )
        self.fixed_stations_input = page.get_by_role(
            "combobox", name=re.compile(r"^Plants", re.I)
        )
        self.aircraft_input = page.get_by_role(
            "combobox", name=re.compile(r"^Aircraft Reg\. No\.")
        )
        self.fixed_aircraft_input = page.get_by_role(
            "combobox", name=re.compile(r"^Aircraft Reg\. Nos\. \*", re.I)
        )
        self.flight_type_input = page.get_by_role(
            "combobox", name=re.compile(r"^Flight type \*$", re.I)
        )
        self.authorization_type_input = page.get_by_role(
            "combobox", name=re.compile(r"^Authorization type \*", re.I)
        )
        self.validity_period_input = page.get_by_role(
            "combobox", name=re.compile(r"^Validity period \*", re.I)
        )
        self.valid_from_input = page.get_by_role(
            "textbox", name=re.compile(r"^Valid from \*", re.I)
        )
        self.flights_covered_input = page.get_by_role(
            "combobox", name=re.compile(r"^Flights covered \*", re.I)
        )

    @property
    def required_field_locators(self):
        return [
            self.station_input,
            self.aircraft_input,
            self.flight_type_input,
            self.authorization_type_input,
            self.flight_number_input,
            self.fueling_time_input,
            self.arrival_time_input,
            self.departure_time_input,
            self.city_field("From City"),
            self.city_field("Next City"),
            self.city_field("Destination City"),
            self.expected_volume_input,
        ]

    def open(self):
        if self.new_request_button.is_visible():
            return
        if not self.fuel_requests_button.is_visible():
            self.page.goto(f"{BASE_URL}/dashboard")
        self.fuel_requests_button.click()
        expect(self.new_request_button).to_be_visible()

    def open_new_request(self):
        self.new_request_button.click()
        expect(self.save_draft_button).to_be_visible()

    def status_tab(self, name):
        return self.page.get_by_role("tab", name=name, exact=True)

    def select_authorization_type(self, name):
        self.authorization_type_input.click()
        self.page.get_by_role("option", name=name, exact=True).click()

    def select_station(self, name=None, fixed=False):
        station_input = (
            self.fixed_stations_input if fixed else self.station_input
        )
        station_input.click()
        self.select_option(name)

    def select_aircraft(self, name=None, fixed=False):
        aircraft_input = (
            self.fixed_aircraft_input if fixed else self.aircraft_input
        )
        aircraft_input.click()
        self.select_option(name)

    def select_flight_type(self, name):
        self.flight_type_input.click()
        self.page.get_by_role("option", name=name, exact=True).click()

    def city_field(self, field_name):
        return self.page.get_by_role(
            "combobox",
            name=re.compile(rf"^{re.escape(field_name)}", re.I),
        )

    def select_city(self, field_name, city=None):
        self.city_field(field_name).click()
        self.select_option(city)

    def select_option(self, name=None):
        options = self.page.get_by_role("option")
        if name is None:
            options.first.click()
            return
        preferred_option = self.page.get_by_role(
            "option", name=name, exact=True
        )
        if preferred_option.count():
            preferred_option.click()
        else:
            options.first.click()

    def fill_required_fields(
        self,
        flight_no="0A 1234",
        from_city=None,
        next_city=None,
        destination_city=None,
        authorization_type="Specific (one flight)",
    ):
        self.select_authorization_type(authorization_type)
        self.flight_number_input.fill(flight_no)
        self.expected_volume_input.fill("100")
        if authorization_type == "Fixed (a period)":
            self.select_station(fixed=True)
            self.select_aircraft(fixed=True)
            valid_from = (datetime.now() + timedelta(days=1)).strftime(
                "%Y-%m-%d"
            )
            self.valid_from_input.fill(valid_from)
            self.flights_covered_input.click()
            self.select_option()
            return

        self.select_station()
        self.select_aircraft()
        self.select_flight_type("Domestic")
        fueling_time = (datetime.now() + timedelta(days=1)).replace(
            hour=5, minute=0, second=0, microsecond=0
        )
        self.fueling_time_input.fill(fueling_time.strftime("%Y-%m-%dT%H:%M"))
        self.arrival_time_input.fill("04:30")
        self.departure_time_input.fill("06:00")
        self.select_city("From City", from_city)
        self.select_city("Next City", next_city)
        self.select_city("Destination City", destination_city)

    def attempt_submit_request(self):
        self.submit_button.click()
        for _ in range(3):
            if self.submit_anyway_button.is_visible():
                self.submit_anyway_button.click()
            elif self.confirm_submit_button.is_visible():
                self.confirm_submit_button.click()
            else:
                break

        try:
            self.submit_button.wait_for(state="hidden", timeout=10000)
        except PlaywrightTimeoutError:
            return False
        return True

    def close_new_request(self):
        if not self.save_draft_button.is_visible():
            return
        close_button = self.page.get_by_label("Close")
        if close_button.count():
            close_button.last.click()
        else:
            self.page.keyboard.press("Escape")
        expect(self.save_draft_button).to_be_hidden()
