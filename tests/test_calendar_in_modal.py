"""Lịch chọn ngày mở từ popup Ngày dự kiến nhận (popup giữ grab) phải bấm được và đóng được."""
import tkinter as tk

import AutoClaim


def _toplevels(app, title):
    return [w for w in app.winfo_children() if isinstance(w, tk.Toplevel) and w.title() == title]


def test_calendar_works_inside_expected_date_popup():
    app = AutoClaim.AutoClaimApp()
    app.update()
    seen = {}

    def step_open():
        ask = _toplevels(app, "Ngày dự kiến nhận")[0]
        seen["ask"] = ask
        button = [w for w in ask.winfo_children()[1].winfo_children() if w.winfo_class() == "Button"][0]
        button.invoke()
        app.after(200, step_pick)

    def step_pick():
        cal = _toplevels(app, "Chọn ngày")[0]
        seen["grab_on_calendar"] = app.grab_current() is cal
        header = cal.winfo_children()[0]
        title = [w for w in header.winfo_children() if w.winfo_class() == "Label"][0]
        before = title.cget("text")
        [w for w in header.winfo_children() if w.winfo_class() == "Button" and w.cget("text") == ">"][0].invoke()
        seen["month_changed"] = title.cget("text") != before
        days = cal.winfo_children()[1]
        [w for w in days.winfo_children() if w.winfo_class() == "Button" and w.cget("text") == "15"][0].invoke()
        app.after(200, step_ok)

    def step_ok():
        ask = seen["ask"]
        seen["calendar_closed"] = not _toplevels(app, "Chọn ngày")
        seen["grab_back"] = app.grab_current() is ask
        buttons = ask.winfo_children()[-1]
        [w for w in buttons.winfo_children() if w.cget("text") == "Tiếp tục xuất"][0].invoke()

    def step_cancel_calendar():
        ask = _toplevels(app, "Ngày dự kiến nhận")[0]
        button = [w for w in ask.winfo_children()[1].winfo_children() if w.winfo_class() == "Button"][0]
        button.invoke()
        app.after(200, lambda: (_toplevels(app, "Chọn ngày")[0].destroy(), app.after(100, close_ask)))

    def close_ask():
        seen["grab_back_after_close"] = app.grab_current() is _toplevels(app, "Ngày dự kiến nhận")[0]
        _toplevels(app, "Ngày dự kiến nhận")[0].destroy()

    app.after(300, step_open)
    picked = app.ask_expected_date()
    assert seen == {
        "ask": seen["ask"], "grab_on_calendar": True, "month_changed": True,
        "calendar_closed": True, "grab_back": True,
    }
    assert picked is not None and picked.startswith("15/")

    app.after(300, step_cancel_calendar)
    assert app.ask_expected_date() is None
    assert seen["grab_back_after_close"] is True
    app.destroy()
