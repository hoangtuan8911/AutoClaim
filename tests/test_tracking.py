"""Port của tests/web/track.test.js (TT01–TT16) sang bản .pyw."""
from datetime import datetime

import autoclaim_core as core


class Span:
    def __init__(self, start, end):
        self.start = datetime.fromisoformat(start)
        self.end = datetime.fromisoformat(end)


def job(due=450000, expected="30/12/2026", stamp="t1"):
    return core.make_job_item("Job", due, expected, stamp)


def test_tt01_job_due_amount():
    rows = [
        {"company": "A", "allowance": 200000},
        {"company": "B", "allowance": 200000},
        {"company": "N/A"},
        {"manual": True, "amounts": {9: 50000}},
    ]
    assert core.job_due_amount(rows, 200000) == 450000


def test_tt02_only_na_rows():
    assert core.job_due_amount([{"company": "N/A"}], 200000) == 0


def test_tt03_ot_hours_minus_break():
    assert core.ot_file_hours([Span("2026-12-25T18:15:00", "2026-12-25T20:00:00")], "01:00") == 0.75


def test_tt04_break_longer_than_rows():
    assert core.ot_file_hours([Span("2026-12-25T18:15:00", "2026-12-25T18:45:00")], "01:00") == 0


def test_tt05_partial_job_receipt_stays_waiting():
    result = core.apply_job_receipt(job(), {
        "at": "26/12/2026", "amount": 200000, "reason": "Chuyển thiếu", "expected_date": "30/12/2026", "wait_more": True,
    })
    assert result["ok"]
    assert core.job_received(result["item"]) == 200000
    assert core.job_waiting(result["item"]) == 250000
    assert core.needs_more(result["item"])


def test_tt06_full_job_receipt():
    result = core.apply_job_receipt(job(), {"at": "26/12/2026", "amount": 450000})
    assert result["item"]["status"] == "paid"
    assert not core.needs_more(result["item"])
    assert core.job_waiting(result["item"]) == 0


def test_tt07_over_receipt_counts_as_paid():
    result = core.apply_job_receipt(job(), {"at": "26/12/2026", "amount": 500000})
    assert result["item"]["status"] == "paid"


def test_tt08_close_without_waiting_more():
    result = core.apply_job_receipt(job(), {
        "at": "26/12/2026", "amount": 200000, "reason": "Thiếu chứng từ", "expected_date": "30/12/2026", "wait_more": False,
    })
    assert result["item"]["status"] == "closed"
    assert core.job_received(result["item"]) == 200000
    assert core.job_waiting(result["item"]) == 0
    assert core.close_note(result["item"]) == ""


def test_tt08b_closing_short_receipt_needs_no_expected_date():
    short = {"at": "26/12/2026", "amount": 200000, "reason": "Thiếu chứng từ", "expected_date": ""}
    closed = core.apply_job_receipt(job(), dict(short, wait_more=False))
    assert closed["item"]["status"] == "closed"
    assert closed["item"]["expected_date"] == "30/12/2026"
    assert core.apply_job_receipt(job(), dict(short, wait_more=True))["ok"] is False


def test_tt09_partial_ot_receipt_keeps_date_and_description():
    item = core.make_ot_item([
        {"request_date": "25/12/2026", "description": "Job A", "hours": 1},
        {"request_date": "26/12/2026", "description": "Job B", "hours": 2},
    ], "30/12/2026", "t2", "OT")
    result = core.apply_ot_receipt(item, {
        "at": "27/12/2026", "line_indexes": [0], "reason": "Công ty chưa duyệt", "expected_date": "30/12/2026", "wait_more": True,
    })
    lines = result["item"]["lines"]
    assert lines[0]["received"] and not lines[1]["received"]
    assert lines[1]["request_date"] == "26/12/2026" and lines[1]["description"] == "Job B"
    assert core.needs_more(result["item"])


def test_tt10_missing_reason_does_not_save():
    item = job()
    result = core.apply_job_receipt(item, {"at": "26/12/2026", "amount": 200000, "expected_date": "30/12/2026", "wait_more": True})
    assert result["ok"] is False
    assert result["item"]["receipts"] == []


def test_tt11_incomplete_receipt_stores_reason_and_new_date():
    result = core.apply_job_receipt(job(expected="28/12/2026"), {
        "at": "26/12/2026", "amount": 100000, "reason": "Chuyển thiếu", "expected_date": "02/01/2027", "wait_more": True,
    })
    assert result["item"]["reason"] == "Chuyển thiếu"
    assert result["item"]["expected_date"] == "02/01/2027"


def test_tt12_due_date_today_is_not_overdue():
    assert not core.is_overdue(job(expected="25/12/2026"), datetime(2026, 12, 25, 18))


def test_tt13_day_after_due_date_is_overdue():
    assert core.is_overdue(job(expected="25/12/2026"), datetime(2026, 12, 26))


def test_tt14_paid_or_closed_is_not_overdue():
    paid = job(100, "25/12/2026")
    paid["status"] = "paid"
    closed = job(100, "25/12/2026", "t2")
    closed["status"] = "closed"
    assert not core.is_overdue(paid, datetime(2026, 12, 26))
    assert not core.is_overdue(closed, datetime(2026, 12, 26))


def test_tt15_waiting_totals_stay_separate():
    ot = core.make_ot_item([{"request_date": "25/12/2026", "description": "OT", "hours": 1.5}], "30/12/2026", "t2", "OT")
    assert core.waiting_totals([job(250000), ot]) == {"job": 250000, "ot": 1.5}


def test_tt16_bad_expected_date():
    assert "dd/mm/yyyy" in core.expected_date_issue("32/12/2026")
    assert core.expected_date_issue("30/12/2026") == ""


def test_views_and_save_load(tmp_path):
    waiting = job(expected="25/12/2026")
    paid = core.apply_job_receipt(job(stamp="t3"), {"at": "26/12/2026", "amount": 450000})["item"]
    today = datetime(2026, 12, 28)
    assert core.view_items([waiting, paid], "waiting", today) == [waiting]
    assert core.view_items([waiting, paid], "overdue", today) == [waiting]
    assert core.view_items([waiting, paid], "received", today) == [paid]
    path = tmp_path / "tracking.json"
    core.save_tracking(path, [waiting, paid])
    assert core.load_tracking(path) == [waiting, paid]
    path.write_text("{", encoding="utf-8")
    assert core.load_tracking(path) == []
