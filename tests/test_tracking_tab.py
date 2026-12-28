from datetime import datetime

import AutoClaim
import autoclaim_core as core


def _app(tmp_path, monkeypatch, items=()):
    path = tmp_path / "tracking.json"
    core.save_tracking(path, list(items))
    monkeypatch.setattr(core, "app_paths", lambda d, _orig=core.app_paths: dict(_orig(d), tracking=path))
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    return app, path


def test_tab_shows_waiting_items_and_totals(tmp_path, monkeypatch):
    late = core.make_job_item("Job cũ", 450000, "01/01/2020", "2026-12-17T09:00:00")
    ot = core.make_ot_item([{"request_date": "25/12/2026", "description": "A", "hours": 1.5}],
                           "30/12/2099", "2026-12-26T09:00:00", "OT")
    app, _path = _app(tmp_path, monkeypatch, [late, ot])
    rows = app.track_tree.get_children()
    assert set(rows) == {late["id"], ot["id"]}
    assert "overdue" in app.track_tree.item(late["id"], "tags")
    assert app.track_tree.set(late["id"], "due") == "450.000"
    assert "450.000" in app.track_job_label.cget("text")
    assert "1.5 giờ" in app.track_ot_label.cget("text")
    app.track_view_var.set("Quá hạn")
    app._refresh_tracking()
    assert app.track_tree.get_children() == (late["id"],)
    app.destroy()


def test_partial_receipt_then_full(tmp_path, monkeypatch):
    item = core.make_job_item("Job", 450000, "30/12/2099", "2026-12-28T09:00:00")
    app, path = _app(tmp_path, monkeypatch, [item])
    app.track_tree.selection_set(item["id"])
    app._track_receipt()
    popup = app._track_receipt_popup
    entries = [w for w in popup.winfo_children()[0].winfo_children() if w.winfo_class() == "Entry"]
    amount = entries[1]
    amount.delete(0, "end")
    amount.insert(0, "200.000")
    app._track_receipt_save()  # thiếu lý do -> chưa lưu
    assert core.load_tracking(path)[0]["receipts"] == []
    short = [w for w in popup.winfo_children()[0].winfo_children() if w.winfo_class() == "Frame"][0]
    boxes = [w for w in short.winfo_children() if w.winfo_class() == "TCombobox"]
    boxes[0].set("Chuyển thiếu")
    app._track_receipt_save()
    saved = core.load_tracking(path)[0]
    assert core.job_received(saved) == 200000 and core.job_waiting(saved) == 250000
    assert app.track_tree.set(item["id"], "waiting") == "250.000"
    app.destroy()


def test_remove_asks_first(tmp_path, monkeypatch):
    item = core.make_job_item("Job", 100000, "30/12/2099", "2026-12-28T09:00:00")
    app, path = _app(tmp_path, monkeypatch, [item])
    app.track_tree.selection_set(item["id"])
    monkeypatch.setattr(app, "ask_yes_no", lambda *a, **k: False)
    app._track_remove()
    assert len(core.load_tracking(path)) == 1
    monkeypatch.setattr(app, "ask_yes_no", lambda *a, **k: True)
    app._track_remove()
    assert core.load_tracking(path) == []
    app.destroy()


def test_claim_export_adds_a_job_item(tmp_path, monkeypatch):
    app, path = _app(tmp_path, monkeypatch)
    rows = [{"date": "05/12/2026", "company": "A", "allowance": 120000},
            {"manual": True, "tag": "TINH", "date": "06/12/2026", "description": "KS", "amounts": {6: 300000}}]
    app._pending_claim_history = {"rows": [rows[0]], "manual": [rows[1]]}
    app._pending_track = {"expected": "05/01/2027", "groups": {"TINH": {"rows": rows, "is_tinh": True}}, "allowance": 120000}
    monkeypatch.setattr(app, "_remember_claim_history", lambda *_a: None)
    monkeypatch.setattr(app, "_show_results", lambda *_a: None)
    app._export_done([{"tag": "TINH"}], [], None)
    saved = core.load_tracking(path)
    assert len(saved) == 1
    assert saved[0]["kind"] == "job" and saved[0]["due_amount"] == 420000
    assert saved[0]["expected_date"] == "05/01/2027"
    app.destroy()


def test_expected_date_popup_cancel_returns_none(tmp_path, monkeypatch):
    app, _path = _app(tmp_path, monkeypatch)
    app.after(300, lambda: [w.destroy() for w in app.winfo_children() if w.winfo_class() == "Toplevel" and w.title() == "Ngày dự kiến nhận"])
    assert app.ask_expected_date() is None
    app.destroy()
