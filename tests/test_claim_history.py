from pathlib import Path

import AutoClaim
import autoclaim_core as core


def _payload(index):
    return {
        "scope": "3",
        "city_date": "01/12/2026",
        "province_date": "01/12/2026",
        "location": "HCM",
        "rows": [{
            "date": "0%d/12/2026" % ((index % 9) + 1),
            "company": "Khach %s" % index,
            "allowance": 160000,
            "overnight": True,
            "tag": "HCM",
            "path": "",
        }],
        "manual": [],
        "attachments": [],
    }


def test_claim_history_keeps_the_ten_newest(tmp_path):
    path = tmp_path / "claim_history.json"
    for index in range(12):
        core.remember_claim_export(path, _payload(index), "17/12/2026 13:%02d" % index)
    items = core.load_claim_history(path)
    assert len(items) == 10
    assert items[0]["rows"][0]["company"] == "Khach 11"
    assert items[-1]["rows"][0]["company"] == "Khach 2"
    assert "dòng" in items[0]["label"]
    assert core.load_claim_history(tmp_path / "missing.json") == []
    path.write_text("{", encoding="utf-8")
    assert core.load_claim_history(path) == []


def test_other_costs_keep_edited_amounts():
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    tag = core.normalize_location(app.location_var.get()) or "HCM"
    first = {
        "date": "01/12/2026", "company": "Alpha", "state": "",
        "is_main": True, "path": Path("a.pdf"),
    }
    second = {
        "date": "02/12/2026", "company": "Beta", "state": "",
        "is_main": True, "path": Path("b.pdf"),
    }
    groups = {tag: {"rows": [first, second], "is_tinh": False}}
    app._fill_preview(groups)
    shown = [row for row in app._preview_rows if not row.get("extra")]
    shown[0]["overnight"].set(True)
    shown[1]["_syncing"] = True
    shown[1]["amount"].set("150.000")
    shown[1]["_syncing"] = False
    app._committed_manual = [{
        "manual": True,
        "tag": "TINH",
        "date": "03/12/2026",
        "description": "Khach san",
        "amounts": {4: 500000},
    }]
    app._fill_preview(groups, keep_edits=True)
    shown = [row for row in app._preview_rows if not row.get("extra")]
    assert shown[0]["overnight"].get() is True
    assert core.parse_allowance(shown[0]["amount"].get()) == core.parse_allowance(app.overnight_var.get())
    assert core.parse_allowance(shown[1]["amount"].get()) == 150000
    assert any(row.get("extra") for row in app._preview_rows)
    app._fill_preview(groups)
    shown = [row for row in app._preview_rows if not row.get("extra")]
    assert shown[0]["overnight"].get() is False
    assert core.parse_allowance(shown[0]["amount"].get()) == core.parse_allowance(app.allowance_var.get())
    app.destroy()


def test_claim_history_reopens_the_saved_amounts(tmp_path, monkeypatch):
    app = AutoClaim.AutoClaimApp()
    app.withdraw()
    tag = core.normalize_location(app.location_var.get()) or "HCM"
    item = {
        "date": "04/12/2026", "company": "Gamma", "state": "BD",
        "is_main": False, "path": Path("c.pdf"),
    }
    groups = {"TINH": {"rows": [item], "is_tinh": True}}
    app._preview = {"groups": groups, "modes": {}, "signature": app._scan_signature()}
    app._fill_preview(groups)
    row = app._preview_rows[0]
    row["overnight"].set(True)
    app._committed_manual = []
    app._committed_attach = []
    snapshot = app._claim_snapshot()
    path = tmp_path / "claim_history.json"
    monkeypatch.setitem(app.paths, "claim_history", path)
    core.remember_claim_export(path, snapshot, "17/12/2026 13:10")
    app._fill_preview({})
    loaded = core.load_claim_history(path)[0]
    app._load_claim_history(loaded)
    shown = [one for one in app._preview_rows if not one.get("extra")]
    assert len(shown) == 1
    assert shown[0]["overnight"].get() is True
    assert core.parse_allowance(shown[0]["amount"].get()) == core.parse_allowance(app.overnight_var.get())
    assert shown[0]["item"].get("_keep_amount") is None
    assert app.confirm_btn["state"] == "normal"
    app.destroy()
