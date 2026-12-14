from datetime import datetime
import re

import pytest
from playwright.sync_api import expect

from pages.audit_logs import AuditLogsPage
from utils.config import BASE_URL


ACTION_OPTIONS_TO_CHECK = ["Login success", "Logout"]
COLUMNS_TO_HIDE = ["Timestamp", "Organization", "Entity", "Role", "Actor"]
ORGANIZATION = "BPCL"
USER_EXPORT_ACTION = re.compile(
    r"(?:user.*(?:export|download)|(?:export|download).*user|excel)", re.I
)

pytestmark = pytest.mark.slow


@pytest.fixture
def audit_logs(super_admin_page):
    audit = AuditLogsPage(super_admin_page)
    audit.open()
    return audit


def wait_for_rows(audit):
    audit.page.wait_for_load_state("networkidle")
    try:
        expect(audit.rows.first).to_be_visible(timeout=8000)
    except AssertionError:
        pytest.skip("No records to check")


def expect_rows_contain(audit, *values):
    audit.page.wait_for_load_state("networkidle")
    for value in values:
        expect(
            audit.rows.filter(has_text=re.compile(re.escape(value), re.I)).first
        ).to_be_visible()
    rows = audit.rows.all_inner_texts()
    assert rows, "Expected matching audit-log rows"
    for row in rows:
        for value in values:
            assert re.search(re.escape(value), row, re.I), (
                f"Expected row to contain {value!r}, got {row!r}"
            )


def audit_row_cell(audit, row, column_name):
    headers = [
        re.sub(r"\s+", " ", header).strip()
        for header in audit.page.get_by_role("columnheader").all_inner_texts()
    ]
    cells = row.get_by_role("gridcell").all()
    try:
        index = headers.index(column_name)
    except ValueError as error:
        raise AssertionError(
            f"Could not find column {column_name!r}; available headers: "
            f"{headers!r}"
        ) from error
    if index >= len(cells):
        raise AssertionError(
            f"Column {column_name!r} has no corresponding cell in row"
        )
    return cells[index]


def audit_row_date(row):
    cell_texts = [
        cell.inner_text().strip()
        for cell in row.get_by_role("gridcell").all()
    ]
    for cell_text in cell_texts:
        try:
            return datetime.strptime(cell_text, "%d/%m/%Y %H:%M").date()
        except ValueError:
            continue
    raise AssertionError(
        f"Could not find a timestamp in audit row cells: {cell_texts!r}"
    )


def test_tc01_audit_logs_page_and_actor_search(audit_logs):
    audit = audit_logs
    expect(audit.heading).to_be_visible()
    wait_for_rows(audit)
    actor = audit_row_cell(
        audit, audit.rows.first, "Actor"
    ).inner_text().strip()
    assert actor, "Expected an actor in the first audit-log row"
    audit.search_by_actor(actor)
    try:
        expect_rows_contain(audit, actor)
    finally:
        if audit.search_box.input_value():
            audit.clear_search()
    expect(audit.search_box).to_have_value("")


def test_tc02_audit_log_details_open_and_close(audit_logs):
    audit = audit_logs
    wait_for_rows(audit)
    audit.open_first_log()
    expect(audit.popup).to_be_visible()
    audit.close_popup()
    expect(audit.popup).not_to_be_visible()


def test_tc03_hide_and_restore_audit_log_columns(audit_logs):
    audit = audit_logs
    wait_for_rows(audit)
    audit.open_columns()
    try:
        for column in COLUMNS_TO_HIDE:
            audit.hide_column(column)
            expect(audit.column_header(column)).not_to_be_visible()
        audit.show_all_columns()
    finally:
        audit.page.keyboard.press("Escape")
    for column in COLUMNS_TO_HIDE:
        expect(audit.column_header(column)).to_be_visible()


def test_tc04_filter_audit_logs_by_action_organization_entity_and_date(
    audit_logs,
):
    audit = audit_logs
    wait_for_rows(audit)
    first_row = audit.rows.first
    organization = audit_row_cell(
        audit, first_row, "Organization"
    ).inner_text().strip()
    row_action = audit_row_cell(
        audit, first_row, "Action"
    ).inner_text().strip()
    entity = audit_row_cell(audit, first_row, "Entity").inner_text().strip()
    row_date = audit_row_date(first_row)

    audit.select_organization(organization)
    audit.set_date_range(row_date.isoformat(), row_date.isoformat())
    audit.open_filters()
    audit.action_filter.click()
    for action_option in ACTION_OPTIONS_TO_CHECK:
        expect(
            audit.page.get_by_role("option", name=action_option, exact=True)
        ).to_be_visible()
    audit.page.get_by_role("option", name=row_action, exact=True).click()
    audit.select_entity(entity)
    audit.close_filters_btn.click()

    expect(audit.organization_filter).to_contain_text(organization)
    expect(audit.from_date).to_have_value(row_date.isoformat())
    expect(audit.to_date).to_have_value(row_date.isoformat())

    expect_rows_contain(audit, row_action, organization, entity)
    for row in audit.rows.all():
        filtered_date = audit_row_date(row)
        assert filtered_date == row_date


def test_tc05_download_audit_logs_as_pdf(audit_logs):
    audit = audit_logs
    wait_for_rows(audit)
    with audit.page.expect_download() as download_info:
        audit.page.get_by_role("button", name="Download", exact=True).click()
        audit.page.get_by_role(
            "menuitem", name="Download as PDF", exact=True
        ).click()
    download = download_info.value
    assert download.failure() is None
    assert download.suggested_filename.lower().endswith(".pdf")


def test_tc06_user_directory_excel_export_is_recorded_in_audit_logs(
    audit_logs,
):
    page = audit_logs.page

    clear_all_chip = page.get_by_role("button", name="Clear all", exact=True)
    if clear_all_chip.count():
        clear_all_chip.click()

    page.goto(f"{BASE_URL}/users")
    expect(page.get_by_role("heading", name="User Management")).to_be_visible()

    page.get_by_role("combobox", name="Organization").click()
    page.get_by_role("option", name=ORGANIZATION, exact=True).click()
    download_button = page.get_by_role("button", name="Download", exact=True)
    expect(download_button).to_be_enabled()
    download_button.click()

    with page.expect_download() as download_info:
        page.get_by_role("menuitem", name="Download as Excel").click()
    download = download_info.value
    assert download.failure() is None
    assert download.suggested_filename.lower().endswith(".xlsx")

    page.get_by_role("button", name="Audit Logs").click()
    expect(audit_logs.heading).to_be_visible()
    page.wait_for_load_state("networkidle")

    refresh_button = page.get_by_role("button", name="Refresh")
    if refresh_button.is_enabled():
        refresh_button.click()

    expect(audit_logs.rows.first).to_be_visible()
    audit_rows = audit_logs.rows.all_inner_texts()
    matching_export_rows = [
        row
        for row in audit_rows
        if USER_EXPORT_ACTION.search(row) and re.search(r"\bUSER\b", row, re.I)
    ]
    assert matching_export_rows, (
        f"Downloaded {download.suggested_filename}, but no matching USER export "
        "event appeared on the current Audit Logs page."
    )