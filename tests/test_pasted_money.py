import pytest

import AutoClaim
import autoclaim_core as core


@pytest.mark.parametrize("text, number", [
    ("1.234.567", 1234567),
    ("1,234,567 đ", 1234567),
    (" 1 234 567 ", 1234567),
    ("1\xa0234\xa0567", 1234567),
    ("1.234.567,00", 1234567),
    ("1,234,567.00", 1234567),
    ("VND 500.000", 500000),
    ("500.000₫", 500000),
    ("500.000 VNĐ", 500000),
    ("1,234", 1234),
    ("500000", 500000),
])
def test_invoice_style_amounts_are_read(text, number):
    assert core.parse_pasted_money(text) == (number, "")


@pytest.mark.parametrize("text", ["1,234,567.50", "1.234,5", "12.5", "abc", "1.2345", "0"])
def test_bad_amounts_are_reported(text):
    number, problem = core.parse_pasted_money(text)
    assert number is None and problem


def test_empty_amount_is_no_problem():
    assert core.parse_pasted_money("  ") == (None, "")


def _popup_with_row(app):
    app._open_manual_popup()
    widgets = app._manual_widgets[0]
    widgets["date"].insert(0, "05/12/2026")
    widgets["invoice"].insert(0, "0001")
    entry = next(iter(widgets["amounts"].values()))
    return widgets, entry


def _paste(app, entry, text):
    entry.delete(0, "end")
    app.clipboard_clear()
    app.clipboard_append(text)
    entry.focus_force()
    app.update()
    entry.event_generate("<<Paste>>")
    app.update()


def test_paste_with_zero_decimals_is_not_100_times():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    _widgets, entry = _popup_with_row(app)
    _paste(app, entry, "1.234.567,00")
    assert entry.get() == "1.234.567"
    rows, errors = app._manual_rows_for_export()
    assert errors == []
    assert list(rows[0]["amounts"].values()) == [1234567]
    app.destroy()


def test_paste_with_real_decimals_is_red_and_reported_at_once():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    _widgets, entry = _popup_with_row(app)
    _paste(app, entry, "1,234,567.50")
    assert entry.get() == "1,234,567.50"
    assert entry.cget("bg") == AutoClaim.BAD_BG
    message = app._manual_error_var.get()
    assert "Dòng 1" in message and entry._money_label in message
    app.confirm_manual()
    assert app._committed_manual == []
    assert "Dòng 1" in app._manual_error_var.get()
    _paste(app, entry, "1,234,567 đ")
    assert entry.get() == "1.234.567"
    assert entry.cget("bg") == AutoClaim.ENTRY_BG
    assert app._manual_error_var.get() == ""
    app.destroy()


def test_amount_put_in_without_paste_is_still_checked_on_confirm():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    _widgets, entry = _popup_with_row(app)
    entry.insert(0, "1.234,5")
    rows, errors = app._manual_rows_for_export()
    assert rows == []
    assert any("Dòng 1 –" in line for line in errors)
    app.destroy()


def test_processing_box_shows_while_busy():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    assert app._processing_box.winfo_manager() == ""
    app._set_wait_cursor(True)
    assert app._processing_box.winfo_manager() == "place"
    assert app._processing_job is not None
    app._set_wait_cursor(False)
    assert app._processing_box.winfo_manager() == ""
    assert app._processing_job is None
    app.destroy()


def test_typing_digits_still_adds_thousand_separators():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    _widgets, entry = _popup_with_row(app)
    app._manual_popup.deiconify()
    entry.focus_force()
    app.update()
    for key in "1234567":
        entry.event_generate("<KeyPress>", keysym=key)
        entry.event_generate("<KeyRelease>", keysym=key)
        app.update()
    assert entry.get() == "1.234.567"
    app.destroy()
