from pathlib import Path

from openpyxl import load_workbook

import AutoClaim
import autoclaim_core as core

TEMPLATE = Path(__file__).resolve().parent.parent / "Template_Claim.xlsx"


def _fill_row(app, invoice=None, no_invoice=False):
    app._open_manual_popup()
    widgets = app._manual_widgets[0]
    widgets["date"].insert(0, "05/12/2026")
    widgets["description"].insert(0, "Khach san Da Lat")
    first_column = next(iter(widgets["amounts"]))
    widgets["amounts"][first_column].insert(0, "500,000")
    if invoice:
        widgets["invoice"].insert(0, invoice)
    if no_invoice:
        widgets["no_invoice"].set(True)
    return widgets


def test_invoice_column_sits_after_description():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    keys = [spec["key"] for spec in app._manual_column_specs()]
    assert keys[:4] == ["nhom", "date", "desc", "invoice"]
    app.destroy()


def test_row_without_invoice_is_red_and_blocked():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    widgets = _fill_row(app)
    rows, errors = app._manual_rows_for_export()
    assert rows == []
    assert any("số hóa đơn" in line for line in errors)
    assert widgets["invoice"].cget("bg") == AutoClaim.BAD_BG
    app.confirm_manual()
    assert app._committed_manual == []
    app.destroy()


def test_invoice_number_is_kept():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    widgets = _fill_row(app, invoice="0001234")
    rows, errors = app._manual_rows_for_export()
    assert errors == []
    assert rows[0]["invoice"] == "0001234"
    assert rows[0]["no_invoice"] is False
    assert widgets["invoice"].cget("bg") == AutoClaim.ENTRY_BG
    app.destroy()


def test_no_invoice_tick_clears_and_locks_the_box():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    widgets = _fill_row(app, invoice="999", no_invoice=True)
    assert widgets["invoice"].get() == ""
    assert widgets["invoice"].cget("state") == "disabled"
    rows, errors = app._manual_rows_for_export()
    assert errors == []
    assert rows[0]["invoice"] == ""
    assert rows[0]["no_invoice"] is True
    widgets["no_invoice"].set(False)
    assert widgets["invoice"].cget("state") == "normal"
    app.destroy()


def test_blank_row_is_skipped_without_error():
    app = AutoClaim.AutoClaimApp()
    app._open_manual_popup()
    app.withdraw()
    rows, errors = app._manual_rows_for_export()
    assert rows == [] and errors == []
    app.destroy()


def test_excel_writes_invoice_in_column_c(tmp_path):
    dest = tmp_path / "out.xlsx"
    rows = [
        {"manual": True, "tag": "TINH", "date": "05/12/2026", "description": "Khach san",
         "invoice": "0001234", "no_invoice": False, "amounts": {6: 500000}},
        {"manual": True, "tag": "TINH", "date": "06/12/2026", "description": "Taxi",
         "invoice": "", "no_invoice": True, "amounts": {7: 80000}},
    ]
    core.save_summary_workbook(TEMPLATE, dest, rows, True, 160000)
    sheet = load_workbook(dest)["MTVN-Period expenses"]
    assert sheet["C13"].value == "0001234"
    assert sheet["C14"].value is None
    assert sheet["F13"].value == 500000
    assert isinstance(sheet["C13"].value, str)  # chữ: SUM của mẫu không cộng số hóa đơn


def test_history_keeps_invoice(tmp_path, monkeypatch):
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    app._committed_manual = [
        {"manual": True, "tag": "TINH", "date": "05/12/2026", "description": "Khach san",
         "invoice": "0001234", "no_invoice": False, "amounts": {6: 500000}},
        {"manual": True, "tag": "TINH", "date": "06/12/2026", "description": "Taxi",
         "invoice": "", "no_invoice": True, "amounts": {7: 80000}},
    ]
    app._committed_attach = []
    snapshot = app._claim_snapshot()
    path = tmp_path / "claim_history.json"
    monkeypatch.setitem(app.paths, "claim_history", path)
    core.remember_claim_export(path, snapshot, "28/12/2026 17:00")
    app._committed_manual = []
    app._load_claim_history(core.load_claim_history(path)[0])
    assert app._committed_manual[0]["invoice"] == "0001234"
    assert app._committed_manual[0]["no_invoice"] is False
    assert app._committed_manual[1]["invoice"] == ""
    assert app._committed_manual[1]["no_invoice"] is True
    app.destroy()


def test_source_viewer_is_gone():
    assert not hasattr(AutoClaim.AutoClaimApp, "show_source")
    assert AutoClaim.APP_VERSION == "2.2.1"
