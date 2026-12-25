"""Locked OT tests TC01–TC14, TC19, TC20, TC28."""

import hashlib
import zipfile

import pytest
from datetime import datetime, date
from pathlib import Path
from xml.etree import ElementTree as ET

import ot_claim as ot

TEMPLATE = Path(r"D:\Documents\Claim\OT\OT Form.docx")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
HOLIDAYS = set(ot.parse_date_list(ot.SETTING_DEFAULTS["OT_HOLIDAYS"])[0])
PERSON = {
    "request_by": "Lại Hoàng Tuấn",
    "position": "Service PI/T&L Leader",
    "department": "Service PI/T&L",
    "manager": "Peter Lam",
}
REASON = "Lắp đặt máy X-ray cho Nhà máy bia Dung Quất - Work order: 370383434"


def _plan(start, end, flags=None, makeup=None, mode=None):
    return ot.calculate(
        start, end, HOLIDAYS, makeup or set(), flags or {}, mode=mode,
    )


def _rows(plan):
    found = []
    for item in plan.files:
        for span in item.rows:
            found.append(span.as_tuple())
    return found


def test_tc01_weekday_split_morning_afternoon():
    plan = _plan(datetime(2026, 12, 3, 6, 0), datetime(2026, 12, 3, 20, 0))
    assert _rows(plan) == [
        (datetime(2026, 12, 3, 6, 0), datetime(2026, 12, 3, 7, 15)),
        (datetime(2026, 12, 3, 18, 15), datetime(2026, 12, 3, 20, 0)),
    ]
    assert [span.as_tuple() for span in plan.removed] == [
        (datetime(2026, 12, 3, 7, 15), datetime(2026, 12, 3, 18, 15)),
    ]


def test_tc02_inside_window_has_no_file():
    plan = _plan(datetime(2026, 12, 3, 9, 0), datetime(2026, 12, 3, 17, 0))
    assert _rows(plan) == []
    assert plan.code == "inside_window"
    assert plan.files == []


def test_tc03_exact_window_is_empty():
    plan = _plan(datetime(2026, 12, 3, 7, 15), datetime(2026, 12, 3, 18, 15))
    assert _rows(plan) == []
    assert plan.code == "inside_window"


def test_tc04_boundaries_keep_the_outside_minute():
    morning = _plan(datetime(2026, 12, 3, 7, 14), datetime(2026, 12, 3, 7, 16))
    evening = _plan(datetime(2026, 12, 3, 18, 14), datetime(2026, 12, 3, 18, 16))
    assert _rows(morning) == [
        (datetime(2026, 12, 3, 7, 14), datetime(2026, 12, 3, 7, 15)),
    ]
    assert _rows(evening) == [
        (datetime(2026, 12, 3, 18, 15), datetime(2026, 12, 3, 18, 16)),
    ]


def test_tc05_saturday_keeps_office_hours():
    plan = _plan(datetime(2026, 10, 31, 8, 0), datetime(2026, 10, 31, 17, 0))
    assert _rows(plan) == [
        (datetime(2026, 10, 31, 8, 0), datetime(2026, 10, 31, 17, 0)),
    ]
    assert plan.removed == []


def test_tc06_new_year_from_the_list():
    plan = _plan(datetime(2026, 1, 1, 8, 0), datetime(2026, 1, 1, 17, 0))
    assert _rows(plan) == [
        (datetime(2026, 1, 1, 8, 0), datetime(2026, 1, 1, 17, 0)),
    ]
    assert plan.removed == []


def test_tc07_hung_kings_compensatory_monday():
    plan = _plan(datetime(2026, 4, 27, 8, 15), datetime(2026, 4, 27, 17, 15))
    assert _rows(plan) == [
        (datetime(2026, 4, 27, 8, 15), datetime(2026, 4, 27, 17, 15)),
    ]


def test_tc08_makeup_saturday_is_cut():
    day = date(2026, 8, 22)
    plan = _plan(
        datetime(2026, 8, 22, 8, 0), datetime(2026, 8, 22, 19, 0),
        flags={day: False}, makeup={day},
    )
    assert _rows(plan) == [
        (datetime(2026, 8, 22, 18, 15), datetime(2026, 8, 22, 19, 0)),
    ]


def test_tc09_manual_holiday_keeps_the_day():
    plan = _plan(
        datetime(2026, 12, 3, 8, 0), datetime(2026, 12, 3, 20, 0),
        flags={date(2026, 12, 3): True},
    )
    assert _rows(plan) == [
        (datetime(2026, 12, 3, 8, 0), datetime(2026, 12, 3, 20, 0)),
    ]


def test_tc10_unticked_holiday_is_an_office_day():
    plan = _plan(
        datetime(2026, 1, 1, 8, 0), datetime(2026, 1, 1, 20, 0),
        flags={date(2026, 1, 1): False},
    )
    assert _rows(plan) == [
        (datetime(2026, 1, 1, 18, 15), datetime(2026, 1, 1, 20, 0)),
    ]


def test_tc11_keep_overnight_as_one_file():
    plan = _plan(
        datetime(2026, 12, 4, 18, 15), datetime(2026, 12, 5, 10, 0),
        mode="keep",
    )
    assert plan.need_choice is False
    assert len(plan.files) == 1
    assert plan.files[0].day == date(2026, 12, 4)
    assert plan.files[0].request_date == "04/12/2026"
    assert _rows(plan) == [
        (datetime(2026, 12, 4, 18, 15), datetime(2026, 12, 5, 10, 0)),
    ]


def test_tc12_split_overnight_into_two_files():
    plan = _plan(
        datetime(2026, 12, 2, 6, 0), datetime(2026, 12, 3, 20, 0),
        mode="split",
    )
    assert [item.day for item in plan.files] == [date(2026, 12, 2), date(2026, 12, 3)]
    assert [span.as_tuple() for span in plan.files[0].rows] == [
        (datetime(2026, 12, 2, 6, 0), datetime(2026, 12, 2, 7, 15)),
        (datetime(2026, 12, 2, 18, 15), datetime(2026, 12, 3, 0, 0)),
    ]
    assert [span.as_tuple() for span in plan.files[1].rows] == [
        (datetime(2026, 12, 3, 0, 0), datetime(2026, 12, 3, 7, 15)),
        (datetime(2026, 12, 3, 18, 15), datetime(2026, 12, 3, 20, 0)),
    ]


def test_tc13_longer_than_one_night_is_one_file_per_day():
    plan = _plan(datetime(2026, 12, 1, 20, 0), datetime(2026, 12, 3, 20, 0))
    assert plan.forced_split is True
    assert plan.need_choice is False
    assert [item.day for item in plan.files] == [
        date(2026, 12, 1), date(2026, 12, 2), date(2026, 12, 3),
    ]


def test_tc14_reason_sentence():
    assert ot.build_reason(
        "Lắp đặt máy X-ray", "Nhà máy bia Dung Quất", "370383434",
    ) == REASON


def _document_root(path):
    with zipfile.ZipFile(path) as archive:
        return ot._load_xml(archive.read("word/document.xml"))


def _table_rows(path):
    root = _document_root(path)
    body = root.find(W + "body")
    table = body.find(W + "tbl")
    rows = []
    for row in table.findall(W + "tr"):
        cells = []
        for cell in row.findall(W + "tc"):
            cells.append("".join(node.text or "" for node in cell.iter(W + "t")).strip())
        rows.append(cells)
    return rows, root


def _section_time_rows(rows, start_label):
    section = None
    found = []
    for cells in rows:
        label = cells[0] if cells else ""
        if label.lower().startswith(start_label):
            section = True
            continue
        if section and label.lower().startswith("break time"):
            continue
        if section and label and not label.lower().startswith("from"):
            if label not in ("Date",) and "Date" not in cells:
                section = False
                continue
        words = [item for item in cells if item]
        if section and words and set(words) <= {"Date", "Time"}:
            continue
        if section and (not label or label == "Date"):
            if any(cells):
                found.append(cells)
    return found


def _black_contains(root, text):
    for node in root.iter(W + "t"):
        if text not in (node.text or ""):
            continue
        parent = None
        for run in root.iter(W + "r"):
            if node in list(run):
                parent = run
                break
        assert parent is not None
        color = parent.find(W + "rPr").find(W + "color")
        assert color.get(W + "val") == "000000"
        return
    raise AssertionError(text)


def test_tc19_fill_one_weekend_row(tmp_path):
    assert TEMPLATE.is_file()
    original = TEMPLATE.read_bytes()
    original_hash = hashlib.sha256(original).hexdigest()
    plan = _plan(datetime(2026, 10, 31, 8, 0), datetime(2026, 10, 31, 17, 0))
    dest = tmp_path / "filled.docx"
    ot.filled_docx_copy(TEMPLATE, dest, plan.files[0], PERSON, REASON, "01:00")
    assert hashlib.sha256(TEMPLATE.read_bytes()).hexdigest() == original_hash
    rows, root = _table_rows(dest)
    flat = "\n".join(" | ".join(cells) for cells in rows)
    assert "Lại Hoàng Tuấn" in flat
    assert "Service PI/T&L Leader" in flat
    assert "Service PI/T&L" in flat
    assert "Peter Lam" in flat
    assert REASON in flat
    assert "From: 31/10/2026" in flat
    assert "To: 31/10/2026" in flat
    assert flat.count("31/10/2026") >= 1
    assert "08:00" in flat and "17:00" in flat
    break_rows = [cells for cells in rows if cells and cells[0] == "Break time"]
    assert len(break_rows) == 1
    assert "01:00" in break_rows[0]
    estimated = flat.split("Actual overtime")[0]
    assert "01:00" not in estimated
    body_text = "".join(node.text or "" for node in root.iter(W + "t"))
    assert "Please replace blue text" not in body_text
    assert "Please refer to the MTVN guideline" not in body_text
    assert "Remarks" in body_text
    for cells in rows:
        label = cells[0] if cells else ""
        if label.startswith("Approved by") or label in ("Pre-approval date", "Post-approval date"):
            assert all(not item for item in cells[1:])
    _black_contains(root, "Lại Hoàng Tuấn")
    _black_contains(root, REASON)
    with zipfile.ZipFile(TEMPLATE) as source, zipfile.ZipFile(dest) as filled:
        media = [name for name in source.namelist() if name.startswith("word/media/")]
        assert media
        for name in media:
            assert source.read(name) == filled.read(name)


def test_tc20_two_rows_do_not_overwrite_break(tmp_path):
    plan = _plan(datetime(2026, 12, 3, 6, 0), datetime(2026, 12, 3, 20, 0))
    dest = tmp_path / "two.docx"
    ot.filled_docx_copy(TEMPLATE, dest, plan.files[0], PERSON, REASON, "01:00")
    rows, _root = _table_rows(dest)

    def filled_slots(start_label, stop_labels):
        active = False
        count = 0
        for cells in rows:
            label = cells[0] if cells else ""
            if label.lower().startswith(start_label):
                active = True
                continue
            if active and any(label.lower().startswith(item) for item in stop_labels):
                break
            if not active or (label and label != "Break time"):
                if active and label and "Date" not in cells and label not in ("Date", "Time"):
                    break
            if active and label == "Break time":
                continue
            words = [item for item in cells if item]
            if active and words and set(words) <= {"Date", "Time"}:
                continue
            if active and any("/" in item for item in cells):
                count += 1
        return count

    assert filled_slots("estimated overtime", ("pre-approval",)) == 2
    assert filled_slots("actual overtime", ("approved by",)) == 2
    break_rows = [cells for cells in rows if cells and cells[0] == "Break time"]
    assert break_rows
    assert not any("/" in item for item in break_rows[0])
    assert "01:00" in break_rows[0]


def test_tc28_five_rows_do_not_create_a_pdf(tmp_path):
    day = date(2026, 12, 3)
    rows = [
        ot.Span(datetime(2026, 12, 3, hour, 0), datetime(2026, 12, 3, hour, 10))
        for hour in range(5)
    ]
    files = [ot.OtFile(day, rows, [], False, ot.pdf_name_for(day))]
    result = ot.export_ot_pdfs(
        TEMPLATE, tmp_path, files, PERSON, REASON, "01:00", lambda _path: True,
    )
    assert result["ok"] is False
    assert "4 dòng" in result["message"]
    assert list(tmp_path.glob("*.pdf")) == []


def test_tc30_two_separate_days_make_two_files():
    weekday = _plan(datetime(2026, 12, 3, 18, 15), datetime(2026, 12, 3, 20, 0))
    saturday = _plan(datetime(2026, 12, 5, 8, 0), datetime(2026, 12, 5, 12, 0))
    batch = ot.batch_files([weekday, saturday])
    assert batch.code is None
    assert [item.pdf_name for item in batch.files] == [
        "2026_12_03_OT Form.pdf",
        "2026_12_05_OT Form.pdf",
    ]
    assert batch.files[1].rows[0].as_tuple() == (
        datetime(2026, 12, 5, 8, 0),
        datetime(2026, 12, 5, 12, 0),
    )


def test_tc31_duplicate_day_blocks_every_file():
    first = _plan(datetime(2026, 12, 3, 18, 15), datetime(2026, 12, 3, 20, 0))
    second = _plan(datetime(2026, 12, 3, 18, 30), datetime(2026, 12, 3, 21, 0))
    batch = ot.batch_files([first, second])
    assert batch.files == []
    assert batch.code == "duplicate"
    assert "03/12/2026" in batch.message
    assert "trùng" in batch.message


def test_tc32_time_must_be_a_quarter_hour():
    assert ot.clock_issue("07:10", ot.TIME_CHOICES) == "Giờ phải là bước 15 phút."
    assert ot.clock_issue("18:15", ot.TIME_CHOICES) == ""
    assert ot.TIME_CHOICES[0] == "00:00"
    assert ot.TIME_CHOICES[-1] == "23:45"
    assert ot.BREAK_CHOICES[0] == "00:00"
    assert ot.BREAK_CHOICES[-1] == "03:00"
    assert "01:00" in ot.BREAK_CHOICES


def test_tc37_same_day_keeps_the_start_date():
    start = date(2026, 12, 3)
    assert ot.end_date_for_count(start, 1) == start
    assert ot.span_day_count(start, start) == 1


def test_tc38_three_days_end_two_days_later():
    start = date(2026, 12, 3)
    assert ot.end_date_for_count(start, 3) == date(2026, 12, 5)


def test_tc39_manual_end_date_counts_inclusive_days():
    assert ot.span_day_count(date(2026, 12, 3), date(2026, 12, 6)) == 4


def test_tc33_default_template_sits_beside_the_app():
    path = ot.bundled_template()
    assert path.name == "OT Form.docx"
    assert path.parent == Path(ot.__file__).resolve().parent
    assert path.is_file()


def _history_form(index):
    return {
        "start_date": "13/12/2026",
        "start_time": "07:30",
        "end_date": "13/12/2026",
        "end_time": "22:00",
        "customer": "Pepsico",
        "wo": "370%s" % index,
        "job": "Lắp máy",
        "break": "01:00",
        "holiday": False,
    }


def test_history_keeps_the_ten_newest(tmp_path):
    path = tmp_path / "ot_history.json"
    for index in range(12):
        ot.remember_export(path, [_history_form(index)], "17/12/2026 11:%02d" % index)
    items = ot.load_history(path)
    assert len(items) == 10
    assert items[0]["forms"][0]["wo"] == "37011"
    assert items[-1]["forms"][0]["wo"] == "3702"
    assert items[0]["label"].startswith("13/12/2026 · Pepsico · 37011")
    assert ot.load_history(tmp_path / "missing.json") == []


def test_print_pdfs_returns_without_word(tmp_path, monkeypatch):
    first = tmp_path / "a.pdf"
    second = tmp_path / "b.pdf"
    first.write_bytes(b"%PDF")
    second.write_bytes(b"%PDF")
    sent = []
    monkeypatch.setattr(ot, "send_to_printer", lambda path: sent.append(Path(path).name))
    ot.print_pdfs([first, second])
    assert sent == ["a.pdf", "b.pdf"]


def test_print_pdfs_keeps_the_pdf_when_windows_refuses(tmp_path, monkeypatch):
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF")

    def refuse(_path):
        raise OSError("no printer")

    monkeypatch.setattr(ot, "send_to_printer", refuse)
    with pytest.raises(RuntimeError, match="Không in được"):
        ot.print_pdfs([pdf])


def test_print_missing_pdf_reports_failure(tmp_path):
    with pytest.raises(RuntimeError, match="Không in được"):
        ot.print_pdfs([tmp_path / "missing.pdf"])


def test_wait_is_off_while_asking_to_overwrite(tmp_path, monkeypatch):
    folder = tmp_path / "out"
    folder.mkdir()
    (folder / "2026_12_04_OT Form.pdf").write_bytes(b"old")
    busy = {"on": False}
    during_fill = []
    during_question = []

    def on_work(active):
        busy["on"] = active

    def fill(_template, _temporary, _item, _person, _reason, _break, pdf_path=None):
        during_fill.append(busy["on"])
        Path(pdf_path).write_bytes(b"%PDF")

    def overwrite(_path):
        during_question.append(busy["on"])
        return True

    monkeypatch.setattr(ot, "fill_ot_form", fill)
    files = [
        ot.OtFile(date(2026, 12, 3), [1], [], False, "2026_12_03_OT Form.pdf"),
        ot.OtFile(date(2026, 12, 4), [1], [], False, "2026_12_04_OT Form.pdf"),
    ]
    result = ot.export_ot_pdfs(
        ot.bundled_template(), folder, files, {}, "", "01:00", overwrite, on_work,
    )
    assert result["ok"]
    assert during_fill == [True, True]
    assert during_question == [False]
    assert busy["on"] is False
