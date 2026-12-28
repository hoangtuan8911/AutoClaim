"""Claim logic for the AutoClaim window. Rules match AutoClaim_V10.py."""

import json
import os
import re
import shutil
import sys
import zipfile
from copy import deepcopy
from datetime import datetime
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

DEFAULT_OUTPUT = r"D:\Documents\Claim\Job\Claim_form"
DEFAULT_ALLOWANCE = "120000"
DEFAULT_OVERNIGHT = "160000"
CLAIM_SHEET = "MTVN-Period expenses"
STAFF_PREFIX = "Nhân viên/ Staff name:  "
ACCOUNT_PREFIX = "Số Tài khoản/Account Number: "
BANK_PREFIX = "Ngân hàng/Bank Name: "
BRANCH_PREFIX = "Chi nhánh/Branch: "
SETTING_KEYS = (
    "LOCATION", "SOURCE_DIR", "OUTPUT_DIR", "ALLOWANCE", "OVERNIGHT",
    "SETUP_DONE", "STAFF_NAME", "STAFF_NAME_VI", "STAFF_NAME_EN",
    "EMP_CODE", "ACCOUNT", "BANK", "BRANCH", "PDF_DATE_FORMAT",
    "OT_REQUEST_BY", "OT_POSITION", "OT_DEPARTMENT", "OT_MANAGER",
    "OT_OUTPUT_DIR", "OT_TEMPLATE", "OT_WINDOW_START", "OT_WINDOW_END",
    "OT_HOLIDAYS", "OT_MAKEUP_WORK",
)
DEFAULT_PDF_DATE_FORMAT = "dd/mm/yyyy"
PDF_DATE_FORMATS = (
    "dd/mm/yyyy",
    "mm/dd/yyyy",
    "yyyy/mm/dd",
    "dd-mm-yyyy",
    "mm-dd-yyyy",
    "yyyy-mm-dd",
    "dd.mm.yyyy",
    "mm.dd.yyyy",
    "yyyy.mm.dd",
    "dd-MMM-yyyy",
    "dd/MMM/yyyy",
    "dd MMM yyyy",
    "MMM-dd-yyyy",
    "MMM/dd/yyyy",
    "MMM dd, yyyy",
    "yyyy-MMM-dd",
    "dd-MMM-yy",
    "dd/mm/yy",
    "mm/dd/yy",
)
_EN_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
_DATE_TOKEN_RE = re.compile(r"yyyy|MMM|yy|dd|mm|.")

_XDR_NS = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
_A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
_CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
_EMBED = "{%s}embed" % _R_NS
_BLIP = "{%s}blip" % _A_NS

_INSTANCE_MUTEX = None


def runtime_dir():
    """Folder that holds the exe (or the .pyw when running from source)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def app_paths(app_dir):
    app_dir = Path(app_dir)
    return {
        "app_dir": app_dir,
        "template": app_dir / "Template_Claim.xlsx",
        "ot_template": app_dir / "OT Form.docx",
        "settings": app_dir / "settings.dat",
        "ot_history": app_dir / "ot_history.json",
        "claim_history": app_dir / "claim_history.json",
        "tracking": app_dir / "tracking.json",
        "guide": app_dir / "Huong_dan_AutoClaim.pdf",
        "icon": app_dir / "tkb.ico",
    }


def uninstaller_path(app_dir):
    """Inno Setup unins000.exe beside the installed exe. None when running from source."""
    folder = Path(app_dir)
    matches = sorted(folder.glob("unins*.exe"))
    return matches[0] if matches else None


def _read_settings_text(path):
    path = Path(path)
    if not path.exists():
        return ""
    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            content = path.read_text(encoding=enc)
        except (OSError, UnicodeError):
            continue
        if "LOCATION" in content or "SOURCE_DIR" in content or "=" in content:
            return content
    return ""


def _parse_settings_text(content):
    conf = {}
    order = []
    for line in content.splitlines():
        if "=" not in line:
            continue
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        if not key:
            continue
        if key not in conf:
            order.append(key)
        conf[key] = value.strip()
    return conf, order


def format_staff_name(vietnamese, english):
    """Template display: 'Nguyễn Văn A (Nguyen Van A)'."""
    vi = str(vietnamese or "").strip()
    en = str(english or "").strip()
    if vi and en:
        return "%s (%s)" % (vi, en)
    return vi or en


def split_staff_name(combined):
    """Split 'Việt (English)' back into two parts."""
    raw = str(combined or "").strip()
    match = re.fullmatch(r"(.*)\s+\(([^()]*)\)\s*", raw)
    if match:
        vi = match.group(1).strip()
        en = match.group(2).strip()
        if vi and en:
            return vi, en
    return raw, ""


def load_settings(path):
    conf, _order = _parse_settings_text(_read_settings_text(path))
    conf.setdefault("LOCATION", "")
    conf.setdefault("SOURCE_DIR", "")
    conf.setdefault("OUTPUT_DIR", "")
    conf.setdefault("ALLOWANCE", DEFAULT_ALLOWANCE)
    conf.setdefault("OVERNIGHT", DEFAULT_OVERNIGHT)
    conf.setdefault("SETUP_DONE", "")
    conf.setdefault("STAFF_NAME", "")
    conf.setdefault("STAFF_NAME_VI", "")
    conf.setdefault("STAFF_NAME_EN", "")
    if not str(conf.get("STAFF_NAME_VI") or "").strip() and str(conf.get("STAFF_NAME") or "").strip():
        vi, en = split_staff_name(conf.get("STAFF_NAME"))
        conf["STAFF_NAME_VI"] = vi
        conf["STAFF_NAME_EN"] = en
    conf.setdefault("EMP_CODE", "")
    conf.setdefault("ACCOUNT", "")
    conf.setdefault("BANK", "")
    conf.setdefault("BRANCH", "")
    conf.setdefault("PDF_DATE_FORMAT", DEFAULT_PDF_DATE_FORMAT)
    import ot_claim
    for key, value in ot_claim.SETTING_DEFAULTS.items():
        conf.setdefault(key, value)
    return conf


def save_settings(path, updates):
    """Write settings. LOCATION and SOURCE_DIR are never dropped."""
    path = Path(path)
    existing, order = _parse_settings_text(_read_settings_text(path))
    for key in SETTING_KEYS:
        if key in updates:
            existing[key] = "" if updates[key] is None else str(updates[key]).strip()
    existing.setdefault("LOCATION", "")
    existing.setdefault("SOURCE_DIR", "")
    existing.setdefault("OUTPUT_DIR", "")
    existing.setdefault("ALLOWANCE", DEFAULT_ALLOWANCE)
    existing.setdefault("OVERNIGHT", DEFAULT_OVERNIGHT)
    existing.setdefault("SETUP_DONE", "")
    import ot_claim
    for key, value in ot_claim.SETTING_DEFAULTS.items():
        existing.setdefault(key, value)
    seen = set()
    lines = []
    for key in list(order) + list(SETTING_KEYS):
        if key in seen or key not in existing:
            continue
        seen.add(key)
        lines.append("%s=%s" % (key, existing[key]))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return existing


def setup_complete(conf, template_path):
    """True when first-run (or forced re-setup) has been saved successfully."""
    conf = conf or {}
    if str(conf.get("SETUP_DONE", "")).strip() != "1":
        return False
    if not normalize_location(conf.get("LOCATION")):
        return False
    source = Path(str(conf.get("SOURCE_DIR") or "").strip())
    if not source.is_dir():
        return False
    if not str(conf.get("OUTPUT_DIR") or "").strip():
        return False
    return Path(template_path).is_file()


def personal_fields_complete(staff_vi, staff_en, emp_code, account, bank, branch):
    values = (staff_vi, staff_en, emp_code, account, bank, branch)
    return all(str(item or "").strip() for item in values)


def template_has_claim_sheet(path):
    path = Path(path) if path else Path()
    if not path.is_file() or path.suffix.lower() not in (".xlsx", ".xlsm"):
        return False
    try:
        from openpyxl import load_workbook
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            workbook = load_workbook(path, read_only=True, data_only=False)
        try:
            return CLAIM_SHEET in workbook.sheetnames
        finally:
            workbook.close()
    except Exception:
        return False


def copy_user_template(src, dest):
    src = Path(src)
    dest = Path(dest)
    if not template_has_claim_sheet(src):
        raise ValueError("File template không có sheet %s." % CLAIM_SHEET)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if src.resolve() != dest.resolve():
        shutil.copy2(src, dest)
    return dest


def apply_personal_fields(template_path, staff_name, emp_code, account, bank, branch):
    """Write personal header onto the claim sheet. Keeps the WMF logo."""
    path = Path(template_path)
    if not template_has_claim_sheet(path):
        raise ValueError("Không thấy template hợp lệ: %s" % path)
    drawings = _snapshot_template_drawings(path)
    from openpyxl import load_workbook
    import warnings
    code = str(emp_code or "").strip()
    code_value = int(code) if code.isdigit() else (code or None)
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=r".*wmf image format is not supported.*")
        warnings.filterwarnings("ignore", message=r".*will be removed because it cannot be read.*")
        workbook = load_workbook(path)
        sheet = workbook[CLAIM_SHEET]
        sheet.cell(row=4, column=1).value = STAFF_PREFIX + str(staff_name or "").strip()
        sheet.cell(row=4, column=4).value = code_value
        sheet.cell(row=6, column=1).value = ACCOUNT_PREFIX + str(account or "").strip()
        sheet.cell(row=7, column=1).value = BANK_PREFIX + str(bank or "").strip()
        sheet.cell(row=8, column=1).value = BRANCH_PREFIX + str(branch or "").strip()
        workbook.save(path)
    _restore_template_drawings(path, drawings)
    return path


def template_personal_fields(template_path):
    """Đọc tên / mã NV / STK / ngân hàng / chi nhánh có sẵn trong template, giống bản web."""
    from openpyxl import load_workbook
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        workbook = load_workbook(template_path, read_only=True, data_only=True)
    try:
        sheet = workbook[CLAIM_SHEET]
        cells = [sheet.cell(row=r, column=col).value for r, col in ((4, 1), (4, 4), (6, 1), (7, 1), (8, 1))]
    finally:
        workbook.close()

    def value(text):
        return re.sub(r"^[^:]*:", "", "" if text is None else str(text)).strip()

    vi, en = split_staff_name(value(cells[0]))
    return {
        "STAFF_NAME_VI": vi,
        "STAFF_NAME_EN": en,
        "EMP_CODE": "" if cells[1] is None else str(cells[1]).strip(),
        "ACCOUNT": value(cells[2]),
        "BANK": value(cells[3]),
        "BRANCH": value(cells[4]),
    }


def clear_personal_fields(template_path):
    """Blank person-specific header cells; keep labels, formulas, logo."""
    return apply_personal_fields(template_path, "", "", "", "", "")


def parse_allowance(text):
    """Positive whole number. 120000 and 120.000 (thousands dots) are valid."""
    raw = "" if text is None else str(text).strip().replace(" ", "")
    if re.fullmatch(r"\d+", raw or ""):
        number = int(raw)
        return number if number > 0 else None
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", raw or ""):
        number = int(re.sub(r"[.,]", "", raw))
        return number if number > 0 else None
    return None


_CURRENCY_RE = re.compile(r"(vnđ|vnd|đồng|đ|₫)", re.IGNORECASE)


def parse_pasted_money(text):
    """Money typed or pasted from an invoice. Returns (number, problem).

    Spaces and VND / đ / ₫ are ignored. 1-2 digits after the last dot or
    comma are decimals: all zeros are dropped (1.234.567,00), anything else
    is a problem. Groups of 3 digits are thousands. Empty gives (None, "").
    """
    raw = "" if text is None else str(text)
    raw = _CURRENCY_RE.sub("", raw)
    raw = re.sub(r"\s", "", raw)
    if not raw:
        return None, ""
    decimal = re.fullmatch(r"(.+)[.,](\d{1,2})", raw)
    if decimal:
        if decimal.group(2).strip("0"):
            return None, "có phần lẻ, sửa tay cho đúng số tiền"
        raw = decimal.group(1)
    if not re.fullmatch(r"\d+|\d{1,3}([.,]\d{3})+", raw):
        return None, "không phải số tiền"
    number = int(re.sub(r"[.,]", "", raw))
    if number <= 0:
        return None, "số tiền phải lớn hơn 0"
    return number, ""


def format_money(value):
    """Whole number as Vietnamese thousands: 1200000 -> 1.200.000."""
    if isinstance(value, int):
        digits = str(value) if value > 0 else ""
    else:
        digits = re.sub(r"\D", "", "" if value is None else str(value)).lstrip("0")
    if not digits:
        return ""
    parts = []
    while len(digits) > 3:
        parts.append(digits[-3:])
        digits = digits[:-3]
    parts.append(digits)
    return ".".join(reversed(parts))


def money_cursor_index(formatted, digits_before):
    """Caret after the given number of digits in a dotted money string."""
    if digits_before <= 0:
        return 0
    seen = 0
    for index, char in enumerate(formatted or ""):
        if char.isdigit():
            seen += 1
            if seen >= digits_before:
                return index + 1
    return len(formatted or "")


def format_money_edit(text, cursor_index=None):
    """Format while typing. Returns (formatted_text, new_cursor)."""
    text = "" if text is None else str(text)
    if cursor_index is None:
        cursor_index = len(text)
    cursor_index = max(0, min(int(cursor_index), len(text)))
    digits_before = len(re.sub(r"\D", "", text[:cursor_index]))
    formatted = format_money(text)
    return formatted, money_cursor_index(formatted, digits_before)


def parse_claim_date(text):
    raw = "" if text is None else str(text).strip()
    if not raw:
        return None
    try:
        return datetime.strptime(raw, "%d/%m/%Y")
    except ValueError:
        return None


def normalize_pdf_date_format(text):
    value = str(text or "").strip()
    if value in PDF_DATE_FORMATS:
        return value
    return DEFAULT_PDF_DATE_FORMAT


def english_month_number(text):
    key = str(text or "").strip().lower()[:3]
    return _EN_MONTHS.get(key)


def date_pattern_regex(pattern):
    parts = []
    for tok in _DATE_TOKEN_RE.findall(pattern):
        if tok == "yyyy":
            parts.append(r"(?P<yyyy>\d{4})")
        elif tok == "yy":
            parts.append(r"(?P<yy>\d{2})")
        elif tok == "MMM":
            parts.append(r"(?P<MMM>[A-Za-z]{3,9})")
        elif tok == "dd":
            parts.append(r"(?P<dd>\d{1,2})")
        elif tok == "mm":
            parts.append(r"(?P<mm>\d{1,2})")
        elif tok == " ":
            parts.append(r"\s+")
        elif tok == ",":
            parts.append(r",?\s*")
        else:
            parts.append(re.escape(tok))
    return re.compile("".join(parts), re.I)


def parse_pdf_service_date(text, pattern):
    """Parse a Service Date snippet with the configured PDF format. Returns datetime or None."""
    pattern = normalize_pdf_date_format(pattern)
    raw = str(text or "").strip()
    if not raw:
        return None
    match = date_pattern_regex(pattern).search(raw)
    if not match:
        return None
    try:
        parts = match.groupdict()
        if parts.get("yyyy"):
            year = int(parts["yyyy"])
        else:
            year = int(parts["yy"])
            year += 2000 if year < 100 else 0
        if parts.get("MMM"):
            month = english_month_number(parts["MMM"])
            if not month:
                return None
        else:
            month = int(parts["mm"])
        day = int(parts["dd"])
        return datetime(year, month, day)
    except (ValueError, KeyError, TypeError):
        return None


def service_date_snippet(text):
    match = re.search(r"Service Date\s*:\s*(.+)", text or "", re.I)
    if not match:
        return ""
    return " ".join(match.group(1).split())


def normalize_location(text):
    value = "" if text is None else str(text).strip().upper()
    return value if value in ("HCM", "HN") else ""


def _has_claim_summary(folder, tag):
    """Claim_Summary_<tag>.xlsx (bản .pyw) hoặc Claim_Summary_<tag>_<ngày>.xlsx (bản web)."""
    if (folder / ("Claim_Summary_%s.xlsx" % tag)).exists():
        return True
    return any(folder.glob("Claim_Summary_%s_*.xlsx" % tag))


def last_claim_date(output_root, tag):
    """Latest YYYYMMDD result folder for this tag, including the old layout."""
    output_root = Path(output_root)
    dates = []
    tag_dir = output_root / tag
    if tag_dir.exists():
        found_dirs = {found.parent for found in tag_dir.rglob("Claim_Summary_%s*.xlsx" % tag)}
        for folder in found_dirs:
            if not _has_claim_summary(folder, tag):
                continue
            folder_name = folder.name
            if folder_name.isdigit() and len(folder_name) == 8:
                try:
                    dates.append(datetime.strptime(folder_name, "%Y%m%d"))
                except ValueError:
                    continue
    if output_root.exists():
        for child in output_root.iterdir():
            if child.is_dir() and child.name.isdigit() and len(child.name) == 8:
                if _has_claim_summary(child, tag):
                    try:
                        dates.append(datetime.strptime(child.name, "%Y%m%d"))
                    except ValueError:
                        continue
    return max(dates) if dates else None


def newer_result_folders(output_root, tag, last_date):
    tag_dir = Path(output_root) / tag
    if not tag_dir.exists() or last_date is None:
        return []
    names = []
    for child in tag_dir.iterdir():
        if not (child.is_dir() and child.name.isdigit() and len(child.name) == 8):
            continue
        try:
            folder_date = datetime.strptime(child.name, "%Y%m%d")
        except ValueError:
            continue
        if folder_date > last_date:
            names.append(child.name)
    return sorted(names)


def backup_folder_name(folder_name, stamp, existing_names):
    """20261228 -> 20261228_backup202612281015 (thêm _2, _3 nếu trùng), giống bản web."""
    base = "%s_backup%s" % (folder_name, stamp)
    used = set(existing_names or [])
    if base not in used:
        return base
    index = 2
    while "%s_%s" % (base, index) in used:
        index += 1
    return "%s_%s" % (base, index)


def backup_result_folder(tag_dir, folder_name, now=None):
    """Đổi tên thư mục kết quả cũ thành bản backup (không xóa). Trả về tên mới."""
    tag_dir = Path(tag_dir)
    stamp = (now or datetime.now()).strftime("%Y%m%d%H%M")
    existing = [child.name for child in tag_dir.iterdir()] if tag_dir.exists() else []
    backup = backup_folder_name(folder_name, stamp, existing)
    (tag_dir / folder_name).rename(tag_dir / backup)
    return backup


def backup_result_folders(output_root, tag, folder_names, now=None):
    tag_dir = Path(output_root) / tag
    return [backup_result_folder(tag_dir, name, now) for name in folder_names]


def modes_for_scope(scope, location):
    scope = str(scope or "3").strip() or "3"
    if scope not in ("1", "2", "3"):
        scope = "3"
    modes = {}
    if scope == "1":
        modes[location] = {"is_main_target": True}
    elif scope == "2":
        modes["TINH"] = {"is_main_target": False}
    else:
        modes[location] = {"is_main_target": True}
        modes["TINH"] = {"is_main_target": False}
    return scope, modes


def field_problems(location, source, output, allowance_text, scope, city_date, province_date, overnight_text=None):
    """Keys of values the window should paint red. Export should stop if this is non-empty,
    except a missing output folder, which export may create."""
    problems = set()
    if not normalize_location(location):
        problems.add("location")
    source_path = Path(source.strip()) if source and str(source).strip() else None
    if source_path is None or not source_path.is_dir():
        problems.add("source")
    output_path = Path(output.strip()) if output and str(output).strip() else None
    if output_path is None or not output_path.is_dir():
        problems.add("output")
    if parse_allowance(allowance_text) is None:
        problems.add("allowance")
    if overnight_text is not None and parse_allowance(overnight_text) is None:
        problems.add("overnight")
    scope = str(scope or "3")
    if scope in ("1", "3") and parse_claim_date(city_date) is None:
        problems.add("city_date")
    if scope in ("2", "3") and parse_claim_date(province_date) is None:
        problems.add("province_date")
    return problems


def make_skip(date, short, details, log=None):
    date = str(date or "").strip()
    short = str(short or "").strip()
    details = [str(line) for line in (details or []) if str(line).strip()]
    if log is None:
        log = "%s - %s" % (date, short) if date else short
    return {"date": date, "short": short, "details": details, "log": log}


def pdf_company_from_lines(lines):
    for line in lines or []:
        if "Company:" in line or "Company :" in line:
            name = line.split(":", 1)[1].strip()
            return name or "N/A"
    return "N/A"


def display_date_from_snippet(snippet):
    raw = str(snippet or "").strip()
    match = re.search(
        r"\d{1,2}[./-]\d{1,2}[./-]\d{2,4}"
        r"|\d{1,2}[./-][A-Za-z]{3}[./-]\d{2,4}"
        r"|[A-Za-z]{3}\s+\d{1,2},?\s+\d{4}",
        raw,
    )
    return match.group(0) if match else ""


def extract_pdf_data(pdf_path, config_location, date_format=None):
    """Returns (data, skip). data is (service_date, company, is_main, state) or None."""
    date_format = normalize_pdf_date_format(date_format)
    service_date, company, is_main, state_val = None, "N/A", False, ""
    try:
        import pdfplumber
    except ImportError:
        raise RuntimeError("Thiếu thư viện. Hãy chạy: py -m pip install pdfplumber PyPDF2 openpyxl")
    try:
        with pdfplumber.open(pdf_path) as pdf:
            first_page = pdf.pages[0]
            raw_text = first_page.extract_text() or ""
            lines = raw_text.split("\n")
            clean_oneline = " ".join(raw_text.split())
            company = pdf_company_from_lines(lines)
            if "METTLER TOLEDO" not in clean_oneline:
                return None, make_skip(
                    "",
                    "Không phải CSA",
                    ["bỏ qua: %s" % (company if company != "N/A" else pdf_path.name)],
                    "Bỏ qua %s: không phải report Mettler Toledo." % pdf_path.name,
                )
            snippet = service_date_snippet(clean_oneline)
            parsed = parse_pdf_service_date(snippet, date_format) if snippet else None
            if parsed is None:
                shown = (snippet[:80] + "…") if len(snippet) > 80 else snippet
                return None, make_skip(
                    display_date_from_snippet(snippet),
                    "Sai format",
                    [
                        "bỏ qua: %s" % (company if company != "N/A" else pdf_path.name),
                        "sai format: %s" % (shown or "(không thấy Service Date)"),
                    ],
                    "Bỏ qua %s: sai format theo định dạng %s." % (pdf_path.name, date_format),
                )
            service_date = parsed.strftime("%d/%m/%Y")
            state_match = re.search(r"State/Province\s*[:]\s*(.*?)(?=\s{2,}|\n|$)", raw_text)
            if state_match:
                temp_state = state_match.group(1).strip()
                pos = temp_state.upper().find("PHONE")
                state_val = temp_state[:pos].strip() if pos != -1 else temp_state
                state_val = re.sub(r"[:\-_.\s\t]+$", "", state_val).strip()
            if config_location == "HCM":
                if "Ho Chi Minh City" in state_val:
                    is_main = True
            elif config_location == "HN":
                if "Ha Noi" in state_val:
                    is_main = True
    except RuntimeError:
        raise
    except Exception as exc:
        return None, make_skip(
            "",
            "Không đọc được",
            ["bỏ qua: %s" % pdf_path.name],
            "Bỏ qua %s: không đọc được PDF (%s)." % (pdf_path.name, exc),
        )
    return (service_date, company, is_main, state_val), None


def list_candidate_pdfs(source_dir):
    source_dir = Path(source_dir)
    files = [
        path for path in source_dir.rglob("*.pdf")
        if not path.name.startswith("VT") and "coverpage" not in path.name.lower()
    ]
    return sorted(files, key=lambda path: path.stat().st_ctime)


def collect_rows(pdf_files, location, modes, date_format=None):
    """modes values need is_main_target and last_date (datetime)."""
    date_format = normalize_pdf_date_format(date_format)
    final_storage = {tag: {} for tag in modes}
    logs = []
    skips = []
    for pdf_path in pdf_files:
        parsed, skip = extract_pdf_data(pdf_path, location, date_format)
        if skip:
            logs.append(skip["log"])
            skips.append(skip)
            continue
        service_date, company, is_main, state_val = parsed
        created = datetime.fromtimestamp(pdf_path.stat().st_ctime).date()
        item = {
            "path": pdf_path,
            "date": service_date,
            "company": company,
            "is_main": is_main,
            "state": state_val,
        }
        for tag, meta in modes.items():
            if is_main != meta["is_main_target"]:
                continue
            last_day = meta["last_date"].date()
            if created <= last_day:
                continue
            try:
                service_day = datetime.strptime(service_date, "%d/%m/%Y").date()
            except ValueError:
                service_day = None
            if service_day is None or service_day <= last_day:
                skip = make_skip(
                    service_date,
                    "Ngày cũ",
                    [
                        "bỏ qua: %s" % (company if company != "N/A" else pdf_path.name),
                        "ngày cũ: %s" % (service_date or "(không đọc được)"),
                        "ngày claim cuối: %s" % last_day.strftime("%d/%m/%Y"),
                    ],
                    "Bỏ qua %s: ngày cũ %s, không sau ngày claim cuối %s."
                    % (pdf_path.name, service_date or "?", last_day.strftime("%d/%m/%Y")),
                )
                logs.append(skip["log"])
                skips.append(skip)
                continue
            if service_date in final_storage[tag]:
                kept = final_storage[tag][service_date]
                if not is_main:
                    dropped, taken = kept, item
                    final_storage[tag][service_date] = item
                else:
                    dropped, taken = item, kept
                skip = make_skip(
                    service_date,
                    "Trùng ngày",
                    [
                        "bỏ qua: %s" % (dropped.get("company") or dropped["path"].name),
                        "lấy: %s" % (taken.get("company") or taken["path"].name),
                    ],
                    "Bỏ qua %s: trùng ngày %s. Ưu tiên lấy CSA của tỉnh (%s)."
                    % (dropped["path"].name, service_date, taken["path"].name),
                )
                logs.append(skip["log"])
                skips.append(skip)
            else:
                final_storage[tag][service_date] = item
                logs.append("Khớp [%s]: %s - %s" % (tag, service_date, company))
    return final_storage, logs, skips


def preview_groups(source, location, modes, date_format=None):
    """Scan PDFs and return the rows that would be exported. Writes nothing."""
    files = list_candidate_pdfs(source)
    grouped, logs, skips = collect_rows(files, location, modes, date_format)
    groups = {}
    for tag, meta in modes.items():
        groups[tag] = {
            "rows": list(grouped.get(tag, {}).values()),
            "is_tinh": not meta["is_main_target"],
        }
    return groups, logs, skips


def template_entry_columns(template_path):
    """Date, description, and the cost columns on header row 10, before Total.

    Labels are the cell text. Nothing is renamed.
    """
    from openpyxl import load_workbook
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        workbook = load_workbook(template_path, read_only=True, data_only=True)
    try:
        sheet = workbook["MTVN-Period expenses"]
        headers = {}
        for col in range(1, 16):
            value = sheet.cell(row=10, column=col).value
            headers[col] = "" if value is None else " ".join(str(value).split())
    finally:
        workbook.close()
    total_col = 10
    for col, label in headers.items():
        if label.lower().startswith("total"):
            total_col = col
            break
    amounts = []
    for col in range(4, total_col):
        label = headers.get(col, "")
        if label:
            amounts.append({"column": col, "label": label})
    return {
        "date": headers.get(1, ""),
        "description": headers.get(2, ""),
        "amounts": amounts,
    }


CLAIM_HISTORY_LIMIT = 10


def claim_history_label(rows, manual):
    dates = []
    for row in list(rows or []) + list(manual or []):
        text = str(row.get("date") or "").strip()
        parsed = None
        try:
            parsed = datetime.strptime(text, "%d/%m/%Y")
        except ValueError:
            parsed = None
        if parsed is not None and parsed not in dates:
            dates.append(parsed)
    dates.sort()
    count = len(list(rows or [])) + len(list(manual or []))
    if not dates:
        return "Claim · %d dòng" % count
    span = dates[0].strftime("%d/%m/%Y")
    if len(dates) > 1:
        span = "%s – %s" % (span, dates[-1].strftime("%d/%m/%Y"))
    return "%s · %d dòng" % (span, count)


def load_claim_history(path):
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
        if not isinstance(item, dict):
            continue
        rows = item.get("rows")
        manual = item.get("manual")
        if not isinstance(rows, list):
            rows = []
        if not isinstance(manual, list):
            manual = []
        if not rows and not manual:
            continue
        found.append(item)
    return found[:CLAIM_HISTORY_LIMIT]


def remember_claim_export(path, payload, saved_at):
    """Keep the newest claim exports. Older than the limit are dropped."""
    path = Path(path)
    rows = list(payload.get("rows") or [])
    manual = list(payload.get("manual") or [])
    entry = {
        "saved_at": saved_at,
        "label": claim_history_label(rows, manual),
        "scope": payload.get("scope") or "",
        "city_date": payload.get("city_date") or "",
        "province_date": payload.get("province_date") or "",
        "location": payload.get("location") or "",
        "rows": rows,
        "manual": manual,
        "attachments": list(payload.get("attachments") or []),
    }
    items = [entry] + load_claim_history(path)
    items = items[:CLAIM_HISTORY_LIMIT]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"items": items}, ensure_ascii=False, indent=2), encoding="utf-8")
    return items


def rows_for_export(groups, manual_rows):
    """Append typed rows onto the preview groups. Writes nothing."""
    merged = {}
    for tag, meta in groups.items():
        merged[tag] = {
            "rows": list(meta["rows"]),
            "is_tinh": meta["is_tinh"],
        }
    for manual in manual_rows:
        tag = manual["tag"]
        if tag not in merged:
            merged[tag] = {"rows": [], "is_tinh": tag == "TINH"}
        merged[tag]["rows"].append(manual)
    return merged


def _xml_bytes(elem, default_ns=None):
    saved = dict(ET._namespace_map)
    try:
        ET.register_namespace("xdr", _XDR_NS)
        ET.register_namespace("a", _A_NS)
        ET.register_namespace("r", _R_NS)
        ET.register_namespace("a14", "http://schemas.microsoft.com/office/drawing/2010/main")
        ET.register_namespace("a16", "http://schemas.microsoft.com/office/drawing/2014/main")
        if default_ns:
            ET.register_namespace("", default_ns)
        return ET.tostring(elem, encoding="utf-8", xml_declaration=True)
    finally:
        ET._namespace_map.clear()
        ET._namespace_map.update(saved)


def _zip_update(path, updates):
    buf = BytesIO()
    with zipfile.ZipFile(path, "r") as zin, zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        seen = set()
        for item in zin.infolist():
            seen.add(item.filename)
            if updates.get(item.filename, True) is None:
                continue
            data = updates[item.filename] if item.filename in updates else zin.read(item.filename)
            zout.writestr(item.filename, data)
        for name, data in updates.items():
            if data is not None and name not in seen:
                zout.writestr(name, data)
    Path(path).write_bytes(buf.getvalue())


_DRAWING_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing"


def _snapshot_template_drawings(xlsx_path):
    """Keep the template's pictures so they can be put back after openpyxl saves.

    openpyxl drops WMF logos (and, without Pillow, every picture) and does not
    write the drawing part back.
    """
    with zipfile.ZipFile(xlsx_path) as zipped:
        parts = {}
        sheet_links = []
        for name in zipped.namelist():
            if name.startswith("xl/media/") or name.startswith("xl/drawings/drawing") or (
                name.startswith("xl/drawings/_rels/drawing") and name.endswith(".rels")
            ):
                parts[name] = zipped.read(name)
            if name.startswith("xl/worksheets/_rels/") and name.endswith(".rels"):
                rels = ET.fromstring(zipped.read(name))
                links = []
                for rel in rels:
                    if rel.attrib.get("Type") == _DRAWING_REL_TYPE:
                        links.append((
                            rel.attrib.get("Id"),
                            rel.attrib.get("Type"),
                            rel.attrib.get("Target"),
                        ))
                if links:
                    sheet_links.append((name, links))
        content_types = zipped.read("[Content_Types].xml")
    return {"parts": parts, "sheet_links": sheet_links, "content_types": content_types}


def _restore_template_drawings(xlsx_path, snapshot):
    if not snapshot or not snapshot.get("parts"):
        return
    with zipfile.ZipFile(xlsx_path) as zipped:
        present = set(zipped.namelist())
        updates = dict(snapshot["parts"])
        for rels_name, links in snapshot["sheet_links"]:
            if rels_name not in present:
                continue
            rels = ET.fromstring(zipped.read(rels_name))
            existing = [rel.attrib.get("Target", "").replace("\\", "/") for rel in rels]
            used = {rel.attrib.get("Id") for rel in rels}
            for rel_id, rel_type, target in links:
                filename = target.replace("\\", "/").split("/")[-1]
                if any(item.endswith("/" + filename) or item.endswith(filename) for item in existing):
                    continue
                new_id = rel_id if rel_id and rel_id not in used else None
                number = 1
                while new_id is None or new_id in used:
                    new_id = "rId%d" % number
                    number += 1
                added = ET.SubElement(rels, "{%s}Relationship" % _PKG_NS)
                added.set("Id", new_id)
                added.set("Type", rel_type)
                added.set("Target", target)
                used.add(new_id)
            updates[rels_name] = _xml_bytes(rels, _PKG_NS)
        content_types = ET.fromstring(zipped.read("[Content_Types].xml"))
        original_types = ET.fromstring(snapshot["content_types"])
        have_ext = {el.attrib.get("Extension") for el in content_types}
        have_part = {el.attrib.get("PartName") for el in content_types}
        for el in list(original_types):
            kind = el.tag.split("}")[-1]
            if kind == "Default" and el.attrib.get("Extension") not in have_ext:
                node = ET.Element("{%s}Default" % _CT_NS)
                node.attrib.update(el.attrib)
                content_types.insert(0, node)
                have_ext.add(el.attrib.get("Extension"))
            elif kind == "Override" and el.attrib.get("PartName") not in have_part:
                part = el.attrib.get("PartName", "")
                if "/drawings/drawing" in part:
                    node = ET.Element("{%s}Override" % _CT_NS)
                    node.attrib.update(el.attrib)
                    content_types.append(node)
                    have_part.add(part)
        updates["[Content_Types].xml"] = _xml_bytes(content_types, _CT_NS)
    _zip_update(xlsx_path, updates)


def save_summary_workbook(template, dest, rows, is_tinh, allowance):
    """Copy the template, fill rows, and put the WMF logo back. Dates are written as given."""
    template = Path(template)
    dest = Path(dest)
    if not template.exists():
        raise FileNotFoundError("Không thấy template: %s" % template)
    shutil.copy(template, dest)
    drawings = _snapshot_template_drawings(dest)
    from openpyxl import load_workbook
    import warnings
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=r".*wmf image format is not supported.*")
        warnings.filterwarnings("ignore", message=r".*will be removed because it cannot be read.*")
        workbook = load_workbook(dest)
        sheet = workbook["MTVN-Period expenses"]
        scanned = [item for item in rows if not item.get("manual")]
        extras = [item for item in rows if item.get("manual")]
        sorted_rows = sorted(
            scanned,
            key=lambda item: datetime.strptime(item["date"], "%d/%m/%Y"),
        ) + extras
        for index, item in enumerate(sorted_rows):
            row = 13 + index
            sheet.cell(row=row, column=1).value = item["date"]
            if item.get("manual"):
                sheet.cell(row=row, column=2).value = item.get("description") or ""
                invoice = str(item.get("invoice") or "").strip()
                if invoice:
                    sheet.cell(row=row, column=3).value = invoice
                for column, number in item.get("amounts", {}).items():
                    sheet.cell(row=row, column=int(column)).value = number
            else:
                if is_tinh:
                    sheet.cell(row=row, column=2).value = "%s - %s" % (item["company"], item["state"])
                else:
                    sheet.cell(row=row, column=2).value = item["company"]
                if item["company"] != "N/A":
                    row_allowance = item.get("allowance", allowance)
                    sheet.cell(row=row, column=4).value = row_allowance
        workbook.save(dest)
    _restore_template_drawings(dest, drawings)
    return dest


ATTACHMENT_EXTS = {".pdf", ".jpg", ".jpeg", ".png"}
_A4_DPI = 150
_A4_PX = (1240, 1754)
_A4_MARGIN_PX = 59


def attachment_kind(path):
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        return "pdf"
    if ext in {".jpg", ".jpeg", ".png"}:
        return "image"
    return None


def image_to_a4_pdf_bytes(image_path):
    """Fit image on A4 with a small margin. Apply EXIF orientation. Return PDF bytes."""
    from PIL import Image, ImageOps

    img = Image.open(image_path)
    img = ImageOps.exif_transpose(img)
    if img.mode == "P":
        img = img.convert("RGBA")
    if img.mode == "RGBA":
        canvas_src = Image.new("RGB", img.size, (255, 255, 255))
        canvas_src.paste(img, mask=img.split()[-1])
        img = canvas_src
    elif img.mode != "RGB":
        img = img.convert("RGB")
    canvas = Image.new("RGB", _A4_PX, (255, 255, 255))
    inner = (_A4_PX[0] - 2 * _A4_MARGIN_PX, _A4_PX[1] - 2 * _A4_MARGIN_PX)
    fitted = img.copy()
    fitted.thumbnail(inner, Image.Resampling.LANCZOS)
    x = (_A4_PX[0] - fitted.width) // 2
    y = (_A4_PX[1] - fitted.height) // 2
    canvas.paste(fitted, (x, y))
    buf = BytesIO()
    canvas.save(buf, format="PDF", resolution=_A4_DPI)
    buf.seek(0)
    return buf


def _append_pdf_file(writer, path, logs, all_pages):
    from PyPDF2 import PdfReader

    reader = PdfReader(str(path))
    if getattr(reader, "is_encrypted", False):
        try:
            if reader.decrypt("") == 0:
                logs.append("PDF đính kèm bị khóa: %s" % path.name)
                return 0
        except Exception:
            logs.append("PDF đính kèm bị khóa: %s" % path.name)
            return 0
    if not reader.pages:
        logs.append("PDF không có trang: %s" % path.name)
        return 0
    pages = reader.pages if all_pages else reader.pages[:1]
    count = 0
    for page in pages:
        writer.add_page(page)
        count += 1
    return count


def append_attachment_pages(writer, path, logs):
    """Append a PDF (all pages) or an image as one A4 page. Returns page count added."""
    path = Path(path)
    if not path.exists():
        logs.append("Không thấy file đính kèm: %s" % path.name)
        return 0
    kind = attachment_kind(path)
    try:
        if kind == "pdf":
            return _append_pdf_file(writer, path, logs, all_pages=True)
        if kind == "image":
            from PyPDF2 import PdfReader

            pdf_buf = image_to_a4_pdf_bytes(path)
            reader = PdfReader(pdf_buf)
            writer.add_page(reader.pages[0])
            return 1
        logs.append("Bỏ file không hỗ trợ: %s" % path.name)
        return 0
    except Exception as exc:
        logs.append("Không đọc được đính kèm %s: %s" % (path.name, exc))
        return 0


def write_group_pdf(rows, pdf_path, attachments=None, logs=None):
    try:
        from PyPDF2 import PdfWriter
    except ImportError:
        raise RuntimeError("Thiếu thư viện. Hãy chạy: py -m pip install pdfplumber PyPDF2 openpyxl")
    logs = logs if logs is not None else []
    attachments = list(attachments or [])
    writer = PdfWriter()
    if rows:
        sorted_rows = sorted(rows, key=lambda item: datetime.strptime(item["date"], "%d/%m/%Y"))
        for item in sorted_rows:
            try:
                _append_pdf_file(writer, Path(item["path"]), logs, all_pages=False)
            except Exception as exc:
                logs.append("Không đọc PDF dịch vụ %s: %s" % (Path(item["path"]).name, exc))
    attached = 0
    for item in attachments:
        attached += append_attachment_pages(writer, item.get("path"), logs)
    if len(writer.pages) == 0:
        return None
    with open(pdf_path, "wb") as handle:
        writer.write(handle)
    if attached:
        logs.append("Đã nối %s trang đính kèm vào %s." % (attached, Path(pdf_path).name))
    return pdf_path


def export_groups(template, output_root, groups, allowance, attachments=None):
    """groups: tag -> {rows, is_tinh}. Returns a list of result dicts and log lines."""
    output_root = Path(output_root)
    output_root.mkdir(parents=True, exist_ok=True)
    today = datetime.now().strftime("%Y%m%d")
    logs = []
    results = []
    attach_by_tag = {}
    for item in attachments or []:
        tag = item.get("tag")
        if tag:
            attach_by_tag.setdefault(tag, []).append(item)
    for tag, meta in groups.items():
        rows = list(meta["rows"])
        if not rows:
            logs.append("[%s]: không có dữ liệu mới, bỏ qua." % tag)
            continue
        out_dir = output_root / tag / today
        if out_dir.exists():
            try:
                backup = backup_result_folder(out_dir.parent, today)
            except OSError:
                logs.append("Chưa đổi tên được thư mục cũ (file đang mở?): %s. Không ghi đè." % out_dir)
                continue
            logs.append("Đã đổi tên thư mục cũ [%s] %s thành %s." % (tag, today, backup))
        out_dir.mkdir(parents=True, exist_ok=True)
        excel_path = out_dir / ("Claim_Summary_%s.xlsx" % tag)
        pdf_path = out_dir / ("Report_%s.pdf" % tag)
        save_summary_workbook(template, excel_path, rows, meta["is_tinh"], allowance)
        pdf_rows = [row for row in rows if row.get("path")]
        tag_atts = attach_by_tag.get(tag, [])
        written_pdf = None
        if pdf_rows or tag_atts:
            written_pdf = write_group_pdf(pdf_rows, pdf_path, tag_atts, logs)
            if written_pdf is None:
                logs.append("[%s]: không tạo được PDF report." % tag)
        else:
            logs.append("[%s]: không có PDF để gộp, chỉ ghi Excel." % tag)
        logs.append("Đã lưu [%s]: %s dòng -> %s" % (tag, len(rows), out_dir))
        results.append({
            "tag": tag,
            "folder": out_dir,
            "excel": excel_path,
            "pdf": written_pdf,
            "count": len(rows),
        })
    return results, logs


def open_in_shell(path, print_file=False):
    """Open or print a path. Printing is Windows-only. Returns an error string or None."""
    path = str(path)
    if print_file:
        if not sys.platform.startswith("win"):
            return "In file chỉ chạy trên Windows."
        os.startfile(path, "print")
        return None
    if sys.platform.startswith("win"):
        os.startfile(path)
        return None
    if sys.platform == "darwin":
        opener = ["open", path]
    else:
        opener = ["xdg-open", path]
    import subprocess
    subprocess.Popen(opener)
    return None


def ensure_single_instance():
    """Windows mutex. Fail-open when the check cannot run."""
    global _INSTANCE_MUTEX
    try:
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.SetLastError(0)
        handle = kernel32.CreateMutexW(None, False, "AutoClaim_NickLai_SingleInstance")
        if not handle:
            return True
        if ctypes.get_last_error() == 183:
            kernel32.CloseHandle(handle)
            return False
        _INSTANCE_MUTEX = handle
        return True
    except Exception:
        return True

# ---------------------------------------------------------------------------
# Theo dõi khoản chờ nhận (port từ web/js/track-logic.js). Lưu tracking.json cạnh app.
# ---------------------------------------------------------------------------

TRACK_REASONS = ("Công ty chưa duyệt", "Thiếu chứng từ", "Chuyển thiếu", "Khác")


def parse_track_date(text):
    raw = "" if text is None else str(text).strip()
    if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", raw):
        return None
    try:
        return datetime.strptime(raw, "%d/%m/%Y")
    except ValueError:
        return None


def expected_date_issue(text):
    return "" if parse_track_date(text) else "Nhập ngày dự kiến nhận dd/mm/yyyy."


def _round_hours(value):
    return round(value * 100) / 100


def _break_hours(text):
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", str(text or "").strip())
    return int(match.group(1)) + int(match.group(2)) / 60 if match else 0


def job_due_amount(rows, allowance):
    total = 0
    for row in rows or []:
        if row.get("manual"):
            total += sum(int(value or 0) for value in (row.get("amounts") or {}).values())
        elif row.get("company") != "N/A":
            value = row.get("allowance")
            total += int(allowance or 0) if value is None else int(value or 0)
    return total


def ot_file_hours(spans, break_time):
    """spans: các đoạn có .start/.end (datetime). Trừ giờ nghỉ, không âm."""
    raw = sum((span.end - span.start).total_seconds() / 3600 for span in spans or [])
    return _round_hours(max(0, raw - _break_hours(break_time)))


def make_job_item(label, due_amount, expected_date, exported_at):
    return {
        "id": "job-" + exported_at, "kind": "job", "exported_at": exported_at,
        "label": label or "Job", "due_amount": int(due_amount or 0),
        "expected_date": expected_date, "receipts": [], "reason": "", "reason_note": "",
        "wait_more": True, "status": "open",
    }


def make_ot_item(lines, expected_date, exported_at, label):
    return {
        "id": "ot-" + exported_at, "kind": "ot", "exported_at": exported_at,
        "label": label or "OT", "expected_date": expected_date,
        "lines": [{
            "request_date": line.get("request_date") or "",
            "description": line.get("description") or "",
            "hours": float(line.get("hours") or 0),
            "received": False,
        } for line in lines or []],
        "receipts": [], "reason": "", "reason_note": "", "wait_more": True, "status": "open",
    }


def job_received(item):
    return sum(int(receipt.get("amount") or 0) for receipt in item.get("receipts") or [])


def job_waiting(item):
    if not item or item.get("status") != "open":
        return 0
    return max(0, int(item.get("due_amount") or 0) - job_received(item))


def ot_due_hours(item):
    return _round_hours(sum(float(line.get("hours") or 0) for line in item.get("lines") or []))


def ot_received_hours(item):
    return _round_hours(sum(float(line.get("hours") or 0) for line in item.get("lines") or [] if line.get("received")))


def ot_waiting_hours(item):
    if not item or item.get("status") != "open":
        return 0
    return _round_hours(sum(float(line.get("hours") or 0) for line in item.get("lines") or [] if not line.get("received")))


def item_waiting(item):
    return ot_waiting_hours(item) if item.get("kind") == "ot" else job_waiting(item)


def needs_more(item):
    return bool(item and item.get("status") == "open" and item_waiting(item) > 0)


def is_overdue(item, today):
    if not needs_more(item):
        return False
    expected = parse_track_date(item.get("expected_date"))
    return bool(expected) and today.date() > expected.date()


def waiting_totals(items):
    job = sum(job_waiting(item) for item in items or [] if item.get("kind") != "ot")
    ot_hours = sum(ot_waiting_hours(item) for item in items or [] if item.get("kind") == "ot")
    return {"job": job, "ot": _round_hours(ot_hours)}


def view_items(items, view, today):
    items = list(items or [])
    if view == "overdue":
        return [item for item in items if is_overdue(item, today)]
    if view == "received":
        return [item for item in items
                if (ot_received_hours(item) if item.get("kind") == "ot" else job_received(item)) > 0]
    return [item for item in items if needs_more(item)]


def track_status_text(item, today):
    if item.get("status") == "paid":
        return "Đã nhận đủ"
    if item.get("status") == "closed":
        return "Đã đóng"
    return "Quá hạn" if is_overdue(item, today) else "Chờ nhận"


def close_note(item):
    if item and item.get("status") == "closed":
        return ""
    return "Cần chờ thu thêm" if needs_more(item) else "Không cần chờ thu thêm"


def _incomplete_issue(reason, expected_date, wait_more):
    if reason not in TRACK_REASONS:
        return "Chọn lý do."
    if wait_more is not True and wait_more is not False:
        return "Chọn chờ nhận thêm Có hoặc Không."
    return expected_date_issue(expected_date) if wait_more else ""


def _finish_receipt(item, next_item, receipt, done):
    if done:
        next_item.update(status="paid", wait_more=False, reason="")
        return {"ok": True, "item": next_item}
    issue = _incomplete_issue(receipt.get("reason"), receipt.get("expected_date"), receipt.get("wait_more"))
    if issue:
        return {"ok": False, "message": issue, "item": item}
    next_item["reason"] = receipt["reason"]
    next_item["reason_note"] = str(receipt.get("reason_note") or "") if receipt["reason"] == "Khác" else ""
    if receipt["wait_more"]:
        next_item["expected_date"] = receipt["expected_date"]
    next_item["wait_more"] = receipt["wait_more"]
    next_item["status"] = "open" if receipt["wait_more"] else "closed"
    return {"ok": True, "item": next_item}


def apply_job_receipt(item, receipt):
    """receipt: at, amount, và khi nhận thiếu: reason, reason_note, expected_date, wait_more."""
    amount = int(receipt.get("amount") or 0)
    if amount <= 0:
        return {"ok": False, "message": "Số tiền đợt nhận phải lớn hơn 0.", "item": item}
    next_item = json.loads(json.dumps(item))
    next_item["receipts"] = list(next_item.get("receipts") or []) + [{"at": receipt.get("at"), "amount": amount}]
    return _finish_receipt(item, next_item, receipt, job_received(next_item) >= int(next_item.get("due_amount") or 0))


def apply_ot_receipt(item, receipt):
    next_item = json.loads(json.dumps(item))
    lines = next_item.get("lines") or []
    indexes = sorted({index for index in receipt.get("line_indexes") or []
                      if 0 <= index < len(lines) and not lines[index].get("received")})
    if not indexes:
        return {"ok": False, "message": "Chọn ít nhất một dòng chưa nhận.", "item": item}
    for index in indexes:
        lines[index]["received"] = True
    next_item["receipts"] = list(next_item.get("receipts") or []) + [{"at": receipt.get("at"), "line_indexes": indexes}]
    return _finish_receipt(item, next_item, receipt, all(line.get("received") for line in lines))


def load_tracking(path):
    path = Path(path)
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return []
    items = data.get("items") if isinstance(data, dict) else None
    return [item for item in items or [] if isinstance(item, dict) and item.get("id")]


def save_tracking(path, items):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"items": list(items)}, ensure_ascii=False, indent=2), encoding="utf-8")
