"""OT Claim rules and Word form fill. The window lives in AutoClaim.pyw."""

import json
import os
import re
import shutil
import sys
import tempfile
import time as _time
import zipfile
from datetime import datetime, time, timedelta
from pathlib import Path
from xml.etree import ElementTree as ET

MAX_TIME_ROWS = 4
HISTORY_LIMIT = 10
DEFAULT_BREAK = "01:00"
DEFAULT_WINDOW_START = "07:15"
DEFAULT_WINDOW_END = "18:15"
DEFAULT_OUTPUT_DIR = r"D:\Documents\Claim\OT"
TEMPLATE_NAME = "OT Form.docx"
# Thông tin cá nhân để trống: người dùng tự nhập trong Cấu hình hoặc lấy từ mẫu OT Form.
DEFAULT_REQUEST_BY = ""
DEFAULT_POSITION = ""
DEFAULT_DEPARTMENT = ""
DEFAULT_MANAGER = ""
DEFAULT_HOLIDAYS = (
    "01/01/2026",
    "16/02/2026",
    "17/02/2026",
    "18/02/2026",
    "19/02/2026",
    "20/02/2026",
    "27/04/2026",
    "30/04/2026",
    "01/05/2026",
    "01/09/2026",
    "02/09/2026",
)

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_LABELS = {
    "request by": "request_by",
    "position": "position",
    "department": "department",
    "request to (line manager)": "manager",
    "request date": "request_date",
    "reason for request (details)": "reason",
}

def bundled_template(app_dir=None):
    """OT Form.docx beside the app, same folder as Template_Claim.xlsx."""
    if app_dir is None:
        if getattr(sys, "frozen", False):
            app_dir = Path(sys.executable).resolve().parent
        else:
            app_dir = Path(__file__).resolve().parent
    return Path(app_dir) / TEMPLATE_NAME


DEFAULT_TEMPLATE = str(bundled_template())


SETTING_DEFAULTS = {
    "OT_REQUEST_BY": DEFAULT_REQUEST_BY,
    "OT_POSITION": DEFAULT_POSITION,
    "OT_DEPARTMENT": DEFAULT_DEPARTMENT,
    "OT_MANAGER": DEFAULT_MANAGER,
    "OT_OUTPUT_DIR": DEFAULT_OUTPUT_DIR,
    "OT_TEMPLATE": DEFAULT_TEMPLATE,
    "OT_WINDOW_START": DEFAULT_WINDOW_START,
    "OT_WINDOW_END": DEFAULT_WINDOW_END,
    "OT_HOLIDAYS": ";".join(DEFAULT_HOLIDAYS),
    "OT_MAKEUP_WORK": "",
}


class Span:
    def __init__(self, start, end):
        self.start = start
        self.end = end

    def as_tuple(self):
        return (self.start, self.end)


class OtFile:
    def __init__(self, day, rows, removed, holiday, pdf_name, reason="", break_time=""):
        self.day = day
        self.rows = rows
        self.removed = removed
        self.holiday = holiday
        self.pdf_name = pdf_name
        self.reason = reason
        self.break_time = break_time

    @property
    def request_date(self):
        return self.day.strftime("%d/%m/%Y")

    @property
    def from_date(self):
        return self.rows[0].start.strftime("%d/%m/%Y")

    @property
    def to_date(self):
        return self.rows[-1].end.strftime("%d/%m/%Y")


class Plan:
    def __init__(self):
        self.kind = "same"
        self.mode = "same"
        self.need_choice = False
        self.forced_split = False
        self.code = None
        self.message = ""
        self.files = []
        self.skipped = []
        self.days = []
        self.notices = []

    @property
    def kept(self):
        rows = []
        for item in self.files:
            rows.extend(item.rows)
        return rows

    @property
    def removed(self):
        rows = []
        for item in list(self.files) + list(self.skipped):
            rows.extend(item.removed)
        return rows


def parse_date(text):
    raw = str(text or "").strip()
    try:
        return datetime.strptime(raw, "%d/%m/%Y").date()
    except ValueError:
        return None


def parse_clock(text):
    raw = str(text or "").strip()
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", raw)
    if not match:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2))
    if hour > 23 or minute > 59:
        return None
    return time(hour, minute)


def format_clock(value):
    return "%02d:%02d" % (value.hour, value.minute)


def clock_choices(start, end):
    found = []
    cursor = datetime.combine(datetime(2000, 1, 1).date(), start)
    stop = datetime.combine(datetime(2000, 1, 1).date(), end)
    while cursor <= stop:
        found.append(format_clock(cursor.time()))
        cursor += timedelta(minutes=15)
    return tuple(found)


TIME_CHOICES = clock_choices(time(0, 0), time(23, 45))
BREAK_CHOICES = clock_choices(time(0, 0), time(3, 0))


def clock_issue(text, choices):
    parsed = parse_clock(text)
    if parsed is None:
        return "Giờ sai. Dùng HH:MM."
    if format_clock(parsed) not in choices:
        return "Giờ phải là bước 15 phút."
    return ""


def parse_date_list(text):
    found = []
    bad = []
    seen = set()
    for token in re.split(r"[;\n,]+", str(text or "")):
        token = token.strip()
        if not token:
            continue
        parsed = parse_date(token)
        if parsed is None:
            bad.append(token)
            continue
        if parsed in seen:
            continue
        seen.add(parsed)
        found.append(parsed)
    return found, bad


def format_date_list(dates):
    return ";".join(item.strftime("%d/%m/%Y") for item in dates)


def history_label(forms):
    if not forms:
        return "OT"
    first = forms[0]
    parts = [
        str(first.get("start_date") or "").strip() or "Không ngày",
        str(first.get("customer") or "").strip(),
        str(first.get("wo") or "").strip(),
    ]
    label = " · ".join(part for part in parts if part)
    if len(forms) > 1:
        label += " · %d form" % len(forms)
    return label


def load_history(path):
    path = Path(path)
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return []
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return []
    found = []
    for item in items:
        if isinstance(item, dict) and isinstance(item.get("forms"), list) and item["forms"]:
            found.append(item)
    return found[:HISTORY_LIMIT]


def remember_export(path, forms, saved_at):
    """Keep the newest exports. Older than the limit are dropped."""
    path = Path(path)
    entry = {
        "saved_at": saved_at,
        "label": history_label(forms),
        "forms": forms,
    }
    items = [entry] + load_history(path)
    items = items[:HISTORY_LIMIT]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"items": items}, ensure_ascii=False, indent=2), encoding="utf-8")
    return items


def build_reason(job, customer, work_order):
    job = str(job or "").strip()
    customer = str(customer or "").strip()
    work_order = str(work_order or "").strip()
    if not job or not customer or not work_order:
        return ""
    return "%s cho %s - Work order: %s" % (job, customer, work_order)


def pdf_name_for(day):
    return day.strftime("%Y_%m_%d") + "_OT Form.pdf"


def end_date_for_count(start, count):
    """Inclusive span: 1 day keeps the start date, 3 days ends two days later."""
    try:
        count = int(count)
    except (TypeError, ValueError):
        return None
    if start is None or count < 1:
        return None
    return start + timedelta(days=count - 1)


def span_day_count(start, end):
    if start is None or end is None or end < start:
        return None
    return (end - start).days + 1


def span_kind(start, end):
    days = (end.date() - start.date()).days
    if days <= 0:
        return "same"
    if days == 1:
        return "next_day"
    return "longer"


def is_full_ot_day(day, holidays, makeup, flags):
    if day in flags:
        if flags[day]:
            return True
    elif day in holidays:
        return True
    if day.weekday() >= 5 and day not in makeup:
        return True
    return False


def _clip_office(start, end, win_start, win_end):
    kept = []
    removed = []
    overlap_start = max(start, win_start)
    overlap_end = min(end, win_end)
    if overlap_start < overlap_end:
        removed.append(Span(overlap_start, overlap_end))
    if start < win_start:
        kept_end = min(end, win_start)
        if start < kept_end:
            kept.append(Span(start, kept_end))
    if end > win_end:
        kept_start = max(start, win_end)
        if kept_start < end:
            kept.append(Span(kept_start, end))
    return kept, removed


def _day_slices(start, end):
    slices = []
    cursor = start
    while cursor < end:
        midnight = datetime.combine(cursor.date() + timedelta(days=1), time(0, 0))
        stop = min(end, midnight)
        if cursor < stop:
            slices.append((cursor.date(), Span(cursor, stop)))
        cursor = stop
    return slices


def _merge_spans(spans):
    ordered = sorted(spans, key=lambda item: (item.start, item.end))
    if not ordered:
        return []
    merged = [Span(ordered[0].start, ordered[0].end)]
    for span in ordered[1:]:
        if span.start <= merged[-1].end:
            if span.end > merged[-1].end:
                merged[-1].end = span.end
        else:
            merged.append(Span(span.start, span.end))
    return merged


def _covered_days(start, end):
    days = []
    day = start.date()
    last = end.date()
    if end.hour == 0 and end.minute == 0 and end.second == 0 and last > day:
        last = last - timedelta(days=1)
    while day <= last:
        days.append(day)
        day = day + timedelta(days=1)
    return days


def calculate(start, end, holidays, makeup, flags=None, mode=None, window_start=None, window_end=None):
    """Cut one OT span into form files. holidays, makeup and flags are sets/dicts of dates."""
    plan = Plan()
    flags = flags or {}
    holidays = set(holidays or [])
    makeup = set(makeup or [])
    window_start = window_start or parse_clock(DEFAULT_WINDOW_START)
    window_end = window_end or parse_clock(DEFAULT_WINDOW_END)
    if end <= start:
        plan.code = "bad_range"
        plan.message = "Giờ kết thúc phải sau giờ bắt đầu."
        return plan
    plan.kind = span_kind(start, end)
    if plan.kind == "next_day" and mode not in ("keep", "split"):
        plan.need_choice = True
        plan.message = "Ca này kéo sang ngày hôm sau."
        return plan
    if plan.kind == "longer":
        plan.mode = "split"
        plan.forced_split = True
        plan.message = "Ca này dài hơn một đêm. App tách mỗi ngày một file."
    elif plan.kind == "same":
        plan.mode = "same"
    else:
        plan.mode = mode

    per_day = {}
    for day, piece in _day_slices(start, end):
        bucket = per_day.setdefault(day, {"kept": [], "removed": []})
        if is_full_ot_day(day, holidays, makeup, flags):
            bucket["kept"].append(piece)
            continue
        win_from = datetime.combine(day, window_start)
        win_to = datetime.combine(day, window_end)
        kept, removed = _clip_office(piece.start, piece.end, win_from, win_to)
        bucket["kept"].extend(kept)
        bucket["removed"].extend(removed)

    days = _covered_days(start, end)
    plan.days = [
        {"date": day, "holiday": is_full_ot_day(day, holidays, makeup, flags)}
        for day in days
    ]

    def make_file(day, rows, removed):
        return OtFile(day, _merge_spans(rows), _merge_spans(removed), plan.days and is_full_ot_day(day, holidays, makeup, flags), pdf_name_for(day))

    if plan.mode in ("same", "keep"):
        kept = []
        removed = []
        for day in days:
            bucket = per_day.get(day) or {"kept": [], "removed": []}
            kept.extend(bucket["kept"])
            removed.extend(bucket["removed"])
        rows = _merge_spans(kept)
        if rows:
            plan.files.append(OtFile(
                start.date(), rows, _merge_spans(removed),
                is_full_ot_day(start.date(), holidays, makeup, flags),
                pdf_name_for(start.date()),
            ))
    else:
        for day in days:
            bucket = per_day.get(day) or {"kept": [], "removed": []}
            item = make_file(day, bucket["kept"], bucket["removed"])
            if item.rows:
                plan.files.append(item)
            elif item.removed:
                item.pdf_name = ""
                plan.skipped.append(item)

    if any(len(item.rows) > MAX_TIME_ROWS for item in plan.files):
        plan.code = "too_many_rows"
        plan.message = "Form chỉ chứa 4 dòng giờ."
        return plan
    if not plan.files:
        plan.code = "inside_window"
        plan.message = (
            "Khoảng giờ này nằm trong khung %s–%s nên không có OT. App không tạo file."
            % (format_clock(window_start), format_clock(window_end))
        )
        return plan
    if plan.removed and not plan.message:
        plan.message = _cut_message(window_start, window_end, plan.removed, plan.kept)
    return plan


def batch_files(plans, window_start=None, window_end=None):
    """Join several calculated forms. A duplicate PDF name blocks every file."""
    result = Plan()
    result.kind = "batch"
    result.mode = "batch"
    plans = list(plans or [])
    if any(plan.need_choice for plan in plans):
        result.need_choice = True
        result.message = "Ca này kéo sang ngày hôm sau."
        return result
    if any(plan.code == "bad_range" for plan in plans):
        result.code = "bad_range"
        result.message = "Giờ kết thúc phải sau giờ bắt đầu."
        return result
    if any(plan.code == "too_many_rows" for plan in plans):
        result.code = "too_many_rows"
        result.message = "Form chỉ chứa 4 dòng giờ."
        return result
    seen = {}
    removed = []
    kept = []
    for plan in plans:
        result.days.extend(plan.days)
        result.skipped.extend(plan.skipped)
        if plan.forced_split:
            result.forced_split = True
        if plan.code == "inside_window" and plan.message:
            result.notices.append(plan.message)
        for item in plan.files:
            if item.pdf_name in seen:
                result.code = "duplicate"
                result.message = "Ngày %s bị trùng. Không tạo file." % item.day.strftime("%d/%m/%Y")
                result.files = []
                return result
            seen[item.pdf_name] = item.day
            result.files.append(item)
            removed.extend(item.removed)
            kept.extend(item.rows)
    if not result.files:
        result.code = "inside_window"
        result.message = result.notices[0] if result.notices else "Không có OT. App không tạo file."
        return result
    if removed:
        window_start = window_start or parse_clock(DEFAULT_WINDOW_START)
        window_end = window_end or parse_clock(DEFAULT_WINDOW_END)
        result.message = _cut_message(window_start, window_end, removed, kept)
    return result


def _cut_message(window_start, window_end, removed, kept):
    lines = ["Đã bỏ giờ nằm trong khung %s–%s:" % (format_clock(window_start), format_clock(window_end))]
    for span in removed:
        lines.append("• %s" % format_span(span))
    lines.append("Giữ lại:")
    for span in kept:
        lines.append("• %s" % format_span(span))
    return "\n".join(lines)


def format_span(span):
    return "%s %s → %s %s" % (
        span.start.strftime("%d/%m/%Y"),
        span.start.strftime("%H:%M"),
        span.end.strftime("%d/%m/%Y"),
        span.end.strftime("%H:%M"),
    )


def export_block_message(files):
    for item in files or []:
        if len(item.rows) > MAX_TIME_ROWS:
            return "Form chỉ chứa 4 dòng giờ."
    return ""


def template_issue(path):
    path = Path(path) if path else None
    if path is None or not str(path).strip() or not path.is_file():
        return "Chưa có mẫu OT Form.docx."
    try:
        text = _document_text(path)
    except (OSError, zipfile.BadZipFile, ET.ParseError):
        return "File mẫu không đúng OT Form.docx."
    if "General Information" not in text or "Break time" not in text:
        return "File mẫu không đúng OT Form.docx."
    return ""


_TEMPLATE_LABELS = {
    "request by": "OT_REQUEST_BY",
    "position": "OT_POSITION",
    "department": "OT_DEPARTMENT",
    "request to (line manager)": "OT_MANAGER",
}


def template_fields(path):
    """Đọc Request by / Position / Department / Line manager có sẵn trong mẫu OT Form, giống bản web."""
    with zipfile.ZipFile(path) as archive:
        root = _load_xml(archive.read("word/document.xml"))
    found = {}
    for row in root.iter(W + "tr"):
        cells = [cell for cell in row if cell.tag == W + "tc"]
        if len(cells) < 2:
            continue
        def text_of(cell):
            return " ".join("".join(node.text or "" for node in cell.iter(W + "t")).split())
        key = _TEMPLATE_LABELS.get(text_of(cells[0]).lower())
        if key and key not in found:
            found[key] = text_of(cells[-1])
    return {key: found.get(key, "") for key in _TEMPLATE_LABELS.values()}


def apply_template_fields(path, fields):
    """Ghi Request by / Position / Department / Line manager vào mẫu OT Form (các mục OT khác giữ nguyên).

    Sửa thẳng word/document.xml: xóa chữ cũ trong ô giá trị, thêm 1 đoạn chữ cùng kiểu chữ của ô.
    """
    path = Path(path)
    label_of = {label: key for label, key in _TEMPLATE_LABELS.items()}

    def plain(xml):
        return " ".join("".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", xml)).split()).lower()

    def escape(text):
        return str(text or "").strip().replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def fill_row(match):
        row = match.group(0)
        cells = list(re.finditer(r"<w:tc[ >].*?</w:tc>", row, flags=re.S))
        if len(cells) < 2:
            return row
        key = label_of.get(plain(cells[0].group(0)))
        if key is None:
            return row
        cell = cells[-1].group(0)
        cell = re.sub(r"<w:r[ >].*?</w:r>|<w:r/>|<w:proofErr[^>]*/>", "", cell, flags=re.S)
        mark = re.search(r"<w:pPr>.*?(<w:rPr>.*?</w:rPr>).*?</w:pPr>", cell, flags=re.S)
        run = "<w:r>%s<w:t xml:space=\"preserve\">%s</w:t></w:r>" % (mark.group(1) if mark else "", escape(fields.get(key)))
        cell = cell.replace("</w:p>", run + "</w:p>", 1)
        return row[:cells[-1].start()] + cell + row[cells[-1].end():]

    temporary = path.with_name(path.name + ".tmp")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "word/document.xml":
                xml = re.sub(r"<w:tr[ >].*?</w:tr>", fill_row, data.decode("utf-8"), flags=re.S)
                data = xml.encode("utf-8")
            zout.writestr(info, data)
    os.replace(temporary, path)
    return path


def _document_text(path):
    with zipfile.ZipFile(path) as archive:
        root = _load_xml(archive.read("word/document.xml"))
    return "".join(node.text or "" for node in root.iter(W + "t"))


def _load_xml(payload):
    text = payload.decode("utf-8")
    for prefix, uri in re.findall(r'xmlns:([A-Za-z0-9]+)="([^"]+)"', text):
        ET.register_namespace(prefix, uri)
    return ET.fromstring(payload)


def _word_app():
    try:
        import win32com.client
    except ImportError as exc:
        raise RuntimeError("Cần Microsoft Word để xuất PDF đúng form.") from exc
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
    except Exception as exc:
        raise RuntimeError("Cần Microsoft Word để xuất PDF đúng form.") from exc
    return word


def _quit_word(word, document):
    if document is not None:
        try:
            document.Saved = True
            document.Close(0)
        except Exception:
            pass
    if word is not None:
        try:
            word.Quit()
        except Exception:
            pass
    try:
        import gc
        import pythoncom
        gc.collect()
        pythoncom.CoFreeUnusedLibraries()
    except Exception:
        pass


def _word_cell_text(cell):
    return cell.Range.Text.replace("\x07", "").replace("\r", "").strip()


def _write_word_cell(cell, text):
    rng = cell.Range
    rng.MoveEnd(1, -1)
    rng.Text = "" if text is None else str(text)
    rng.Font.Color = 0


def _word_row_cells(row):
    cells = []
    count = row.Cells.Count
    for index in range(1, count + 1):
        cells.append(row.Cells(index))
    return cells


def _is_time_header(texts):
    words = [item.strip() for item in texts if item.strip()]
    return bool(words) and set(words) <= {"Date", "Time"} and "Date" in words and "Time" in words


def _word_value_cells(cells, texts):
    if len(cells) >= 5 and not texts[0].strip():
        return cells[1:5]
    if len(cells) >= 4:
        return cells[-4:]
    return []


def _write_word_from_to(cells, texts, from_date, to_date):
    for cell, raw in zip(cells, texts):
        lowered = raw.lower()
        if lowered.startswith("from"):
            _write_word_cell(cell, "From: " + from_date)
        elif lowered.startswith("to"):
            _write_word_cell(cell, "To: " + to_date)


def _write_word_break(cells, texts, break_time):
    target = None
    for cell, raw in zip(cells, texts):
        if cell is cells[0]:
            continue
        if re.search(r"\d{1,2}:\d{2}", raw):
            target = cell
            break
    if target is None and len(cells) >= 3:
        target = cells[2]
    elif target is None and len(cells) >= 2:
        target = cells[1]
    for cell in cells[1:]:
        _write_word_cell(cell, break_time if cell is target else "")


def _write_word_time_rows(slots, rows):
    if len(rows) > len(slots):
        raise RuntimeError("Form chỉ chứa 4 dòng giờ.")
    for index, cells in enumerate(slots):
        if len(cells) < 4:
            continue
        if index < len(rows):
            span = rows[index]
            texts = (
                span.start.strftime("%d/%m/%Y"),
                span.start.strftime("%H:%M"),
                span.end.strftime("%d/%m/%Y"),
                span.end.strftime("%H:%M"),
            )
        else:
            texts = ("", "", "", "")
        for cell, text in zip(cells, texts):
            _write_word_cell(cell, text)


def _drop_word_instructions(document):
    indexes = []
    total = document.Paragraphs.Count
    for index in range(1, total + 1):
        text = document.Paragraphs(index).Range.Text
        if "Please replace blue text" in text or "Please refer to the MTVN guideline" in text:
            indexes.append(index)
    for index in reversed(indexes):
        document.Paragraphs(index).Range.Delete()


def _fill_word_document(document, ot_file, person, reason, break_time):
    table = document.Tables(1)
    fields = {
        "request_by": person.get("request_by", ""),
        "position": person.get("position", ""),
        "department": person.get("department", ""),
        "manager": person.get("manager", ""),
        "request_date": ot_file.request_date,
        "reason": reason,
    }
    section = None
    slots = {"estimated": [], "actual": []}
    break_index = None

    def cells_of(index):
        return _word_row_cells(table.Rows(index))

    for row_index in range(1, table.Rows.Count + 1):
        try:
            cells = cells_of(row_index)
        except Exception:
            continue
        texts = [_word_cell_text(cell) for cell in cells]
        label = texts[0] if texts else ""
        key = _LABELS.get(label.lower())
        if key and len(cells) >= 2:
            _write_word_cell(cells[-1], fields[key])
            continue
        if label.lower().startswith("estimated overtime"):
            section = "estimated"
            _write_word_from_to(cells, texts, ot_file.from_date, ot_file.to_date)
            continue
        if label.lower().startswith("actual overtime"):
            section = "actual"
            _write_word_from_to(cells, texts, ot_file.from_date, ot_file.to_date)
            continue
        if label.lower().startswith("break time"):
            break_index = row_index
            continue
        if _is_time_header(texts):
            continue
        if section and label == "" and len(cells) >= 4:
            slots[section].append(row_index)
    if break_index is None or not slots["estimated"] or not slots["actual"]:
        raise RuntimeError("File mẫu không đúng OT Form.docx.")

    def value_cells(index):
        cells = cells_of(index)
        texts = [_word_cell_text(cell) for cell in cells]
        return _word_value_cells(cells, texts)

    _write_word_time_rows([value_cells(index) for index in slots["estimated"]], ot_file.rows)
    _write_word_time_rows([value_cells(index) for index in slots["actual"]], ot_file.rows)
    break_cells = cells_of(break_index)
    _write_word_break(break_cells, [_word_cell_text(cell) for cell in break_cells], break_time)
    _drop_word_instructions(document)


def fill_ot_form(template, dest, ot_file, person, reason, break_time, pdf_path=None):
    """Copy the template and write one OT file with Word. Does not touch the template."""
    template = Path(template)
    dest = Path(dest)
    issue = template_issue(template)
    if issue:
        raise RuntimeError(issue)
    if len(ot_file.rows) > MAX_TIME_ROWS:
        raise RuntimeError("Form chỉ chứa 4 dòng giờ.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(template, dest)
    word = None
    document = None
    try:
        word = _word_app()
        document = word.Documents.Open(
            FileName=str(dest),
            ConfirmConversions=False,
            ReadOnly=False,
            AddToRecentFiles=False,
        )
        _fill_word_document(document, ot_file, person, reason, break_time)
        document.Save()
        if pdf_path:
            Path(pdf_path).parent.mkdir(parents=True, exist_ok=True)
            document.ExportAsFixedFormat(
                OutputFileName=str(pdf_path),
                ExportFormat=17,
                OpenAfterExport=False,
            )
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError("Cần Microsoft Word để xuất PDF đúng form.") from exc
    finally:
        _quit_word(word, document)
        document = None
        word = None


def _delete_file(path):
    path = Path(path)
    for _attempt in range(12):
        try:
            if path.exists():
                path.unlink()
            return
        except PermissionError:
            _time.sleep(0.4)


def send_to_printer(path):
    """Hand the file to Windows and return at once. Do not open it in Word."""
    import ctypes
    from ctypes import wintypes

    class ShellExecuteInfo(ctypes.Structure):
        _fields_ = (
            ("cbSize", wintypes.DWORD),
            ("fMask", wintypes.ULONG),
            ("hwnd", wintypes.HWND),
            ("lpVerb", wintypes.LPCWSTR),
            ("lpFile", wintypes.LPCWSTR),
            ("lpParameters", wintypes.LPCWSTR),
            ("lpDirectory", wintypes.LPCWSTR),
            ("nShow", ctypes.c_int),
            ("hInstApp", wintypes.HINSTANCE),
            ("lpIDList", ctypes.c_void_p),
            ("lpClass", wintypes.LPCWSTR),
            ("hkeyClass", wintypes.HKEY),
            ("dwHotKey", wintypes.DWORD),
            ("hIcon", wintypes.HANDLE),
            ("hProcess", wintypes.HANDLE),
        )

    info = ShellExecuteInfo()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = 0x00100000  # SEE_MASK_ASYNCOK: do not wait for the print job
    info.lpVerb = "print"
    info.lpFile = str(path)
    info.nShow = 1
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    if not shell32.ShellExecuteExW(ctypes.byref(info)):
        raise OSError(ctypes.get_last_error())


def print_pdfs(paths):
    for path in paths:
        if not Path(path).is_file():
            raise RuntimeError("Không in được. File PDF vẫn còn.")
        try:
            send_to_printer(path)
        except OSError as exc:
            raise RuntimeError("Không in được. File PDF vẫn còn.") from exc


def export_ot_pdfs(template, output_dir, files, person, reason, break_time, on_overwrite, on_work=None):
    """Write one PDF per file. on_overwrite(path) returns True to replace an existing PDF.

    on_work(True/False) brackets each Word fill so the window can show a wait cursor.
    It is off while on_overwrite is asking the user.
    """
    blocked = export_block_message(files)
    if blocked:
        return {"ok": False, "message": blocked, "saved": []}
    issue = template_issue(template)
    if issue:
        return {"ok": False, "message": issue, "saved": []}
    folder = Path(output_dir)
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return {"ok": False, "message": "Không tạo được thư mục PDF (%s)." % exc, "saved": []}
    saved = []
    writing = False

    def set_writing(active):
        nonlocal writing
        if on_work is None or active == writing:
            return
        writing = active
        on_work(active)

    try:
        for item in files:
            if not item.rows:
                continue
            pdf_path = folder / item.pdf_name
            if pdf_path.exists():
                set_writing(False)
                if not on_overwrite(pdf_path):
                    continue
            handle, temporary_name = tempfile.mkstemp(suffix=".docx")
            os.close(handle)
            temporary = Path(temporary_name)
            set_writing(True)
            try:
                fill_ot_form(
                    template, temporary, item, person,
                    item.reason or reason,
                    item.break_time or break_time,
                    pdf_path=pdf_path,
                )
            except RuntimeError as exc:
                if pdf_path.exists() and pdf_path.stat().st_size == 0:
                    pdf_path.unlink()
                return {"ok": False, "message": str(exc), "saved": saved}
            finally:
                _delete_file(temporary)
            if not pdf_path.is_file() or pdf_path.stat().st_size == 0:
                if pdf_path.exists():
                    pdf_path.unlink()
                return {"ok": False, "message": "Cần Microsoft Word để xuất PDF đúng form.", "saved": saved}
            saved.append(pdf_path)
        return {"ok": True, "message": "", "saved": saved}
    finally:
        set_writing(False)


def filled_docx_copy(template, dest, ot_file, person, reason, break_time):
    """Fill a docx for tests. Leaves the template byte-for-byte."""
    before = Path(template).read_bytes()
    fill_ot_form(template, dest, ot_file, person, reason, break_time)
    if Path(template).read_bytes() != before:
        raise RuntimeError("Mẫu OT bị ghi đè.")
    return dest
