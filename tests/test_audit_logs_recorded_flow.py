import pytest
from playwright.sync_api import expect

from pages.audit_logs import AuditLogsPage


pytestmark = pytest.mark.slow


@pytest.fixture
def audit_logs_recorded_flow(super_admin_page):
    audit = AuditLogsPage(super_admin_page)
    audit.go_to_dashboard()
    audit.click_audit_logs_navigation()
    expect(audit.heading).to_be_visible()
    return audit


def test_tc07_recorded_audit_logs_flow(audit_logs_recorded_flow):
    audit = audit_logs_recorded_flow

    audit.fill_actor_search("snv")
    audit.clear_search()

    audit.click_option("All organizations")
    audit.click_option("SNV AVIATION PRIVATE LTD")
    audit.fill_date_range("2026-12-10", "2026-12-11")

    audit.hide_recorded_columns(
        ["Timestamp", "Organization", "Entity", "Role", "Actor"]
    )
    audit.click_filter_panel_backdrop("ColumnsSr. No.")

    pdf_download = audit.download_pdf()
    assert pdf_download.failure() is None
    assert pdf_download.suggested_filename.lower().endswith(".pdf")

    audit.click_button("Filters")
    audit.click_option("All actions")
    audit.click_option("Document Accepted")
    audit.click_option("Document Accepted")
    audit.click_option("Fuel request accepted")
    audit.click_filter_panel_backdrop("FiltersActionFuel request")

    audit.click_button("Filters")
    audit.click_button("Clear all filters")
    audit.click_filter_panel_backdrop(
        "FiltersActionActionEntityEntityClear all filters"
    )

    audit.click_button("Filters")
    audit.click_option("All entities")
    audit.click_option("FUEL_REQUEST")
    audit.click_filter_panel_backdrop(
        "FiltersActionActionEntityFUEL_REQUESTEntityClear all filters"
    )

    audit.click_button("Filters")
    audit.click_button("Clear all filters")
    audit.click_button("Close filters")
    audit.clear_date_range()

    second_pdf_download = audit.download_pdf()
    assert second_pdf_download.failure() is None
    assert second_pdf_download.suggested_filename.lower().endswith(".pdf")

    audit.click_text("Audit LogsDownload")
    audit.open_first_log()
    expect(audit.popup).to_be_visible()
    audit.close_popup()
    expect(audit.popup).to_be_hidden()

    audit.restore_all_columns()
    audit.click_filter_panel_backdrop("ColumnsSr. No.")

    audit.click_option("SNV AVIATION PRIVATE LTD")
    audit.click_option("BPCL")
    audit.fill_actor_search("")
    audit.click_option("BPCL")
    audit.click_option("AIR HQ, IAF")
    audit.click_option("AIR HQ, IAF")
    audit.click_option("All organizations")
