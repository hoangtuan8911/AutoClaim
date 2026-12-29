"""AutoClaim window. Run this file. Logic lives in autoclaim_core.py beside it."""

import calendar
import ctypes
import re
import sys
import threading
import traceback
from ctypes import wintypes
from datetime import datetime, timedelta
from pathlib import Path

if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
else:
    APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import autoclaim_core as core
import ot_claim as ot

import tkinter as tk
from tkinter import filedialog, scrolledtext, ttk

BG = "#EBEDF4"
HEADER_BG = "#2C3E50"
CARD = "#DCE4F7"
INK = "#2E4053"
MUTED = "#5D6D7E"
ENTRY_BG = "#FFFFFF"
PANEL = "#FFFFFF"
BAD_BG = "#F5B7B1"
GOOD_BTN = "#27AE60"
SAVE_BTN = "#F39C12"
RUN_BTN = "#27AE60"
HELP_BTN = "#F7DC6F"
OPEN_BTN = "#E67E22"
ACCENT_BTN = "#5B7C99"
DANGER_BTN = "#E74C3C"
SKIP_DATE_FG = "#1E8449"
SKIP_REASON_FG = "#C0392B"
LOG_BG = "#34495E"
LOG_FG = "#ECF0F1"
SELECT = "#FFFFFF"
APP_TITLE = "AutoClaim - Produced by Nick Lai - Version 2.2.1"
APP_VERSION = "2.2.1"
PREVIEW_VISIBLE_ROWS = 15
PREVIEW_ROW_PX = 26
PREVIEW_CAPTION = " Xem trước (tích Qua đêm / sửa tiền trên từng dòng) "
MONEY_FG = "#1A5276"


def _monitor_work_area(widget):
    """Work area of the monitor that currently contains widget (dual-screen safe)."""
    try:
        hwnd = ctypes.windll.user32.GetAncestor(int(widget.winfo_id()), 2)
        hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, 2)
        class MONITORINFO(ctypes.Structure):
            _fields_ = (
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD),
            )
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
            area = info.rcWork
            return area.left, area.top, area.right, area.bottom
    except Exception:
        pass
    return None


def _clamp_to_monitor(parent, popup, x, y):
    popup.update_idletasks()
    width = max(popup.winfo_reqwidth(), popup.winfo_width(), 80)
    height = max(popup.winfo_reqheight(), popup.winfo_height(), 40)
    area = _monitor_work_area(parent)
    if area is None:
        return x, y
    left, top, right, bottom = area
    x = min(max(x, left), max(left, right - width))
    y = min(max(y, top), max(top, bottom - height))
    return x, y


def place_popup(popup, parent):
    popup.transient(parent)
    try:
        if parent.state() == "iconic":
            parent.deiconify()
    except tk.TclError:
        pass
    popup.update_idletasks()
    x = parent.winfo_rootx() + 24
    y = parent.winfo_rooty() + 24
    if x < -10000 or y < -10000:
        area = _monitor_work_area(parent)
        if area is not None:
            x, y = area[0] + 24, area[1] + 24
        else:
            x, y = 48, 48
    x, y = _clamp_to_monitor(parent, popup, x, y)
    popup.geometry("+%d+%d" % (x, y))


class AutoClaimApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.configure(bg=BG)
        self.minsize(900, 520)
        self.paths = core.app_paths(APP_DIR)
        self.settings = core.load_settings(self.paths["settings"])
        self.entry_columns = core.template_entry_columns(self.paths["template"])
        self._busy = False
        self._claim_lock = False
        self._pending_claim_history = None
        self._results = []
        self._preview = None
        self._preview_rows = []
        self._manual_widgets = []
        self._committed_manual = []
        self._attach_draft = []
        self._committed_attach = []
        self._icon_image = None
        self._settings_popup = None
        self._manual_popup = None
        self._attach_popup = None
        self._preview_panels = {}
        self._preview_box = None

        self.location_var = tk.StringVar(value=self.settings.get("LOCATION", ""))
        self.source_var = tk.StringVar(value=self.settings.get("SOURCE_DIR", ""))
        self.output_var = tk.StringVar(value=self.settings.get("OUTPUT_DIR", ""))
        self.allowance_var = tk.StringVar(
            value=core.format_money(self.settings.get("ALLOWANCE", core.DEFAULT_ALLOWANCE)),
        )
        self.overnight_var = tk.StringVar(
            value=core.format_money(self.settings.get("OVERNIGHT", core.DEFAULT_OVERNIGHT)),
        )
        self.staff_vi_var = tk.StringVar(value=self.settings.get("STAFF_NAME_VI", ""))
        self.staff_en_var = tk.StringVar(value=self.settings.get("STAFF_NAME_EN", ""))
        self.emp_code_var = tk.StringVar(value=self.settings.get("EMP_CODE", ""))
        self.account_var = tk.StringVar(value=self.settings.get("ACCOUNT", ""))
        self.bank_var = tk.StringVar(value=self.settings.get("BANK", ""))
        self.branch_var = tk.StringVar(value=self.settings.get("BRANCH", ""))
        self.template_status_var = tk.StringVar()
        self._setup_close_btn = None
        self._settings_snapshot = None
        self.scope_var = tk.StringVar(value="3")
        self.city_date_var = tk.StringVar()
        self.province_date_var = tk.StringVar()
        self.city_label_var = tk.StringVar()
        self.province_date_label_var = tk.StringVar(value="Ngày cuối (TINH)")
        self.pdf_date_format_var = tk.StringVar(
            value=core.normalize_pdf_date_format(self.settings.get("PDF_DATE_FORMAT")),
        )
        self.ot_by_var = tk.StringVar(value=self.settings.get("OT_REQUEST_BY", ot.DEFAULT_REQUEST_BY))
        self.ot_position_var = tk.StringVar(value=self.settings.get("OT_POSITION", ot.DEFAULT_POSITION))
        self.ot_department_var = tk.StringVar(value=self.settings.get("OT_DEPARTMENT", ot.DEFAULT_DEPARTMENT))
        self.ot_manager_var = tk.StringVar(value=self.settings.get("OT_MANAGER", ot.DEFAULT_MANAGER))
        self.ot_output_var = tk.StringVar(value=self.settings.get("OT_OUTPUT_DIR", ot.DEFAULT_OUTPUT_DIR))
        self.ot_template_var = tk.StringVar(value=str(self.paths["ot_template"]))
        self.ot_template_status_var = tk.StringVar()
        self.ot_window_start_var = tk.StringVar(value=self.settings.get("OT_WINDOW_START", ot.DEFAULT_WINDOW_START))
        self.ot_window_end_var = tk.StringVar(value=self.settings.get("OT_WINDOW_END", ot.DEFAULT_WINDOW_END))
        self.ot_holidays_var = tk.StringVar(value=self.settings.get("OT_HOLIDAYS", ot.SETTING_DEFAULTS["OT_HOLIDAYS"]))
        self.ot_makeup_var = tk.StringVar(value=self.settings.get("OT_MAKEUP_WORK", ""))
        self.ot_identity_var = tk.StringVar()
        self.ot_status_var = tk.StringVar()
        self._ot_lock = False
        self._ot_forms = []
        self._ot_day_flags = {}
        self._ot_holiday_box = None
        self._ot_busy = False
        self._wait_depth = 0
        self._saved_cursors = []
        self._refresh_ot_template_status()

        self._build()
        self._apply_icon()
        for var in (
            self.location_var, self.source_var, self.output_var, self.allowance_var,
            self.overnight_var, self.scope_var, self.city_date_var, self.province_date_var,
        ):
            var.trace_add("write", lambda *_args: self.refresh_highlights())
        self.location_var.trace_add("write", lambda *_args: self._retitle_city())
        for var in (
            self.location_var, self.source_var, self.scope_var,
            self.city_date_var, self.province_date_var, self.pdf_date_format_var,
        ):
            var.trace_add("write", lambda *_args: self._invalidate_preview())
        for var in (self.location_var, self.scope_var):
            var.trace_add("write", lambda *_args: self._refresh_group_choices())
        self._retitle_city()
        self.prefill_dates()
        self.refresh_highlights()
        self.protocol("WM_DELETE_WINDOW", self._on_main_close)
        self.bind("<Map>", self._on_root_map)
        self.bind("<Configure>", self._on_root_move)
        self.bind_all("<MouseWheel>", self._on_preview_mousewheel)
        self.bind_all("<Button-4>", self._on_preview_mousewheel)
        self.bind_all("<Button-5>", self._on_preview_mousewheel)
        self.after(80, self._fit_to_work_area)
        self.after(120, self._boot_setup)

    def _build(self):
        header = tk.Frame(self, bg=HEADER_BG)
        header.pack(fill="x")
        self._header = header
        # Khung "Processing" trắng giữa app, thanh xanh lá sọc chạy qua lại.
        # Hiện khi app đang bận (xem _set_wait_cursor).
        self._processing_box = tk.Frame(self, bg="#FFFFFF", highlightbackground="#5D6D7E", highlightthickness=2)
        tk.Label(
            self._processing_box, text="Processing...", bg="#FFFFFF", fg=INK,
            font=("TkDefaultFont", 16, "bold"),
        ).pack(pady=(22, 2))
        tk.Label(
            self._processing_box, text="Vui lòng chờ, app đang xử lý", bg="#FFFFFF", fg=MUTED,
        ).pack()
        self._processing_canvas = tk.Canvas(
            self._processing_box, width=300, height=14, bg="#E8EEF8", highlightthickness=0,
        )
        self._processing_canvas.pack(pady=(14, 22), padx=40)
        self._processing_x = -90
        self._processing_job = None
        tk.Label(
            header, text="AutoClaim", bg=HEADER_BG, fg="#FFFFFF",
            font=("TkDefaultFont", 18, "bold"),
        ).pack(side="left", padx=16, pady=10)
        tk.Label(
            header, text="Produced by Nick Lai  ·  Version %s" % APP_VERSION,
            bg=HEADER_BG, fg="#BDC3C7",
            font=("TkDefaultFont", 11),
        ).pack(side="left", pady=10)
        tk.Button(
            header, text="Hướng dẫn", command=self.show_help,
            bg=HELP_BTN, fg=INK, activebackground="#F9E79F",
            relief="flat", padx=12, pady=4,
        ).pack(side="right", padx=12, pady=8)
        tk.Button(
            header, text="Cấu hình", command=self.open_settings,
            bg=SAVE_BTN, fg="#FFFFFF", activebackground="#D68910",
            relief="flat", padx=12, pady=4,
        ).pack(side="right", padx=(0, 8), pady=8)

        self._style_claim_tabs()
        book = ttk.Notebook(self, style="Claim.TNotebook")
        book.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        claim = tk.Frame(book, bg=BG)
        ot_tab = tk.Frame(book, bg=BG)
        book.add(claim, text="Claim công tác")
        book.add(ot_tab, text="OT Claim")
        track_tab = tk.Frame(book, bg=BG)
        book.add(track_tab, text="Theo dõi")
        self._notebook = book

        run = tk.LabelFrame(
            claim, text=" Chạy claim ", bg=CARD, fg=INK,
            font=("TkDefaultFont", 11, "bold"), padx=8, pady=4,
        )
        run.pack(fill="x", padx=12, pady=2)
        compact = tk.Frame(run, bg=CARD)
        compact.pack(fill="x", pady=2)
        tk.Label(compact, text="Phạm vi", bg=CARD, fg=INK).pack(side="left")
        for value, label in (("1", "1 Nội thành"), ("2", "2 Tỉnh"), ("3", "3 Cả hai")):
            tk.Radiobutton(
                compact, text=label, value=value, variable=self.scope_var,
                bg=CARD, fg=INK, selectcolor=SELECT, activebackground=CARD,
                activeforeground=INK,
            ).pack(side="left", padx=4)
        self.city_date_entry = self._date_inline(compact, self.city_label_var, self.city_date_var)
        self.province_date_entry = self._date_inline(
            compact, self.province_date_label_var, self.province_date_var,
        )
        tk.Button(
            compact, text="Lấy ngày", command=self.prefill_dates,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=8, pady=2,
        ).pack(side="left", padx=(8, 0))

        actions = tk.Frame(run, bg=CARD)
        actions.pack(fill="x", pady=(4, 0))
        self.run_btn = tk.Button(
            actions, text="Chạy", command=self.run_scan,
            bg=RUN_BTN, fg="#FFFFFF", activebackground="#1E8449",
            relief="flat", padx=14, pady=4, font=("TkDefaultFont", 11, "bold"),
        )
        self.run_btn.pack(side="left")
        self.confirm_btn = tk.Button(
            actions, text="Xác nhận xuất", command=self.confirm_export,
            bg=GOOD_BTN, fg="#FFFFFF", activebackground="#1E8449",
            relief="flat", padx=14, pady=4, font=("TkDefaultFont", 11, "bold"),
            state="disabled",
        )
        self.confirm_btn.pack(side="left", padx=8)
        tk.Button(
            actions, text="Mở thư mục kết quả", command=self.open_result_folder,
            bg=OPEN_BTN, fg="#FFFFFF", activebackground="#CA6F1E",
            relief="flat", padx=12, pady=4,
        ).pack(side="left", padx=8)
        self.manual_btn = tk.Button(
            actions, text="Chi phí khác", command=self.open_manual,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        )
        self.manual_btn.pack(side="left", padx=8)
        tk.Button(
            actions, text="Lịch sử", command=self.open_claim_history,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        ).pack(side="left")
        self.attach_btn = tk.Button(
            actions, text="Đính kèm", command=self.open_attach,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        )
        self.attach_btn.pack(side="left", padx=8)
        tk.Label(
            actions, text="Chạy = xem trước. Xác nhận xuất mới ghi file.",
            bg=CARD, fg=MUTED,
        ).pack(side="left", padx=8)

        preview = tk.LabelFrame(
            claim, text=PREVIEW_CAPTION,
            bg=CARD, fg=INK, font=("TkDefaultFont", 11, "bold"), padx=6, pady=4,
        )
        preview.pack(fill="x", padx=12, pady=4)
        self._preview_box = preview
        cols = self.entry_columns
        allowance_label = "Tiền ăn"
        for amount in cols["amounts"]:
            if amount["column"] == 4:
                allowance_label = amount["label"] or "Tiền ăn"
        self._allowance_label = allowance_label
        columns = tk.Frame(preview, bg=CARD)
        columns.pack(fill="x")
        columns.columnconfigure(0, weight=1, uniform="preview")
        columns.columnconfigure(1, weight=1, uniform="preview")
        location = core.normalize_location(self.location_var.get()) or "HCM/HN"
        self._preview_panels["city"] = self._make_preview_panel(
            columns, 0, location, cols["date"], cols["description"], allowance_label,
        )
        self._preview_panels["tinh"] = self._make_preview_panel(
            columns, 1, "Ngoại thành", cols["date"], cols["description"], allowance_label,
        )
        self._refresh_preview_totals()

        self.results_frame = tk.Frame(claim, bg=BG)
        self.results_frame.pack(fill="x", padx=12, pady=2)

        self.log_box = scrolledtext.ScrolledText(
            claim, height=2, bg=LOG_BG, fg=LOG_FG, insertbackground=LOG_FG,
            relief="flat", font=("TkFixedFont", 10),
        )
        self.log_box.pack(fill="x", padx=12, pady=(2, 10))
        self.log_box.configure(state="disabled")
        self._build_ot_tab(ot_tab)
        self._build_track_tab(track_tab)
        self._refresh_ot_identity()

    # ----- Tab Theo dõi (giống bản web, lưu tracking.json trên máy) -----

    def _build_track_tab(self, parent):
        self._tracking = core.load_tracking(self.paths["tracking"])
        top = tk.Frame(parent, bg=CARD)
        top.pack(fill="x", padx=6, pady=6)
        tk.Label(top, text="Xem", bg=CARD, fg=INK).pack(side="left", padx=(10, 4), pady=8)
        self._track_views = {"Tổng chờ nhận": "waiting", "Quá hạn": "overdue", "Đã nhận": "received"}
        self.track_view_var = tk.StringVar(self, value="Tổng chờ nhận")
        view = ttk.Combobox(
            top, textvariable=self.track_view_var, values=list(self._track_views),
            width=16, state="readonly",
        )
        view.pack(side="left")
        view.bind("<<ComboboxSelected>>", lambda _e: self._refresh_tracking())
        self.track_job_label = tk.Label(top, bg=CARD, font=("TkDefaultFont", 11, "bold"))
        self.track_job_label.pack(side="left", padx=20)
        self.track_ot_label = tk.Label(top, bg=CARD, font=("TkDefaultFont", 11, "bold"))
        self.track_ot_label.pack(side="left", padx=10)

        style = ttk.Style(self)
        style.configure("Track.Treeview", rowheight=26)
        style.configure("Track.Treeview.Heading", font=("TkDefaultFont", 9, "bold"), background="#C5D4F0")
        columns = ("kind", "exported", "label", "due", "received", "waiting", "expected", "status")
        heads = ("Loại", "Ngày xuất", "Khoản", "Phải thu", "Đã nhận", "Còn chờ", "Ngày dự kiến", "Trạng thái")
        widths = (50, 90, 250, 100, 100, 100, 100, 210)
        box = tk.Frame(parent, bg=BG)
        box.pack(fill="both", expand=True, padx=6)
        self.track_tree = ttk.Treeview(box, columns=columns, show="headings", style="Track.Treeview", height=10)
        for key, head, width in zip(columns, heads, widths):
            self.track_tree.heading(key, text=head)
            anchor = "e" if key in ("due", "received", "waiting") else "w"
            self.track_tree.column(key, width=width, anchor=anchor, stretch=(key == "label"))
        self.track_tree.tag_configure("overdue", background=BAD_BG)
        scroll = ttk.Scrollbar(box, orient="vertical", command=self.track_tree.yview)
        self.track_tree.configure(yscrollcommand=scroll.set)
        self.track_tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.track_tree.bind("<Double-1>", lambda _e: self._track_detail())

        bar = tk.Frame(parent, bg=BG)
        bar.pack(anchor="w", padx=6, pady=8)
        tk.Button(bar, text="Chi tiết", command=self._track_detail, bg=ACCENT_BTN, fg="#FFFFFF",
                  relief="flat", padx=12, pady=3).pack(side="left", padx=(0, 8))
        tk.Button(bar, text="Ghi nhận đợt nhận", command=self._track_receipt, bg=GOOD_BTN, fg="#FFFFFF",
                  relief="flat", padx=12, pady=3).pack(side="left", padx=(0, 8))
        tk.Button(bar, text="Xóa khoản", command=self._track_remove, bg=DANGER_BTN, fg="#FFFFFF",
                  relief="flat", padx=12, pady=3).pack(side="left")
        self.track_empty_var = tk.StringVar(value="")
        tk.Label(parent, textvariable=self.track_empty_var, bg=BG, fg=MUTED).pack(anchor="w", padx=8)
        tk.Label(
            parent, text="Dòng đỏ = quá ngày dự kiến nhận mà chưa nhận đủ. Bấm đúp một dòng để xem chi tiết.",
            bg=BG, fg=MUTED,
        ).pack(anchor="w", padx=8, pady=(0, 6))
        self._refresh_tracking()

    def _track_texts(self, item):
        if item.get("kind") == "ot":
            return ("%g giờ" % core.ot_due_hours(item), "%g giờ" % core.ot_received_hours(item),
                    "%g giờ" % core.ot_waiting_hours(item))
        return (core.format_money(int(item.get("due_amount") or 0)) or "0",
                core.format_money(core.job_received(item)) or "0",
                core.format_money(core.job_waiting(item)) or "0")

    def _refresh_tracking(self):
        today = datetime.now()
        totals = core.waiting_totals(self._tracking)
        self.track_job_label.configure(
            text="Job chờ nhận: %s" % (core.format_money(totals["job"]) or "0"),
            fg=(SKIP_REASON_FG if totals["job"] > 0 else INK),
        )
        self.track_ot_label.configure(
            text="OT chờ nhận: %g giờ" % totals["ot"],
            fg=(SKIP_REASON_FG if totals["ot"] > 0 else INK),
        )
        tree = self.track_tree
        tree.delete(*tree.get_children())
        rows = core.view_items(self._tracking, self._track_views[self.track_view_var.get()], today)
        for item in rows:
            due, received, waiting = self._track_texts(item)
            exported = item.get("exported_at", "")[:10]
            try:
                exported = datetime.strptime(exported, "%Y-%m-%d").strftime("%d/%m/%Y")
            except ValueError:
                pass
            status = core.track_status_text(item, today)
            note = core.close_note(item)
            if item.get("reason") and item.get("status") == "open":
                status = "%s · %s" % (status, item["reason"])
            tree.insert("", "end", iid=item["id"], values=(
                "OT" if item.get("kind") == "ot" else "Job", exported, item.get("label", ""),
                due, received, waiting, item.get("expected_date", ""),
                status + (" · " + note if note else ""),
            ), tags=(("overdue",) if core.is_overdue(item, today) else ()))
        self.track_empty_var.set("" if rows else "Chưa có khoản theo dõi ở mục này.")

    def _save_tracking(self, items):
        try:
            core.save_tracking(self.paths["tracking"], items)
        except OSError as exc:
            self.log("Chưa lưu được theo dõi (%s)." % exc)
            return False
        self._tracking = items
        self._refresh_tracking()
        return True

    def _add_tracking(self, item):
        if self._save_tracking([item] + list(self._tracking)):
            self.log("Đã thêm khoản theo dõi: %s." % item.get("label", ""))

    def _selected_track_item(self):
        picked = self.track_tree.selection()
        if not picked:
            self.popup("Theo dõi", "Chọn một dòng trong bảng trước.", confirm=False)
            return None
        for item in self._tracking:
            if item["id"] == picked[0]:
                return item
        return None

    def ask_expected_date(self):
        """Hỏi ngày dự kiến nhận trước khi xuất. Trả về dd/mm/yyyy, hoặc None nếu hủy."""
        popup = tk.Toplevel(self)
        popup.title("Ngày dự kiến nhận")
        popup.configure(bg=CARD)
        place_popup(popup, self)
        tk.Label(popup, text="Ngày dự kiến nhận tiền (dd/mm/yyyy)", bg=CARD, fg=INK).pack(anchor="w", padx=12, pady=(12, 4))
        row = tk.Frame(popup, bg=CARD)
        row.pack(anchor="w", padx=12)
        entry = tk.Entry(row, width=12, bg=ENTRY_BG, relief="flat", justify="center")
        entry.pack(side="left")
        btn = tk.Button(row, text="▾", bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=4, pady=0)
        btn.configure(command=lambda: self._open_calendar(anchor=btn, entry=entry))
        btn.pack(side="left", padx=(2, 0))
        error = tk.Label(popup, text="", bg=CARD, fg=SKIP_REASON_FG)
        error.pack(anchor="w", padx=12)
        answer = {"value": None}

        def ok():
            text = entry.get().strip()
            issue = core.expected_date_issue(text)
            if issue:
                error.configure(text=issue)
                entry.configure(bg=BAD_BG)
                return
            answer["value"] = text
            popup.destroy()

        buttons = tk.Frame(popup, bg=CARD)
        buttons.pack(anchor="e", padx=12, pady=12)
        tk.Button(buttons, text="Tiếp tục xuất", command=ok, bg=GOOD_BTN, fg="#FFFFFF",
                  relief="flat", padx=10).pack(side="left", padx=4)
        tk.Button(buttons, text="Hủy", command=popup.destroy, bg=MUTED, fg="#FFFFFF",
                  relief="flat", padx=10).pack(side="left")
        entry.bind("<Return>", lambda _e: ok())
        entry.focus_set()
        popup.grab_set()
        self.wait_window(popup)
        return answer["value"]

    def _track_detail(self):
        item = self._selected_track_item()
        if item is None:
            return
        due, received, waiting = self._track_texts(item)
        lines = [
            item.get("label", ""),
            "Phải thu %s. Đã nhận %s. Còn chờ %s." % (due, received, waiting),
            "Ngày dự kiến: %s" % item.get("expected_date", ""),
            core.close_note(item),
        ]
        if item.get("reason"):
            note = item.get("reason_note") or ""
            lines.append("Lý do: %s%s" % (item["reason"], (" · " + note) if note else ""))
        lines.append("")
        if item.get("kind") == "ot":
            for line in item.get("lines") or []:
                lines.append("%s · %s · %g giờ · %s" % (
                    line.get("request_date"), line.get("description") or "", line.get("hours") or 0,
                    "Đã nhận" if line.get("received") else "Chưa nhận",
                ))
        else:
            receipts = item.get("receipts") or []
            for receipt in receipts:
                lines.append("Đợt %s: %s" % (receipt.get("at"), core.format_money(int(receipt.get("amount") or 0))))
            if not receipts:
                lines.append("Chưa có đợt nhận.")
        self._text_popup("Chi tiết khoản", "\n".join(lines))

    def _track_remove(self):
        item = self._selected_track_item()
        if item is None:
            return
        _due, received, waiting = self._track_texts(item)
        body = "Xóa khoản chờ nhận này?\n%s\nCòn chờ: %s" % (item.get("label", ""), waiting)
        if item.get("receipts"):
            body += "\nKhoản này đã nhận %s, phần ghi nhận đó cũng bị xóa." % received
        body += "\nKhông khôi phục được."
        if not self.ask_yes_no("Xóa khoản", body, yes="Xóa", no="Giữ lại"):
            return
        self._save_tracking([one for one in self._tracking if one["id"] != item["id"]])

    def _track_receipt(self):
        item = self._selected_track_item()
        if item is None:
            return
        if item.get("status") != "open":
            self.popup("Theo dõi", "Khoản này đã xong, không cần ghi nhận thêm.", confirm=False)
            return
        is_ot = item.get("kind") == "ot"
        popup = tk.Toplevel(self)
        popup.title("Ghi đợt nhận")
        popup.configure(bg=CARD)
        place_popup(popup, self)
        body = tk.Frame(popup, bg=CARD)
        body.pack(padx=14, pady=12, fill="both")
        _due, received, waiting = self._track_texts(item)
        tk.Label(body, text=item.get("label", ""), bg=CARD, fg=INK,
                 font=("TkDefaultFont", 11, "bold")).grid(row=0, column=0, columnspan=3, sticky="w")
        tk.Label(body, text="Đã nhận %s. Còn chờ %s." % (received, waiting), bg=CARD, fg=INK).grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(2, 8))
        tk.Label(body, text="Ngày nhận", bg=CARD, fg=INK, width=18, anchor="w").grid(row=2, column=0, sticky="w")
        at_entry = tk.Entry(body, width=12, bg=ENTRY_BG, relief="flat", justify="center")
        at_entry.insert(0, datetime.now().strftime("%d/%m/%Y"))
        at_entry.grid(row=2, column=1, sticky="w", pady=2)
        at_btn = tk.Button(body, text="▾", bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=4, pady=0)
        at_btn.configure(command=lambda: self._open_calendar(anchor=at_btn, entry=at_entry))
        at_btn.grid(row=2, column=2, sticky="w")
        amount_entry = None
        line_vars = {}
        if is_ot:
            for index, line in enumerate(item.get("lines") or []):
                if line.get("received"):
                    continue
                var = tk.BooleanVar(popup, value=True)
                line_vars[index] = var
                tk.Checkbutton(
                    body, variable=var, bg=CARD, activebackground=CARD, selectcolor=SELECT,
                    text="%s · %s · %g giờ" % (line.get("request_date"), line.get("description") or "", line.get("hours") or 0),
                    command=lambda: refresh(),
                ).grid(row=3 + index, column=0, columnspan=3, sticky="w")
        else:
            tk.Label(body, text="Số tiền nhận", bg=CARD, fg=INK, width=18, anchor="w").grid(row=3, column=0, sticky="w")
            amount_entry = tk.Entry(body, width=14, bg=ENTRY_BG, relief="flat", justify="right")
            amount_entry.insert(0, core.format_money(core.job_waiting(item)))
            amount_entry.grid(row=3, column=1, columnspan=2, sticky="w", pady=2)
            self._bind_money(amount_entry)
            amount_entry.bind("<KeyRelease>", lambda _e: refresh(), add="+")

        short = tk.Frame(body, bg=CARD)
        short.grid(row=200, column=0, columnspan=3, sticky="w", pady=(8, 0))
        reason_var = tk.StringVar(popup, value="")
        wait_var = tk.StringVar(popup, value="Có")
        tk.Label(short, text="Lý do chưa đủ", bg=CARD, fg=INK, width=18, anchor="w").grid(row=0, column=0, sticky="w")
        reason_box = ttk.Combobox(short, textvariable=reason_var, values=core.TRACK_REASONS, width=20, state="readonly")
        reason_box.grid(row=0, column=1, sticky="w", pady=2)
        note_label = tk.Label(short, text="Ghi chú", bg=CARD, fg=INK, width=18, anchor="w")
        note_entry = tk.Entry(short, width=24, bg=ENTRY_BG, relief="flat")
        tk.Label(short, text="Chờ nhận thêm", bg=CARD, fg=INK, width=18, anchor="w").grid(row=2, column=0, sticky="w")
        wait_box = ttk.Combobox(short, textvariable=wait_var, values=("Có", "Không"), width=8, state="readonly")
        wait_box.grid(row=2, column=1, sticky="w", pady=2)
        date_label = tk.Label(short, text="Ngày dự kiến nhận", bg=CARD, fg=INK, width=18, anchor="w")
        date_entry = tk.Entry(short, width=12, bg=ENTRY_BG, relief="flat", justify="center")
        date_entry.insert(0, item.get("expected_date", ""))
        error = tk.Label(body, text="", bg=CARD, fg=SKIP_REASON_FG, wraplength=360, justify="left")
        error.grid(row=201, column=0, columnspan=3, sticky="w", pady=(6, 0))

        def is_short():
            if is_ot:
                return any(not var.get() for var in line_vars.values())
            number = core.parse_allowance(amount_entry.get())
            return number is not None and number < core.job_waiting(item)

        def refresh():
            if is_short():
                short.grid()
            else:
                short.grid_remove()
            if reason_var.get() == "Khác":
                note_label.grid(row=1, column=0, sticky="w")
                note_entry.grid(row=1, column=1, sticky="w", pady=2)
            else:
                note_label.grid_remove()
                note_entry.grid_remove()
            if wait_var.get() == "Có":
                date_label.grid(row=3, column=0, sticky="w")
                date_entry.grid(row=3, column=1, sticky="w", pady=2)
            else:
                date_label.grid_remove()
                date_entry.grid_remove()

        reason_box.bind("<<ComboboxSelected>>", lambda _e: refresh())
        wait_box.bind("<<ComboboxSelected>>", lambda _e: refresh())

        def save():
            at = at_entry.get().strip()
            if not core.parse_track_date(at):
                error.configure(text="Nhập ngày nhận dd/mm/yyyy.")
                return
            receipt = {
                "at": at,
                "reason": reason_var.get(),
                "reason_note": note_entry.get().strip(),
                "expected_date": date_entry.get().strip(),
                "wait_more": wait_var.get() == "Có",
            }
            if is_ot:
                receipt["line_indexes"] = [index for index, var in line_vars.items() if var.get()]
                result = core.apply_ot_receipt(item, receipt)
            else:
                receipt["amount"] = core.parse_allowance(amount_entry.get()) or 0
                result = core.apply_job_receipt(item, receipt)
            if not result["ok"]:
                error.configure(text=result["message"])
                return
            if result["item"]["status"] == "closed" and not self.ask_yes_no(
                "Đóng khoản", "Đóng khoản này? Phần chưa nhận sẽ không quay lại chờ nhận.", yes="Đóng khoản", no="Quay lại",
            ):
                return
            popup.destroy()
            self._save_tracking([result["item"] if one["id"] == item["id"] else one for one in self._tracking])

        tk.Button(body, text="Lưu đợt", command=save, bg=GOOD_BTN, fg="#FFFFFF",
                  relief="flat", padx=14).grid(row=202, column=0, sticky="w", pady=(10, 0))
        tk.Button(body, text="Đóng", command=popup.destroy, bg=MUTED, fg="#FFFFFF",
                  relief="flat", padx=12).grid(row=202, column=1, sticky="w", pady=(10, 0))
        refresh()
        self._track_receipt_popup = popup
        self._track_receipt_save = save

    def _build_ot_tab(self, parent):
        info = tk.LabelFrame(
            parent, text=" Người làm ", bg=CARD, fg=INK,
            font=("TkDefaultFont", 11, "bold"), padx=8, pady=4,
        )
        info.pack(fill="x", padx=12, pady=(8, 2))
        tk.Label(
            info, textvariable=self.ot_identity_var, bg=CARD, fg=INK,
            anchor="w", justify="left", wraplength=980,
        ).pack(side="left", fill="x", expand=True, pady=2)
        tk.Button(
            info, text="Cấu hình", command=self.open_settings,
            bg=SAVE_BTN, fg="#FFFFFF", relief="flat", padx=10, pady=2,
        ).pack(side="right")

        self._ot_forms_host = tk.Frame(parent, bg=BG)
        self._ot_forms_host.pack(fill="x", padx=12, pady=2)
        add_row = tk.Frame(parent, bg=BG)
        add_row.pack(fill="x", padx=12, pady=2)
        tk.Button(
            add_row, text="Thêm ngày OT", command=self._add_ot_form,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        ).pack(side="left")
        tk.Button(
            add_row, text="Lịch sử", command=self.open_ot_history,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        ).pack(side="left", padx=8)

        actions = tk.Frame(parent, bg=BG)
        actions.pack(fill="x", padx=12, pady=2)
        tk.Button(
            actions, text="Xem trước", command=self.preview_ot,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        ).pack(side="left")
        tk.Button(
            actions, text="Xuất PDF", command=self.export_ot,
            bg=RUN_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
            font=("TkDefaultFont", 11, "bold"),
        ).pack(side="left", padx=8)
        tk.Button(
            actions, text="Xuất và in", command=lambda: self.export_ot(print_after=True),
            bg=OPEN_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
            font=("TkDefaultFont", 11, "bold"),
        ).pack(side="left")

        preview = tk.LabelFrame(
            parent, text=" Xem trước OT ", bg=CARD, fg=INK,
            font=("TkDefaultFont", 11, "bold"), padx=8, pady=4,
        )
        preview.pack(fill="both", expand=True, padx=12, pady=4)
        self._ot_preview_host = tk.Frame(preview, bg=CARD)
        self._ot_preview_host.pack(fill="both", expand=True)

        self.ot_status_label = tk.Label(
            parent, textvariable=self.ot_status_var, bg=BG, fg=INK,
            anchor="w", justify="left", wraplength=980,
        )
        self.ot_status_label.pack(fill="x", padx=12, pady=(0, 8))
        self._add_ot_form()

    def _blank_ot_form(self):
        return {
            "start_date": tk.StringVar(),
            "start_time": tk.StringVar(),
            "end_date": tk.StringVar(),
            "end_time": tk.StringVar(),
            "span": tk.StringVar(value="day"),
            "day_count": tk.StringVar(value="1"),
            "job": tk.StringVar(),
            "customer": tk.StringVar(),
            "wo": tk.StringVar(),
            "break": tk.StringVar(value=ot.DEFAULT_BREAK),
            "holiday": tk.BooleanVar(value=False),
            "mode": None,
            "announced": False,
            "entries": {},
            "labels": {},
        }

    def _add_ot_form(self):
        form = self._blank_ot_form()
        self._ot_forms.append(form)
        self._mount_ot_form(form)
        self._relabel_ot_forms()

    def _remove_ot_form(self, form):
        if len(self._ot_forms) <= 1:
            return
        self._ot_forms.remove(form)
        frame = form.get("frame")
        if frame is not None:
            frame.destroy()
        self._relabel_ot_forms()
        self._render_ot_preview(None)

    def _relabel_ot_forms(self):
        alone = len(self._ot_forms) == 1
        for index, form in enumerate(self._ot_forms, start=1):
            form["frame"].configure(text=" Form %d " % index)
            form["remove"].configure(state="disabled" if alone else "normal")
            form["copy"].configure(state="disabled" if index == 1 else "normal")

    def _mount_ot_form(self, form):
        frame = tk.LabelFrame(
            self._ot_forms_host, text=" Form ", bg=CARD, fg=INK,
            font=("TkDefaultFont", 11, "bold"), padx=8, pady=4,
        )
        frame.pack(fill="x", pady=2)
        form["frame"] = frame
        top = tk.Frame(frame, bg=CARD)
        top.pack(fill="x")
        form["export_one"] = tk.Button(
            top, text="Xuất PDF", command=lambda item=form: self.export_ot(only_form=item),
            bg=RUN_BTN, fg="#FFFFFF", relief="flat", padx=8, pady=0,
        )
        form["export_one"].pack(side="right", padx=(6, 0))
        form["remove"] = tk.Button(
            top, text="Xóa", command=lambda item=form: self._remove_ot_form(item),
            bg=DANGER_BTN, fg="#FFFFFF", relief="flat", padx=8, pady=0,
        )
        form["remove"].pack(side="right")

        when = tk.Frame(frame, bg=CARD)
        when.pack(fill="x", pady=2)
        form["entries"]["start_date"] = self._ot_date_field(when, "Ngày bắt đầu", form["start_date"])
        form["labels"]["start_time"], form["entries"]["start_time"] = self._ot_time_field(
            when, "Giờ", form["start_time"], ot.TIME_CHOICES, "07:30",
        )
        form["entries"]["end_date"] = self._ot_date_field(when, "Ngày kết thúc", form["end_date"])
        form["labels"]["end_time"], form["entries"]["end_time"] = self._ot_time_field(
            when, "Giờ", form["end_time"], ot.TIME_CHOICES, "17:30",
        )

        span = tk.Frame(frame, bg=CARD)
        span.pack(fill="x", pady=2)
        tk.Radiobutton(
            span, text="Trong ngày", variable=form["span"], value="day",
            command=lambda item=form: self._on_span_choice(item),
            bg=CARD, fg=INK, selectcolor=SELECT, activebackground=CARD,
        ).pack(side="left")
        tk.Radiobutton(
            span, text="Số ngày", variable=form["span"], value="count",
            command=lambda item=form: self._on_span_choice(item),
            bg=CARD, fg=INK, selectcolor=SELECT, activebackground=CARD,
        ).pack(side="left", padx=(12, 4))
        counter = tk.Spinbox(
            span, from_=1, to=31, textvariable=form["day_count"], width=4,
            bg=ENTRY_BG, relief="flat",
            command=lambda item=form: self._on_day_count(item),
        )
        counter.pack(side="left")
        form["entries"]["day_count"] = counter

        job_line = tk.Frame(frame, bg=CARD)
        job_line.pack(fill="x", pady=2)
        form["labels"]["job"] = tk.Label(job_line, text="Job description", bg=CARD, fg=INK)
        form["labels"]["job"].pack(side="left")
        form["copy"] = tk.Button(
            job_line, text="Copy từ form trước",
            command=lambda item=form: self._copy_reason(item),
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=8, pady=0,
        )
        form["copy"].pack(side="right", padx=(8, 0))
        job = tk.Entry(job_line, textvariable=form["job"], bg=ENTRY_BG, relief="flat")
        job.pack(side="left", fill="x", expand=True, padx=(6, 0))
        form["entries"]["job"] = job

        who = tk.Frame(frame, bg=CARD)
        who.pack(fill="x", pady=2)
        form["labels"]["customer"] = tk.Label(who, text="Customer name", bg=CARD, fg=INK)
        form["labels"]["customer"].pack(side="left")
        customer = tk.Entry(who, textvariable=form["customer"], width=42, bg=ENTRY_BG, relief="flat")
        customer.pack(side="left", padx=(6, 12))
        form["entries"]["customer"] = customer
        form["labels"]["wo"] = tk.Label(who, text="WO", bg=CARD, fg=INK)
        form["labels"]["wo"].pack(side="left")
        wo = tk.Entry(who, textvariable=form["wo"], width=24, bg=ENTRY_BG, relief="flat")
        wo.pack(side="left", padx=(6, 0))
        form["entries"]["wo"] = wo

        extra = tk.Frame(frame, bg=CARD)
        extra.pack(fill="x", pady=2)
        form["labels"]["break"] = tk.Label(extra, text="Break time", bg=CARD, fg=INK)
        form["labels"]["break"].pack(side="left")
        breaker = ttk.Combobox(
            extra, textvariable=form["break"], values=ot.BREAK_CHOICES,
            state="readonly", width=8,
        )
        breaker.pack(side="left", padx=(6, 16))
        form["entries"]["break"] = breaker
        tk.Checkbutton(
            extra, text="Ngày lễ", variable=form["holiday"],
            command=lambda item=form: self._on_form_holiday(item),
            bg=CARD, fg=INK, selectcolor=SELECT, activebackground=CARD,
        ).pack(side="left")

        form["start_date"].trace_add("write", lambda *_args, item=form: self._on_start_date(item))
        form["end_date"].trace_add("write", lambda *_args, item=form: self._on_end_date(item))
        form["day_count"].trace_add("write", lambda *_args, item=form: self._on_day_count(item))

    def _ot_date_field(self, parent, label, variable):
        box = tk.Frame(parent, bg=CARD)
        box.pack(side="left", padx=(0, 10))
        tk.Label(box, text=label, bg=CARD, fg=INK).pack(side="left")
        entry = tk.Entry(box, textvariable=variable, width=12, bg=ENTRY_BG, relief="flat")
        entry.pack(side="left", padx=(4, 0))
        button = tk.Button(
            box, text="▾", command=lambda: self._open_calendar(variable=variable, anchor=button),
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=4, pady=0,
        )
        button.pack(side="left", padx=(2, 0))
        return entry

    def _ot_time_field(self, parent, label, variable, choices, anchor):
        box = tk.Frame(parent, bg=CARD)
        box.pack(side="left", padx=(0, 14))
        name = tk.Label(box, text=label, bg=CARD, fg=INK)
        name.pack(side="left")
        combo = ttk.Combobox(
            box, textvariable=variable, values=choices, width=8,
        )
        combo.pack(side="left", padx=(4, 0))
        combo.bind("<Button-1>", lambda _event, widget=combo, mark=anchor: self._show_time_near(widget, mark))
        combo.bind("<Down>", lambda _event, widget=combo, mark=anchor: self._show_time_near(widget, mark))
        return name, combo

    def _show_time_near(self, combo, anchor):
        def scroll():
            try:
                popdown = combo.tk.call("ttk::combobox::PopdownWindow", combo)
                listing = "%s.f.l" % popdown
                values = list(combo.cget("values"))
                typed = ot.parse_clock(combo.get())
                current = ot.format_clock(typed) if typed is not None else ""
                mark = current if current in values else anchor
                if mark not in values:
                    return
                index = values.index(mark)
                combo.tk.call(listing, "see", max(0, index - 4))
                combo.tk.call(listing, "activate", index)
            except tk.TclError:
                pass
        combo.after(40, scroll)

    def _style_claim_tabs(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.layout("Claim.TNotebook", style.layout("TNotebook"))
        style.layout("Claim.TNotebook.Tab", style.layout("TNotebook.Tab"))
        style.configure("Claim.TNotebook", background=BG, borderwidth=0, tabmargins=(2, 2, 2, 0))
        style.configure(
            "Claim.TNotebook.Tab",
            font=("TkDefaultFont", 9, "bold"),
            padding=(8, 1),
            background="#243140",
            foreground="#D5D8DC",
            borderwidth=1,
        )
        style.map(
            "Claim.TNotebook.Tab",
            background=[
                ("selected", "#FFFFFF"),
                ("active", "#3D4F63"),
                ("!selected", "#243140"),
            ],
            foreground=[
                ("selected", "#1A252F"),
                ("active", "#F4F6F7"),
                ("!selected", "#D5D8DC"),
            ],
        )

    def _refresh_ot_identity(self):
        self.ot_identity_var.set("%s   ·   %s   ·   %s   ·   %s" % (
            self.ot_by_var.get().strip() or "(chưa có người làm)",
            self.ot_position_var.get().strip(),
            self.ot_department_var.get().strip(),
            self.ot_manager_var.get().strip(),
        ))

    def _holiday_raw(self):
        box = getattr(self, "_ot_holiday_box", None)
        try:
            if box is not None and box.winfo_exists():
                return box.get("1.0", "end")
        except tk.TclError:
            pass
        return self.ot_holidays_var.get()

    def _set_form_holiday_from_list(self, form):
        day = ot.parse_date(form["start_date"].get())
        holidays, bad = ot.parse_date_list(self._holiday_raw())
        self._ot_lock = True
        form["holiday"].set(bool(day and not bad and day in holidays))
        self._ot_lock = False

    def _day_count_value(self, form):
        raw = str(form["day_count"].get() or "").strip()
        if not raw.isdigit():
            return None
        count = int(raw)
        if count < 1:
            return None
        return count

    def _apply_span_to_end(self, form):
        start = ot.parse_date(form["start_date"].get())
        count = self._day_count_value(form)
        end = ot.end_date_for_count(start, count)
        if end is None:
            return
        text = end.strftime("%d/%m/%Y")
        if form["end_date"].get() == text:
            return
        self._ot_lock = True
        form["end_date"].set(text)
        self._ot_lock = False

    def _on_span_choice(self, form):
        if self._ot_lock:
            return
        self._ot_lock = True
        if form["span"].get() == "day":
            form["day_count"].set("1")
        else:
            count = self._day_count_value(form)
            if count is None or count < 2:
                form["day_count"].set("2")
        self._ot_lock = False
        self._apply_span_to_end(form)
        self._after_date_edit(form)

    def _on_day_count(self, form):
        if self._ot_lock:
            return
        count = self._day_count_value(form)
        if count is None:
            return
        self._ot_lock = True
        form["span"].set("day" if count == 1 else "count")
        self._ot_lock = False
        self._apply_span_to_end(form)
        self._after_date_edit(form)

    def _on_start_date(self, form):
        if self._ot_lock:
            return
        self._apply_span_to_end(form)
        self._after_date_edit(form)

    def _on_end_date(self, form):
        if self._ot_lock:
            return
        count = ot.span_day_count(
            ot.parse_date(form["start_date"].get()),
            ot.parse_date(form["end_date"].get()),
        )
        if count is not None:
            self._ot_lock = True
            form["day_count"].set(str(count))
            form["span"].set("day" if count == 1 else "count")
            self._ot_lock = False
        self._after_date_edit(form)

    def _after_date_edit(self, form):
        if self._ot_lock:
            return
        self._ot_day_flags.clear()
        form["mode"] = None
        form["announced"] = False
        self._set_form_holiday_from_list(form)
        self._render_ot_preview(None)
        self.ot_status_var.set("")

    def _copy_reason(self, form):
        index = self._ot_forms.index(form)
        if index <= 0:
            return
        previous = self._ot_forms[index - 1]
        form["job"].set(previous["job"].get())
        form["customer"].set(previous["customer"].get())
        form["wo"].set(previous["wo"].get())

    def _on_form_holiday(self, form):
        if self._ot_lock:
            return
        day = ot.parse_date(form["start_date"].get())
        if day is not None:
            self._ot_day_flags[day] = bool(form["holiday"].get())
        self._ot_preview(announce=False, choose=False)

    def _form_flags(self, form, start_day, end_day):
        flags = {}
        day = start_day
        while day <= end_day:
            if day in self._ot_day_flags:
                flags[day] = self._ot_day_flags[day]
            elif day == start_day:
                flags[day] = bool(form["holiday"].get())
            day = day + timedelta(days=1)
        return flags

    def _form_problems(self, form):
        bad = {}
        start_day = ot.parse_date(form["start_date"].get())
        end_day = ot.parse_date(form["end_date"].get())
        start_issue = ot.clock_issue(form["start_time"].get(), ot.TIME_CHOICES)
        end_issue = ot.clock_issue(form["end_time"].get(), ot.TIME_CHOICES)
        break_issue = ot.clock_issue(form["break"].get(), ot.BREAK_CHOICES)
        if start_day is None:
            bad["start_date"] = "Ngày bắt đầu sai. Dùng dd/mm/yyyy."
        if end_day is None:
            bad["end_date"] = "Ngày kết thúc sai. Dùng dd/mm/yyyy."
        if start_issue:
            bad["start_time"] = "Giờ bắt đầu: " + start_issue
        if end_issue:
            bad["end_time"] = "Giờ kết thúc: " + end_issue
        if (
            not bad.get("start_date") and not bad.get("end_date")
            and not bad.get("start_time") and not bad.get("end_time")
            and datetime.combine(end_day, ot.parse_clock(form["end_time"].get()))
            <= datetime.combine(start_day, ot.parse_clock(form["start_time"].get()))
        ):
            bad["end_time"] = "Giờ kết thúc phải sau giờ bắt đầu."
        if not form["job"].get().strip():
            bad["job"] = "Thiếu job description."
        if not form["customer"].get().strip():
            bad["customer"] = "Thiếu customer name."
        if not form["wo"].get().strip():
            bad["wo"] = "Thiếu WO."
        if break_issue:
            bad["break"] = "Break time: " + break_issue
        return bad

    def _paint_form(self, form, bad):
        for key, widget in form["entries"].items():
            if widget.winfo_class() == "Entry":
                widget.configure(bg=BAD_BG if key in bad else ENTRY_BG)
            label = form["labels"].get(key)
            if label is not None:
                label.configure(fg=SKIP_REASON_FG if key in bad else INK)

    def _render_ot_preview(self, plan):
        host = self._ot_preview_host
        for child in host.winfo_children():
            child.destroy()
        if plan is None:
            return
        seen = {}
        for info in plan.days:
            seen[info["date"]] = info["holiday"]
        for day, holiday in seen.items():
            row = tk.Frame(host, bg=CARD)
            row.pack(fill="x", anchor="w")
            chosen = tk.BooleanVar(value=holiday)

            def toggle(day=day, variable=chosen):
                self._ot_day_flags[day] = bool(variable.get())
                self._ot_lock = True
                for form in self._ot_forms:
                    if ot.parse_date(form["start_date"].get()) == day:
                        form["holiday"].set(bool(variable.get()))
                self._ot_lock = False
                self.after_idle(lambda: self._ot_preview(announce=False, choose=False))

            tk.Label(
                row, text=day.strftime("%d/%m/%Y"), bg=CARD, fg=INK,
                font=("TkDefaultFont", 10, "bold"),
            ).pack(side="left")
            tk.Checkbutton(
                row, text="Ngày lễ", variable=chosen, command=toggle,
                bg=CARD, fg=INK, selectcolor=SELECT, activebackground=CARD,
            ).pack(side="left", padx=8)
        for item in plan.files:
            block = tk.Frame(host, bg=CARD)
            block.pack(fill="x", anchor="w", pady=(6, 0))
            tk.Label(
                block, text=item.pdf_name, bg=CARD, fg=INK,
                font=("TkDefaultFont", 10, "bold"),
            ).pack(anchor="w")
            if item.reason:
                tk.Label(block, text=item.reason, bg=CARD, fg=INK).pack(anchor="w")
            if item.break_time:
                tk.Label(block, text="Break %s" % item.break_time, bg=CARD, fg=MUTED).pack(anchor="w")
            for span in item.rows:
                tk.Label(block, text=ot.format_span(span), bg=CARD, fg=INK).pack(anchor="w")
            for span in item.removed:
                tk.Label(
                    block, text="Bỏ  " + ot.format_span(span), bg=CARD, fg=SKIP_REASON_FG,
                ).pack(anchor="w")
        for item in plan.skipped:
            tk.Label(
                host,
                text="%s không còn OT, không tạo file." % item.day.strftime("%d/%m/%Y"),
                bg=CARD, fg=SKIP_REASON_FG,
            ).pack(anchor="w")
        if plan.code and plan.message:
            tk.Label(
                host, text=plan.message, bg=CARD, fg=SKIP_REASON_FG,
                justify="left", wraplength=960,
            ).pack(anchor="w", pady=(6, 0))

    def preview_ot(self):
        self._ot_preview(announce=True, choose=True)

    def _ot_preview(self, announce, choose, only_form=None):
        forms = [only_form] if only_form is not None else list(self._ot_forms)
        problems = []
        for form in forms:
            bad = self._form_problems(form)
            self._paint_form(form, bad)
            problems.extend(bad.values())
        if problems:
            self._render_ot_preview(None)
            self._set_ot_status(" ".join(problems), True)
            return None
        holidays, holiday_bad = ot.parse_date_list(self._holiday_raw())
        makeup, makeup_bad = ot.parse_date_list(self.ot_makeup_var.get())
        if holiday_bad or makeup_bad:
            self._set_ot_status("Danh sách ngày lễ hoặc ngày làm bù có ngày sai.", True)
            return None
        window_start = ot.parse_clock(self.ot_window_start_var.get())
        window_end = ot.parse_clock(self.ot_window_end_var.get())
        if window_start is None or window_end is None or window_start >= window_end:
            self._set_ot_status("Khung giờ OT trong Cấu hình không hợp lệ.", True)
            return None
        plans = []
        for form in forms:
            start = datetime.combine(
                ot.parse_date(form["start_date"].get()),
                ot.parse_clock(form["start_time"].get()),
            )
            end = datetime.combine(
                ot.parse_date(form["end_date"].get()),
                ot.parse_clock(form["end_time"].get()),
            )
            kind = ot.span_kind(start, end)
            mode = form["mode"] if form["mode"] in ("keep", "split") else None
            if kind == "next_day" and mode is None:
                if not choose:
                    plan = ot.calculate(
                        start, end, holidays, makeup, self._form_flags(form, start.date(), end.date()),
                        None, window_start, window_end,
                    )
                    form["plan"] = plan
                    plans.append(plan)
                    continue
                choice = self.ask_three(
                    "Ca qua ngày hôm sau",
                    "Form %s kéo sang ngày hôm sau.\nTách thành 2 file, mỗi ngày một file, hay giữ một file?"
                    % form["start_date"].get().strip(),
                )
                if choice is None:
                    self._set_ot_status("Đã hủy. Chưa tạo file.", False)
                    return None
                form["mode"] = choice
                mode = choice
            flags = self._form_flags(form, start.date(), end.date())
            plan = ot.calculate(start, end, holidays, makeup, flags, mode, window_start, window_end)
            reason = ot.build_reason(form["job"].get(), form["customer"].get(), form["wo"].get())
            break_time = ot.format_clock(ot.parse_clock(form["break"].get()))
            for item in plan.files:
                item.reason = reason
                item.break_time = break_time
            form["plan"] = plan
            plans.append(plan)
        batch = ot.batch_files(plans, window_start, window_end)
        if announce:
            for form in forms:
                current = form.get("plan")
                if current is not None and current.forced_split and not form["announced"]:
                    self.popup_wait("Tách theo ngày", current.message)
                    form["announced"] = True
            if batch.code in ("inside_window", "too_many_rows", "duplicate"):
                self.popup_wait("OT Claim", batch.message)
            elif batch.notices:
                self.popup_wait("Không có OT", "\n\n".join(batch.notices))
            elif batch.removed and batch.kept:
                self.popup_wait("Đã cắt giờ làm việc", batch.message)
        self._render_ot_preview(batch)
        self._set_ot_status(batch.message or "Xem trước xong.", bool(batch.code))
        return batch

    def _set_ot_status(self, text, warn):
        self.ot_status_var.set(text)
        if getattr(self, "ot_status_label", None) is not None:
            self.ot_status_label.configure(fg=SKIP_REASON_FG if warn else INK)

    def _ot_person(self):
        return {
            "request_by": self.ot_by_var.get().strip(),
            "position": self.ot_position_var.get().strip(),
            "department": self.ot_department_var.get().strip(),
            "manager": self.ot_manager_var.get().strip(),
        }

    def export_ot(self, print_after=False, only_form=None):
        if self._ot_busy:
            return
        batch = self._ot_preview(announce=True, choose=True, only_form=only_form)
        if batch is None or batch.need_choice or batch.code or not batch.files:
            return
        if print_after:
            agreed = self.ask_yes_no(
                "Xuất và in",
                "Xuất và in %d file?" % len(batch.files),
                yes="Xuất và in",
                no="Hủy",
            )
            if not agreed:
                self._set_ot_status("Đã hủy. Chưa tạo file.", False)
                return
        issue = ot.template_issue(self.paths["ot_template"])
        if issue:
            self.popup_wait("Mẫu OT", issue)
            self._set_ot_status(issue, True)
            return
        expected = self.ask_expected_date()
        if expected is None:
            self._set_ot_status("Đã hủy. Chưa nhập ngày dự kiến nhận.", False)
            return

        def overwrite(path):
            return self.ask_yes_no(
                "Ghi đè PDF",
                "File %s đã có. Ghi đè?" % path.name,
                yes="Ghi đè",
                no="Giữ file cũ",
            )

        self._ot_busy = True
        try:
            result = ot.export_ot_pdfs(
                self.paths["ot_template"],
                self.ot_output_var.get().strip() or ot.DEFAULT_OUTPUT_DIR,
                batch.files,
                self._ot_person(),
                "",
                ot.DEFAULT_BREAK,
                overwrite,
                self._mark_ot_writing,
            )
        finally:
            self._ot_busy = False
            self._set_wait_cursor(False)
        if not result["ok"]:
            self.popup_wait("Không xuất được", result["message"])
            self._set_ot_status(result["message"], True)
            return
        if not result["saved"]:
            self._set_ot_status("Không có file mới.", False)
            return
        names = "\n".join(str(path) for path in result["saved"])
        notice = "Đã lưu %d file PDF:\n%s" % (len(result["saved"]), names)
        self._remember_ot_history([only_form] if only_form is not None else list(self._ot_forms))
        self._track_ot_export(batch, result["saved"], expected, only_form)
        self._set_ot_status(notice, False)
        self.popup_wait("Đã lưu PDF", notice)
        if not print_after:
            return
        self._set_ot_status("Đang gửi máy in...\n" + names, False)
        self._set_wait_cursor(True)
        try:
            ot.print_pdfs(result["saved"])
        except RuntimeError as exc:
            self.popup_wait("Không in được", str(exc))
            self._set_ot_status(str(exc) + "\n" + names, True)
            return
        finally:
            self._set_wait_cursor(False)
        self._set_ot_status("Đã gửi máy in.\n" + names, False)

    def _form_snapshot(self, form):
        return {
            "start_date": form["start_date"].get().strip(),
            "start_time": form["start_time"].get().strip(),
            "end_date": form["end_date"].get().strip(),
            "end_time": form["end_time"].get().strip(),
            "span": form["span"].get(),
            "day_count": form["day_count"].get().strip() or "1",
            "job": form["job"].get().strip(),
            "customer": form["customer"].get().strip(),
            "wo": form["wo"].get().strip(),
            "break": form["break"].get().strip() or ot.DEFAULT_BREAK,
            "holiday": bool(form["holiday"].get()),
            "mode": form.get("mode") if form.get("mode") in ("keep", "split") else "",
        }

    def _track_ot_export(self, batch, saved, expected, only_form):
        names = {Path(path).name for path in saved}
        lines = [{
            "request_date": item.request_date,
            "description": item.reason or "",
            "hours": core.ot_file_hours(item.rows, item.break_time or ot.DEFAULT_BREAK),
        } for item in batch.files if item.pdf_name in names]
        if not lines:
            return
        forms = [only_form] if only_form is not None else list(self._ot_forms)
        label = ot.history_label([self._form_snapshot(form) for form in forms if form is not None])
        self._add_tracking(core.make_ot_item(lines, expected, datetime.now().isoformat(timespec="seconds"), label))

    def _remember_ot_history(self, forms):
        snapshots = [self._form_snapshot(form) for form in forms if form is not None]
        if not snapshots:
            return
        try:
            ot.remember_export(
                self.paths["ot_history"],
                snapshots,
                datetime.now().strftime("%d/%m/%Y %H:%M"),
            )
        except OSError as exc:
            self.log("Đã xuất PDF. Không ghi được lịch sử OT (%s)." % exc)

    def _clear_ot_forms(self):
        for form in list(self._ot_forms):
            frame = form.get("frame")
            if frame is not None:
                frame.destroy()
        self._ot_forms.clear()
        self._ot_day_flags.clear()

    def _load_history_forms(self, item):
        forms = item.get("forms") or []
        if not forms:
            return
        self._clear_ot_forms()
        for data in forms:
            form = self._blank_ot_form()
            self._ot_forms.append(form)
            self._mount_ot_form(form)
            self._ot_lock = True
            form["span"].set(data.get("span") if data.get("span") in ("day", "count") else "day")
            form["day_count"].set(str(data.get("day_count") or "1"))
            form["start_date"].set(data.get("start_date") or "")
            form["end_date"].set(data.get("end_date") or "")
            form["start_time"].set(data.get("start_time") or "")
            form["end_time"].set(data.get("end_time") or "")
            form["job"].set(data.get("job") or "")
            form["customer"].set(data.get("customer") or "")
            form["wo"].set(data.get("wo") or "")
            form["break"].set(data.get("break") or ot.DEFAULT_BREAK)
            form["holiday"].set(bool(data.get("holiday")))
            form["mode"] = data.get("mode") if data.get("mode") in ("keep", "split") else None
            self._ot_lock = False
        self._relabel_ot_forms()
        self._render_ot_preview(None)
        self._set_ot_status("Đã mở lại: %s" % item.get("label", ""), False)

    def open_ot_history(self):
        items = ot.load_history(self.paths["ot_history"])
        popup = tk.Toplevel(self)
        popup.title("Lịch sử OT")
        popup.configure(bg=CARD)
        popup.resizable(False, False)
        tk.Label(
            popup, text="10 lần xuất gần nhất", bg=CARD, fg=INK,
            font=("TkDefaultFont", 11, "bold"),
        ).pack(anchor="w", padx=12, pady=(10, 4))
        listing = tk.Listbox(popup, width=72, height=10, bg=ENTRY_BG, fg=INK, relief="flat")
        listing.pack(fill="x", padx=12, pady=4)
        if not items:
            listing.insert("end", "Chưa có lần xuất nào.")
        for item in items:
            listing.insert("end", "%s    %s" % (item.get("saved_at") or "", item.get("label") or "OT"))

        def close():
            try:
                popup.grab_release()
            except tk.TclError:
                pass
            popup.destroy()

        def load_selected():
            if not items:
                return
            picked = listing.curselection()
            if not picked:
                self.popup("Lịch sử OT", "Chọn một lần xuất.", confirm=False)
                return
            try:
                popup.grab_release()
            except tk.TclError:
                pass
            if not self.ask_yes_no(
                "Mở lại OT",
                "Mở lại lần này sẽ thay form đang nhập. Tiếp tục?",
                yes="Mở lại",
                no="Hủy",
            ):
                try:
                    if popup.winfo_exists():
                        popup.grab_set()
                except tk.TclError:
                    pass
                return
            self._load_history_forms(items[picked[0]])
            close()

        buttons = tk.Frame(popup, bg=CARD)
        buttons.pack(fill="x", padx=12, pady=(4, 10))
        tk.Button(
            buttons, text="Mở lại", command=load_selected,
            bg=RUN_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        ).pack(side="left")
        tk.Button(
            buttons, text="Đóng", command=close,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        ).pack(side="left", padx=8)
        listing.bind("<Double-Button-1>", lambda _event: load_selected())
        place_popup(popup, self)
        popup.grab_set()

    def _refresh_ot_template_status(self):
        path = self.paths["ot_template"]
        if path.is_file():
            self.ot_template_status_var.set("Form chuẩn cạnh app. Bấm Lưu để ghi thông tin người và người duyệt vào form.")
        else:
            self.ot_template_status_var.set("Chưa có OT Form.docx trong thư mục app.")

    def browse_ot_template(self):
        chosen = filedialog.askopenfilename(
            parent=self,
            title="Chọn OT Form cũ để lấy thông tin",
            filetypes=(("Word", "*.docx"), ("Tất cả", "*.*")),
        )
        if not chosen:
            return
        issue = ot.template_issue(chosen)
        if issue:
            self.popup("Mẫu OT", issue, confirm=False)
            return
        # File cũ chỉ để lấy thông tin, app vẫn dùng form chuẩn cạnh app.
        try:
            fields = ot.template_fields(chosen)
        except Exception:
            fields = {}
        self._fill_from_template(fields, {
            "OT_REQUEST_BY": self.ot_by_var, "OT_POSITION": self.ot_position_var,
            "OT_DEPARTMENT": self.ot_department_var, "OT_MANAGER": self.ot_manager_var,
        }, Path(chosen).name)

    def _row_location(self, parent, row):
        tk.Label(parent, text="Khu vực", bg=CARD, fg=INK, width=28, anchor="w").grid(row=row, column=0, sticky="w", pady=3)
        entry = tk.Entry(parent, textvariable=self.location_var, width=12, bg=ENTRY_BG, relief="flat")
        entry.grid(row=row, column=1, sticky="w", pady=3)
        tk.Label(parent, text="HCM hoặc HN", bg=CARD, fg=MUTED).grid(row=row, column=2, sticky="w", padx=8)
        return entry

    def _row_pdf_date_format(self, parent, row):
        tk.Label(
            parent, text="Định dạng ngày trên PDF", bg=CARD, fg=INK, width=28, anchor="w",
        ).grid(row=row, column=0, sticky="w", pady=3)
        combo = ttk.Combobox(
            parent, textvariable=self.pdf_date_format_var, values=core.PDF_DATE_FORMATS,
            state="readonly", width=18,
        )
        combo.grid(row=row, column=1, sticky="w", pady=3)
        tk.Label(
            parent, text="Service Date. Excel vẫn dd/mm/yyyy", bg=CARD, fg=MUTED,
        ).grid(row=row, column=2, sticky="w", padx=8)
        return combo

    def _row_path(self, parent, row, label, variable):
        tk.Label(parent, text=label, bg=CARD, fg=INK, width=28, anchor="w").grid(row=row, column=0, sticky="w", pady=3)
        entry = tk.Entry(parent, textvariable=variable, width=62, bg=ENTRY_BG, relief="flat")
        entry.grid(row=row, column=1, sticky="we", pady=3)
        tk.Button(
            parent, text="Chọn...", command=lambda var=variable: self.browse(var),
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=8,
        ).grid(row=row, column=2, padx=8)
        parent.grid_columnconfigure(1, weight=1)
        return entry

    def _bind_money(self, entry):
        def on_change(_event=None):
            if getattr(entry, "_money_busy", False):
                return
            try:
                raw = entry.get()
                insert = entry.index("insert")
            except tk.TclError:
                return
            formatted, cursor = core.format_money_edit(raw, insert)
            if formatted == raw:
                return
            entry._money_busy = True
            try:
                entry.delete(0, "end")
                entry.insert(0, formatted)
                entry.icursor(cursor)
            finally:
                entry._money_busy = False

        entry.bind("<KeyRelease>", on_change)
        entry.bind("<FocusOut>", on_change)
        entry.bind("<<Paste>>", lambda _e: entry.after_idle(on_change))
        on_change()
        return entry

    def _row_entry(self, parent, row, label, variable, hint=""):
        tk.Label(parent, text=label, bg=CARD, fg=INK, width=28, anchor="w").grid(row=row, column=0, sticky="w", pady=3)
        entry = tk.Entry(parent, textvariable=variable, width=16, bg=ENTRY_BG, relief="flat")
        entry.grid(row=row, column=1, sticky="w", pady=3)
        if hint:
            tk.Label(parent, text=hint, bg=CARD, fg=MUTED).grid(row=row, column=2, sticky="w", padx=8)
        return entry

    def _date_inline(self, parent, label_var, variable):
        box = tk.Frame(parent, bg=CARD)
        box.pack(side="left", padx=(12, 0))
        tk.Label(box, textvariable=label_var, bg=CARD, fg=INK).pack(side="left", padx=(0, 4))
        entry = tk.Entry(box, textvariable=variable, width=11, bg=ENTRY_BG, relief="flat")
        entry.pack(side="left")
        btn = tk.Button(
            box, text="▾", command=lambda: self._open_calendar(variable=variable, anchor=btn),
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=4, pady=0,
        )
        btn.pack(side="left", padx=(2, 0))
        return entry

    def _place_near(self, popup, anchor):
        popup.transient(self)
        popup.update_idletasks()
        try:
            x = anchor.winfo_rootx()
            y = anchor.winfo_rooty() + anchor.winfo_height() + 2
        except tk.TclError:
            x = self.winfo_rootx() + 24
            y = self.winfo_rooty() + 24
        if x < -10000 or y < -10000:
            x = self.winfo_rootx() + 24
            y = self.winfo_rooty() + 24
        x, y = _clamp_to_monitor(self, popup, x, y)
        popup.geometry("+%d+%d" % (x, y))

    def _on_root_move(self, event=None):
        if event is not None and event.widget is not self:
            return
        try:
            x, y = self.winfo_rootx(), self.winfo_rooty()
        except tk.TclError:
            return
        prev = getattr(self, "_last_root_pos", None)
        self._last_root_pos = (x, y)
        if prev is None:
            return
        dx = x - prev[0]
        dy = y - prev[1]
        if dx == 0 and dy == 0:
            return
        for child in self.winfo_children():
            try:
                if child.winfo_class() != "Toplevel" or not child.winfo_viewable():
                    continue
                child.geometry("+%d+%d" % (child.winfo_rootx() + dx, child.winfo_rooty() + dy))
            except tk.TclError:
                continue

    def _open_calendar(self, variable=None, anchor=None, entry=None):
        existing = getattr(self, "_date_popup", None)
        if existing is not None:
            try:
                existing.destroy()
            except tk.TclError:
                pass
        current = None
        if entry is not None:
            current = core.parse_claim_date(entry.get())
        elif variable is not None:
            current = core.parse_claim_date(variable.get())
        if current is None:
            current = datetime.now()
        state = {"year": current.year, "month": current.month, "selected": current.date()}

        # Lịch mở từ một popup đang giữ chuột (grab, vd hỏi Ngày dự kiến nhận) thì lịch phải nhận
        # grab, nếu không sẽ không bấm được và không đóng được. Đóng lịch thì trả grab lại.
        owner_grab = self.grab_current()
        popup = tk.Toplevel(self)
        popup.title("Chọn ngày")
        popup.configure(bg=CARD)
        popup.resizable(False, False)
        popup.bind("<Escape>", lambda _e: popup.destroy())
        self._date_popup = popup
        popup.protocol("WM_DELETE_WINDOW", popup.destroy)
        if owner_grab is not None:
            popup.transient(owner_grab.winfo_toplevel())

            def give_back(event):
                if event.widget is not popup:
                    return
                try:
                    if owner_grab.winfo_exists():
                        owner_grab.grab_set()
                except tk.TclError:
                    pass

            popup.bind("<Destroy>", give_back)

        header = tk.Frame(popup, bg=CARD)
        header.pack(fill="x", padx=8, pady=(8, 4))
        title_var = tk.StringVar()
        days_frame = tk.Frame(popup, bg=CARD)
        days_frame.pack(padx=8, pady=(0, 8))

        def apply_day(day):
            picked = datetime(state["year"], state["month"], day)
            text = picked.strftime("%d/%m/%Y")
            if entry is not None:
                entry.delete(0, "end")
                entry.insert(0, text)
            elif variable is not None:
                variable.set(text)
            popup.destroy()

        def redraw():
            title_var.set("Tháng %s / %s" % (state["month"], state["year"]))
            for child in days_frame.winfo_children():
                child.destroy()
            for index, label in enumerate(("T2", "T3", "T4", "T5", "T6", "T7", "CN")):
                tk.Label(days_frame, text=label, bg=CARD, fg=MUTED, width=3).grid(row=0, column=index, padx=1, pady=1)
            weeks = calendar.Calendar(firstweekday=0).monthdayscalendar(state["year"], state["month"])
            today = datetime.now().date()
            for row, week in enumerate(weeks, start=1):
                for col, day in enumerate(week):
                    if day == 0:
                        tk.Label(days_frame, text="", bg=CARD, width=3).grid(row=row, column=col)
                        continue
                    this = datetime(state["year"], state["month"], day).date()
                    bg, fg = PANEL, INK
                    if this == state["selected"]:
                        bg, fg = GOOD_BTN, "#FFFFFF"
                    elif this == today:
                        bg, fg = "#AED6F1", INK
                    tk.Button(
                        days_frame, text=str(day), width=3, relief="flat", bg=bg, fg=fg,
                        command=lambda d=day: apply_day(d),
                    ).grid(row=row, column=col, padx=1, pady=1)

        def shift(delta):
            month = state["month"] + delta
            year = state["year"]
            while month < 1:
                month += 12
                year -= 1
            while month > 12:
                month -= 12
                year += 1
            state["month"] = month
            state["year"] = year
            redraw()

        tk.Button(
            header, text="<", command=lambda: shift(-1),
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=6, pady=0,
        ).pack(side="left")
        tk.Label(header, textvariable=title_var, bg=CARD, fg=INK, font=("TkDefaultFont", 10, "bold")).pack(
            side="left", expand=True,
        )
        tk.Button(
            header, text=">", command=lambda: shift(1),
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=6, pady=0,
        ).pack(side="right")
        redraw()
        self._place_near(popup, anchor if anchor is not None else self)
        if owner_grab is not None:
            popup.lift()
            try:
                popup.wait_visibility()
                popup.grab_set()
            except tk.TclError:
                pass

    def _fit_to_work_area(self):
        """Place the window fully inside the screen area above the taskbar."""
        try:
            self.state("normal")
        except tk.TclError:
            pass
        self.update_idletasks()
        width = 1220
        height = self.winfo_reqheight() + 8
        x, y = 32, 24
        try:
            import ctypes
            from ctypes import wintypes

            class RECT(ctypes.Structure):
                _fields_ = (
                    ("left", wintypes.LONG),
                    ("top", wintypes.LONG),
                    ("right", wintypes.LONG),
                    ("bottom", wintypes.LONG),
                )

            work = RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work), 0)
            work_w = max(800, work.right - work.left)
            work_h = max(500, work.bottom - work.top)
            margin = 24
            width = min(width, work_w - margin * 2)
            height = min(height, work_h - margin * 2)
            x = work.left + margin
            y = work.top + margin
        except Exception:
            pass
        self.geometry("%dx%d+%d+%d" % (width, height, x, y))

    def _hide_popup(self, popup):
        if popup is not None:
            try:
                popup.withdraw()
            except tk.TclError:
                pass

    def _setup_is_done(self):
        return core.setup_complete(self.settings, self.paths["template"])

    def _walk_widgets(self, widget):
        yield widget
        for child in widget.winfo_children():
            yield from self._walk_widgets(child)

    def _force_system_cursor(self, waiting):
        if not sys.platform.startswith("win"):
            return
        kind = 32514 if waiting else 32512
        try:
            ctypes.windll.user32.SetCursor(ctypes.windll.user32.LoadCursorW(None, kind))
        except (OSError, AttributeError):
            pass

    def _set_wait_cursor(self, busy):
        if busy:
            if self._wait_depth == 0:
                self._saved_cursors = []
                for widget in self._walk_widgets(self):
                    try:
                        self._saved_cursors.append((widget, widget.cget("cursor")))
                        widget.configure(cursor="watch")
                    except tk.TclError:
                        pass
                self._force_system_cursor(True)
                self._show_processing(True)
            self._wait_depth += 1
            try:
                self.update_idletasks()
            except tk.TclError:
                pass
            return
        if self._wait_depth == 0:
            return
        self._wait_depth -= 1
        if self._wait_depth:
            return
        for widget, previous in self._saved_cursors:
            try:
                if widget.winfo_exists():
                    widget.configure(cursor=previous)
            except tk.TclError:
                pass
        self._saved_cursors = []
        self._force_system_cursor(False)
        self._show_processing(False)
        try:
            self.update_idletasks()
        except tk.TclError:
            pass

    def _show_processing(self, busy):
        box = getattr(self, "_processing_box", None)
        if box is None:
            return
        if busy:
            box.place(relx=0.5, rely=0.5, anchor="center")
            box.lift()
            self._processing_x = -90
            self._animate_processing()
            return
        box.place_forget()
        if self._processing_job is not None:
            self.after_cancel(self._processing_job)
            self._processing_job = None

    def _animate_processing(self):
        canvas = self._processing_canvas
        canvas.delete("all")
        x = self._processing_x
        canvas.create_rectangle(x, 0, x + 90, 14, fill="#2ECC71", width=0)
        for k in range(x - 16, x + 90, 16):
            canvas.create_polygon(k, 14, k + 8, 0, k + 14, 0, k + 6, 14, fill="#58D68D", width=0)
        canvas.create_rectangle(x - 20, 0, x, 14, fill="#E8EEF8", width=0)
        canvas.create_rectangle(x + 90, 0, x + 110, 14, fill="#E8EEF8", width=0)
        self._processing_x = x + 10 if x < 300 else -90
        self._processing_job = self.after(60, self._animate_processing)

    def _mark_ot_writing(self, busy):
        self._set_wait_cursor(busy)
        if busy:
            self._set_ot_status("Đang xuất PDF...", False)

    def _apply_action_lock(self):
        ready = self._setup_is_done() and not self._busy
        if getattr(self, "run_btn", None) is not None:
            self.run_btn.configure(state=("normal" if ready else "disabled"))
        if getattr(self, "manual_btn", None) is not None:
            self.manual_btn.configure(state=("normal" if ready else "disabled"))
        if getattr(self, "attach_btn", None) is not None:
            self.attach_btn.configure(state=("normal" if ready else "disabled"))
        if getattr(self, "confirm_btn", None) is not None and not ready:
            self.confirm_btn.configure(state="disabled")

    def _on_main_close(self):
        self.destroy()

    def _boot_setup(self):
        self._refresh_template_status()
        self._apply_action_lock()
        if self._setup_is_done():
            self.log("Sẵn sàng. Cấu hình được tải từ settings.dat cạnh file chương trình.")
            return
        self.log("Lần đầu sử dụng (hoặc bản cài cũ). Hãy điền cấu hình rồi bấm Lưu.")
        self.open_settings()

    def _refresh_template_status(self):
        if self.paths["template"].is_file():
            self.template_status_var.set("Form chuẩn cạnh app: %s" % self.paths["template"].name)
            return
        self.template_status_var.set("Chưa có Template_Claim.xlsx trong thư mục app.")

    def _preview_canvas_at_pointer(self):
        try:
            x = self.winfo_pointerx()
            y = self.winfo_pointery()
        except tk.TclError:
            return None
        for panel in self._preview_panels.values():
            region = panel.get("wrap") or panel.get("canvas")
            if region is None:
                continue
            try:
                left = region.winfo_rootx()
                top = region.winfo_rooty()
                right = left + region.winfo_width()
                bottom = top + region.winfo_height()
            except tk.TclError:
                continue
            if left <= x <= right and top <= y <= bottom:
                return panel.get("canvas")
        return None

    def _on_preview_mousewheel(self, event):
        canvas = self._preview_canvas_at_pointer()
        if canvas is None:
            return
        if getattr(event, "num", None) == 4:
            canvas.yview_scroll(-1, "units")
        elif getattr(event, "num", None) == 5:
            canvas.yview_scroll(1, "units")
        else:
            delta = event.delta
            if sys.platform == "darwin":
                step = int(-1 * delta)
            else:
                step = int(-1 * (delta / 120))
                if step == 0:
                    step = -1 if delta > 0 else 1
            canvas.yview_scroll(step, "units")
        return "break"

    def _on_root_map(self, event=None):
        if event is not None and event.widget is not self:
            return
        popup = getattr(self, "_settings_popup", None)
        if popup is None:
            return
        try:
            if not popup.winfo_exists():
                return
            first = not self._setup_is_done()
            if not first and not popup.winfo_viewable():
                return
            popup.deiconify()
            popup.lift()
            if first:
                popup.focus_force()
        except tk.TclError:
            pass

    def _arm_settings_modal(self, popup):
        first = not self._setup_is_done()
        if self._setup_close_btn is not None:
            if first:
                self._setup_close_btn.pack_forget()
            else:
                self._setup_close_btn.pack(side="right")
        if first:
            popup.protocol("WM_DELETE_WINDOW", lambda p=popup: self._keep_first_setup(p))
        else:
            popup.protocol("WM_DELETE_WINDOW", lambda: self._close_settings(popup))
            try:
                popup.grab_release()
            except tk.TclError:
                pass

    def _settings_vars(self):
        return (
            self.location_var, self.source_var, self.output_var, self.allowance_var, self.overnight_var,
            self.staff_vi_var, self.staff_en_var, self.emp_code_var, self.account_var, self.bank_var,
            self.branch_var, self.pdf_date_format_var, self.ot_by_var, self.ot_position_var,
            self.ot_department_var, self.ot_manager_var, self.ot_output_var, self.ot_window_start_var,
            self.ot_window_end_var, self.ot_makeup_var,
        )

    def _take_settings_snapshot(self):
        """Ghi nhớ các ô Cấu hình lúc mở / vừa lưu, để biết người dùng đã sửa mà chưa lưu."""
        self._settings_snapshot = ([var.get() for var in self._settings_vars()], self._holiday_raw().strip())

    def _settings_dirty(self):
        if self._settings_snapshot is None:
            return False
        values, holidays = self._settings_snapshot
        return [var.get() for var in self._settings_vars()] != values or self._holiday_raw().strip() != holidays

    def _close_settings(self, popup):
        if self._settings_dirty():
            if not self.ask_yes_no(
                "Chưa lưu", "Bạn chưa lưu thay đổi. Thoát không lưu?",
                yes="Thoát không lưu", no="Quay lại",
            ):
                return
            values, holidays = self._settings_snapshot
            for var, value in zip(self._settings_vars(), values):
                var.set(value)
            box = getattr(self, "_ot_holiday_box", None)
            if box is not None:
                try:
                    box.delete("1.0", "end")
                    box.insert("1.0", holidays)
                except tk.TclError:
                    pass
            self.refresh_highlights()
            self.log("Đã thoát Cấu hình, không lưu thay đổi.")
        self._hide_popup(popup)

    def _keep_first_setup(self, popup):
        if self.ask_yes_no(
            "Chưa lưu cấu hình",
            "Lần đầu cần Lưu cấu hình rồi mới dùng được app. Thoát AutoClaim?",
            yes="Thoát",
            no="Ở lại",
        ):
            self.destroy()
            return
        try:
            self.deiconify()
            popup.deiconify()
            popup.lift()
            popup.focus_force()
        except tk.TclError:
            pass

    def open_settings(self):
        popup = self._settings_popup
        if popup is not None:
            try:
                if popup.winfo_exists():
                    popup.deiconify()
                    popup.lift()
                    self._refresh_template_status()
                    self._arm_settings_modal(popup)
                    place_popup(popup, self)
                    self.refresh_highlights()
                    self._take_settings_snapshot()
                    return
            except tk.TclError:
                pass
        popup = tk.Toplevel(self)
        popup.title("Cấu hình")
        popup.configure(bg=CARD)
        popup.resizable(True, True)
        scroller = tk.Frame(popup, bg=CARD)
        scroller.pack(fill="both", expand=True)
        canvas = tk.Canvas(scroller, bg=CARD, highlightthickness=0, width=820, height=520)
        vsb = ttk.Scrollbar(scroller, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        body = tk.Frame(canvas, bg=CARD, padx=10, pady=8)
        body_window = canvas.create_window((0, 0), window=body, anchor="nw")

        def _fit_settings(_event=None, c=canvas, window=body_window):
            c.configure(scrollregion=c.bbox("all"))
            c.itemconfigure(window, width=c.winfo_width())

        body.bind("<Configure>", _fit_settings)
        canvas.bind("<Configure>", _fit_settings)

        def _settings_wheel(event, c=canvas):
            step = int(-1 * (event.delta / 120)) if event.delta else 0
            if step == 0:
                step = -1 if event.delta > 0 else 1
            c.yview_scroll(step, "units")
            return "break"

        canvas.bind("<MouseWheel>", _settings_wheel)
        popup.bind("<MouseWheel>", _settings_wheel)
        # Phía trên: chọn file mẫu và đường dẫn. Phía dưới: các ô điền thông tin.
        tk.Label(
            body, text="File mẫu và thư mục", bg=CARD, fg=INK,
            font=("TkDefaultFont", 10, "bold"),
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 2))
        tk.Label(body, text="Template phiếu chi phí", bg=CARD, fg=INK, width=28, anchor="w").grid(
            row=1, column=0, sticky="w", pady=3,
        )
        tk.Label(
            body, textvariable=self.template_status_var, bg=CARD, fg=MUTED,
            wraplength=520, justify="left",
        ).grid(row=1, column=1, sticky="w", pady=2)
        tk.Button(
            body, text="Lấy thông tin từ file cũ...", command=self.browse_template,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=8,
        ).grid(row=1, column=2, padx=8)
        self.ot_template_entry = self._row_entry(body, 2, "Mẫu OT Form", self.ot_template_var)
        self.ot_template_entry.configure(width=62, state="readonly")
        tk.Button(
            body, text="Lấy thông tin từ file cũ...", command=self.browse_ot_template,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=8,
        ).grid(row=2, column=2, padx=8)
        tk.Label(
            body, textvariable=self.ot_template_status_var, bg=CARD, fg=MUTED,
            wraplength=620, justify="left",
        ).grid(row=3, column=1, columnspan=2, sticky="w", pady=(0, 4))
        self.source_entry = self._row_path(body, 4, "Thư mục PDF (CSA)", self.source_var)
        self.output_entry = self._row_path(body, 5, "Thư mục kết quả (Claim_form)", self.output_var)
        self.ot_output_entry = self._row_path(body, 6, "Thư mục PDF OT", self.ot_output_var)

        tk.Label(
            body, text="Thông tin", bg=CARD, fg=INK,
            font=("TkDefaultFont", 10, "bold"),
        ).grid(row=7, column=0, columnspan=3, sticky="w", pady=(12, 2))
        self.location_entry = self._row_location(body, 8)
        self.pdf_date_combo = self._row_pdf_date_format(body, 9)
        self.allowance_entry = self._bind_money(self._row_entry(
            body, 10, "Tiền ăn công tác", self.allowance_var, "Mặc định 120.000",
        ))
        self.overnight_entry = self._bind_money(self._row_entry(
            body, 11, "Tiền qua đêm", self.overnight_var, "Mặc định 160.000",
        ))
        self.staff_vi_entry = self._row_entry(
            body, 12, "Tên tiếng Việt", self.staff_vi_var, "có dấu",
        )
        self.staff_en_entry = self._row_entry(
            body, 13, "Tên tiếng Anh", self.staff_en_var, "không dấu",
        )
        self.emp_entry = self._row_entry(body, 14, "Mã nhân viên", self.emp_code_var)
        self.account_entry = self._row_entry(body, 15, "Số tài khoản", self.account_var)
        self.bank_entry = self._row_entry(body, 16, "Ngân hàng", self.bank_var)
        self.branch_entry = self._row_entry(body, 17, "Chi nhánh", self.branch_var)
        tk.Label(
            body,
            text="Template ghi: Tên Việt (Tên Anh). Bấm Lấy thông tin từ file cũ ở trên để điền nhanh.",
            bg=CARD, fg=MUTED,
        ).grid(row=18, column=0, columnspan=3, sticky="w", pady=(2, 4))
        tk.Label(
            body, text="OT Claim", bg=CARD, fg=INK, font=("TkDefaultFont", 10, "bold"),
        ).grid(row=19, column=0, columnspan=3, sticky="w", pady=(10, 2))
        self.ot_by_entry = self._row_entry(body, 20, "OT - Người làm", self.ot_by_var)
        self.ot_position_entry = self._row_entry(body, 21, "OT - Chức danh", self.ot_position_var)
        self.ot_department_entry = self._row_entry(body, 22, "OT - Phòng", self.ot_department_var)
        self.ot_manager_entry = self._row_entry(body, 23, "OT - Quản lý", self.ot_manager_var)
        self.ot_window_start_entry = self._row_entry(
            body, 24, "OT ngoài khung, từ", self.ot_window_start_var, "HH:MM, mặc định 07:15",
        )
        self.ot_window_end_entry = self._row_entry(
            body, 25, "đến", self.ot_window_end_var, "HH:MM, mặc định 18:15",
        )
        tk.Label(body, text="Ngày lễ OT", bg=CARD, fg=INK, width=28, anchor="w").grid(
            row=26, column=0, sticky="nw", pady=3,
        )
        self._ot_holiday_box = tk.Text(body, height=6, width=48, bg=ENTRY_BG, relief="flat", wrap="word")
        self._ot_holiday_box.grid(row=26, column=1, sticky="we", pady=3)
        self._ot_holiday_box.insert("1.0", self.ot_holidays_var.get().replace(";", "\n"))
        tk.Label(
            body, text="Mỗi ngày một dòng dd/mm/yyyy", bg=CARD, fg=MUTED,
        ).grid(row=26, column=2, sticky="nw", padx=8)
        self.ot_makeup_entry = self._row_entry(
            body, 27, "Ngày làm bù", self.ot_makeup_var, "Thứ Bảy/CN vẫn cắt khung giờ",
        )
        buttons = tk.Frame(popup, bg=CARD)
        buttons.pack(fill="x", padx=10, pady=(0, 10))
        tk.Button(
            buttons, text="Lưu cấu hình", command=self.save_settings,
            bg=SAVE_BTN, fg="#FFFFFF", activebackground="#D68910",
            relief="flat", padx=12, pady=4, font=("TkDefaultFont", 10, "bold"),
        ).pack(side="left")
        if core.uninstaller_path(APP_DIR) is not None:
            tk.Button(
                buttons, text="Gỡ cài đặt", command=self.uninstall_app,
                bg=DANGER_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
            ).pack(side="left", padx=8)
        self._setup_close_btn = tk.Button(
            buttons, text="Đóng", command=lambda: self._close_settings(popup),
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        )
        self._settings_popup = popup
        self._refresh_template_status()
        self._refresh_ot_template_status()
        self._arm_settings_modal(popup)
        self.refresh_highlights()
        place_popup(popup, self)
        self._take_settings_snapshot()

    def open_manual(self):
        if not self._setup_is_done():
            self.log("Hãy hoàn tất Cấu hình trước.")
            self.open_settings()
            return
        self._open_manual_popup()

    def _open_manual_popup(self):
        popup = self._manual_popup
        if popup is not None:
            try:
                if popup.winfo_exists():
                    popup.deiconify()
                    popup.lift()
                    self._fit_manual_popup()
                    place_popup(popup, self)
                    return
            except tk.TclError:
                pass
        popup = tk.Toplevel(self)
        popup.title("Hóa đơn khách sạn và chi phí khác")
        popup.configure(bg=CARD)
        tk.Label(
            popup,
            text="Nhập khách sạn / chi phí khác. Mặc định nhóm TINH. "
            "Xác nhận: đóng và thêm vào cuối xem trước. Đóng: lưu nháp, chưa thêm.",
            bg=CARD, fg=INK, justify="left", wraplength=760,
        ).pack(anchor="w", padx=10, pady=(8, 4))
        self.manual_grid = tk.Frame(popup, bg="#A8B8D0", bd=1, relief="solid")
        self.manual_grid.pack(anchor="w", padx=10, pady=4)
        self._manual_error_var = tk.StringVar(value="")
        tk.Label(
            popup, textvariable=self._manual_error_var, bg=CARD, fg=SKIP_REASON_FG,
            font=("TkDefaultFont", 9, "bold"), justify="left", anchor="w", wraplength=760,
        ).pack(anchor="w", padx=10)
        self._build_manual_header()
        self.add_manual_row()
        buttons = tk.Frame(popup, bg=CARD)
        buttons.pack(anchor="w", padx=10, pady=(2, 10))
        tk.Button(
            buttons, text="Thêm dòng", command=self.add_manual_row,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=10, pady=3,
        ).pack(side="left")
        tk.Button(
            buttons, text="Xác nhận", command=self.confirm_manual,
            bg=GOOD_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=3,
        ).pack(side="left", padx=8)
        tk.Button(
            buttons, text="Đóng", command=lambda: self._hide_popup(popup),
            bg=SAVE_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=3,
        ).pack(side="left", padx=8)
        popup.protocol("WM_DELETE_WINDOW", lambda: self._hide_popup(popup))
        self._manual_popup = popup
        self._fit_manual_popup()
        place_popup(popup, self)

    def _fit_manual_popup(self):
        popup = getattr(self, "_manual_popup", None)
        if popup is None:
            return
        try:
            if not popup.winfo_exists():
                return
        except tk.TclError:
            return
        popup.update_idletasks()
        width = popup.winfo_reqwidth() + 8
        height = popup.winfo_reqheight() + 8
        try:
            import ctypes
            from ctypes import wintypes

            class RECT(ctypes.Structure):
                _fields_ = (
                    ("left", wintypes.LONG),
                    ("top", wintypes.LONG),
                    ("right", wintypes.LONG),
                    ("bottom", wintypes.LONG),
                )

            work = RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work), 0)
            max_w = max(640, work.right - work.left - 40)
            max_h = max(280, work.bottom - work.top - 80)
            width = min(width, max_w)
            height = min(height, max_h)
        except Exception:
            pass
        popup.geometry("%dx%d" % (width, height))
        popup.minsize(width, min(height, 160))

    def _refresh_manual_button(self):
        if getattr(self, "manual_btn", None) is None:
            return
        count = 0
        for widgets in self._manual_widgets:
            if widgets["date"].get().strip() or widgets["description"].get().strip():
                count += 1
            else:
                for entry in widgets["amounts"].values():
                    if entry.get().strip():
                        count += 1
                        break
        self.manual_btn.configure(text="Chi phí khác (%s)" % count)

    def open_attach(self):
        if not self._setup_is_done():
            self.log("Hãy hoàn tất Cấu hình trước.")
            self.open_settings()
            return
        self._open_attach_popup()

    def _open_attach_popup(self):
        popup = self._attach_popup
        if popup is not None:
            try:
                if popup.winfo_exists():
                    popup.deiconify()
                    popup.lift()
                    self._fit_attach_popup()
                    place_popup(popup, self)
                    return
            except tk.TclError:
                pass
        popup = tk.Toplevel(self)
        popup.title("Đính kèm hóa đơn / giấy đi đường")
        popup.configure(bg=CARD)
        tk.Label(
            popup,
            text="Chọn vùng rồi Thêm file (chọn nhiều file một lần). PDF và ảnh jpg/png. "
            "Xác nhận: nối vào cuối Report PDF của đúng vùng. Đóng: giữ nháp, chưa nối khi xuất.",
            bg=CARD, fg=INK, justify="left", wraplength=720,
        ).pack(anchor="w", padx=10, pady=(8, 4))
        bar = tk.Frame(popup, bg=CARD)
        bar.pack(anchor="w", padx=10, pady=4)
        tk.Label(bar, text="Vùng", bg=CARD, fg=INK).pack(side="left")
        self._attach_tag_var = tk.StringVar(value=self._default_manual_tag())
        self._attach_tag_combo = ttk.Combobox(
            bar, textvariable=self._attach_tag_var, values=self._group_choices(),
            state="readonly", width=12,
        )
        self._attach_tag_combo.pack(side="left", padx=8)
        tk.Button(
            bar, text="Thêm file...", command=self._pick_attach_files,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=10, pady=3,
        ).pack(side="left")
        header = tk.Frame(popup, bg="#C5D4F0")
        header.pack(fill="x", padx=10, pady=(6, 0))
        tk.Label(header, text="Vùng", bg="#C5D4F0", fg=INK, width=14, anchor="w").pack(side="left", padx=4, pady=4)
        tk.Label(header, text="Tên file", bg="#C5D4F0", fg=INK, width=52, anchor="w").pack(side="left", padx=4, pady=4)
        wrap = tk.Frame(popup, bg=PANEL)
        wrap.pack(fill="both", expand=True, padx=10, pady=4)
        canvas = tk.Canvas(wrap, bg=PANEL, highlightthickness=0, height=8 * 28)
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=canvas.yview)
        body = tk.Frame(canvas, bg=PANEL)
        body.bind("<Configure>", lambda _e, c=canvas: c.configure(scrollregion=c.bbox("all")))
        window = canvas.create_window((0, 0), window=body, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        canvas.bind("<Configure>", lambda e, c=canvas, w=window: c.itemconfigure(w, width=e.width))
        self._attach_list_body = body
        self._attach_list_canvas = canvas
        buttons = tk.Frame(popup, bg=CARD)
        buttons.pack(anchor="w", padx=10, pady=(2, 10))
        tk.Button(
            buttons, text="Xác nhận", command=self.confirm_attach,
            bg=GOOD_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=3,
        ).pack(side="left")
        tk.Button(
            buttons, text="Đóng", command=lambda: self._hide_popup(popup),
            bg=SAVE_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=3,
        ).pack(side="left", padx=8)
        popup.protocol("WM_DELETE_WINDOW", lambda: self._hide_popup(popup))
        self._attach_popup = popup
        self._rebuild_attach_list()
        self._fit_attach_popup()
        place_popup(popup, self)

    def _fit_attach_popup(self):
        popup = getattr(self, "_attach_popup", None)
        if popup is None:
            return
        try:
            if not popup.winfo_exists():
                return
        except tk.TclError:
            return
        popup.update_idletasks()
        width = max(popup.winfo_reqwidth() + 8, 640)
        height = popup.winfo_reqheight() + 8
        try:
            import ctypes
            from ctypes import wintypes

            class RECT(ctypes.Structure):
                _fields_ = (
                    ("left", wintypes.LONG),
                    ("top", wintypes.LONG),
                    ("right", wintypes.LONG),
                    ("bottom", wintypes.LONG),
                )

            work = RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(work), 0)
            max_w = max(640, work.right - work.left - 40)
            max_h = max(280, work.bottom - work.top - 80)
            width = min(width, max_w)
            height = min(height, max_h)
        except Exception:
            pass
        popup.geometry("%dx%d" % (width, height))
        popup.minsize(560, 220)

    def _refresh_attach_button(self):
        if getattr(self, "attach_btn", None) is None:
            return
        count = len(self._committed_attach)
        if count:
            self.attach_btn.configure(text="Đính kèm (%s)" % count)
        else:
            self.attach_btn.configure(text="Đính kèm")

    def _rebuild_attach_list(self):
        body = getattr(self, "_attach_list_body", None)
        if body is None:
            return
        try:
            if not body.winfo_exists():
                return
        except tk.TclError:
            return
        for child in body.winfo_children():
            child.destroy()
        for index, item in enumerate(self._attach_draft):
            row = tk.Frame(body, bg=PANEL)
            row.pack(fill="x", pady=1)
            tk.Label(row, text=item["tag"], bg=PANEL, fg=INK, width=14, anchor="w").pack(side="left", padx=4)
            tk.Label(row, text=item["name"], bg=PANEL, fg=INK, width=52, anchor="w").pack(side="left", padx=4)
            tk.Button(
                row, text="−", command=lambda i=index: self._remove_attach_draft(i),
                bg=DANGER_BTN, fg="#FFFFFF", relief="flat", width=2, padx=2, pady=0,
                font=("TkDefaultFont", 9, "bold"), cursor="hand2",
                activebackground="#C0392B", activeforeground="#FFFFFF",
            ).pack(side="left", padx=4)
        canvas = getattr(self, "_attach_list_canvas", None)
        if canvas is not None:
            canvas.update_idletasks()
            bbox = canvas.bbox("all")
            canvas.configure(scrollregion=bbox if bbox else (0, 0, 0, 0))

    def _remove_attach_draft(self, index):
        if 0 <= index < len(self._attach_draft):
            del self._attach_draft[index]
            self._rebuild_attach_list()

    def _pick_attach_files(self):
        tag = self._attach_tag_var.get().strip() or self._default_manual_tag()
        if tag not in self._group_choices():
            tag = self._default_manual_tag()
            self._attach_tag_var.set(tag)
        output = self.output_var.get().strip()
        initial = output if output and Path(output).is_dir() else str(APP_DIR)
        chosen = filedialog.askopenfilenames(
            parent=self._attach_popup or self,
            title="Chọn file đính kèm (PDF, jpg, png)",
            initialdir=initial,
            filetypes=(
                ("PDF và ảnh", "*.pdf *.jpg *.jpeg *.png"),
                ("PDF", "*.pdf"),
                ("Ảnh", "*.jpg *.jpeg *.png"),
                ("Tất cả", "*.*"),
            ),
        )
        if not chosen:
            return
        added = 0
        for raw in chosen:
            path = Path(raw)
            kind = core.attachment_kind(path)
            if kind is None:
                self.log("Bỏ file không hỗ trợ: %s" % path.name)
                continue
            self._attach_draft.append({
                "tag": tag,
                "path": str(path),
                "name": path.name,
            })
            added += 1
        if added:
            self._rebuild_attach_list()
            self._fit_attach_popup()
            self.log("Đã thêm %s file đính kèm vào nhóm %s (nháp)." % (added, tag))

    def confirm_attach(self):
        self._committed_attach = [dict(item) for item in self._attach_draft]
        self._refresh_attach_button()
        popup = getattr(self, "_attach_popup", None)
        self._hide_popup(popup)
        if self._committed_attach:
            self.log("Đã xác nhận %s file đính kèm. Sẽ nối vào cuối Report PDF khi xuất." % len(self._committed_attach))
        else:
            self.log("Không có file đính kèm. Report PDF chỉ gồm trang dịch vụ.")

    def _make_preview_panel(self, parent, column, title, date_label, desc_label, allowance_label):
        panel = tk.LabelFrame(
            parent, text=" %s    0 " % title, bg=CARD, fg=MONEY_FG,
            font=("TkDefaultFont", 10, "bold"), padx=4, pady=2,
        )
        panel.grid(row=0, column=column, sticky="nsew", padx=3)
        parent.rowconfigure(0, weight=1)
        header = tk.Frame(panel, bg=CARD)
        header.pack(fill="x")
        header.columnconfigure(1, weight=1)
        tk.Label(header, text=date_label, bg=CARD, fg=INK, width=11, anchor="w").grid(
            row=0, column=0, sticky="w", padx=1,
        )
        tk.Label(header, text=desc_label, bg=CARD, fg=INK, anchor="w").grid(
            row=0, column=1, sticky="ew", padx=1,
        )
        tk.Label(header, text="Qua đêm", bg=CARD, fg=INK, width=7, anchor="e").grid(
            row=0, column=2, sticky="e", padx=1,
        )
        tk.Label(header, text=allowance_label, bg=CARD, fg=INK, width=12, anchor="e").grid(
            row=0, column=3, sticky="e", padx=1,
        )
        tk.Label(header, text="", bg=CARD, width=3).grid(
            row=0, column=4, sticky="e", padx=(4, 2),
        )
        wrap = tk.Frame(panel, bg=PANEL)
        wrap.pack(fill="x")
        canvas_h = PREVIEW_VISIBLE_ROWS * PREVIEW_ROW_PX
        canvas = tk.Canvas(wrap, bg=PANEL, highlightthickness=0, height=canvas_h)
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=canvas.yview)
        body = tk.Frame(canvas, bg=PANEL)
        body.bind("<Configure>", lambda _e, c=canvas: c.configure(scrollregion=c.bbox("all")))
        window = canvas.create_window((0, 0), window=body, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="x", expand=True)
        scroll.pack(side="right", fill="y")
        canvas.bind("<Configure>", lambda e, c=canvas, w=window: c.itemconfigure(w, width=e.width))
        return {"panel": panel, "body": body, "canvas": canvas, "wrap": wrap}

    def _manual_column_specs(self):
        cols = self.entry_columns
        specs = [
            {"key": "nhom", "text": "Nhóm", "px": 78},
            {"key": "date", "text": cols["date"], "px": 96},
            {"key": "desc", "text": cols["description"], "px": 150},
            {"key": "invoice", "text": "Số hóa đơn", "px": 170},
        ]
        for amount in cols["amounts"]:
            specs.append({
                "key": "amt%s" % amount["column"],
                "text": amount["label"],
                "px": 108,
                "column": amount["column"],
            })
        specs.append({"key": "del", "text": "", "px": 64})
        return specs

    def _manual_cell(self, row, column, px, height=28, bg=PANEL):
        cell = tk.Frame(
            self.manual_grid, width=px, height=height, bg=bg,
            highlightbackground="#A8B8D0", highlightthickness=1,
        )
        cell.grid(row=row, column=column, sticky="nsew")
        cell.grid_propagate(False)
        self.manual_grid.grid_columnconfigure(column, minsize=px, weight=0)
        return cell

    def _build_manual_header(self):
        for child in self.manual_grid.winfo_children():
            child.destroy()
        self._manual_widgets = []
        self._manual_money_errors = {}
        specs = self._manual_column_specs()
        for index, spec in enumerate(specs):
            cell = self._manual_cell(0, index, spec["px"], height=46, bg="#C5D4F0")
            tk.Label(
                cell, text=spec["text"], bg="#C5D4F0", fg=INK,
                wraplength=max(spec["px"] - 8, 40), justify="center",
                anchor="center", font=("TkDefaultFont", 8, "bold"),
            ).pack(fill="both", expand=True, padx=2, pady=2)

    def _retitle_city(self):
        location = core.normalize_location(self.location_var.get()) or "HCM/HN"
        self.city_label_var.set("Ngày cuối (%s)" % location)
        self._refresh_preview_totals()

    def _apply_icon(self):
        icon = self.paths["icon"]
        if not icon.exists():
            return
        try:
            if sys.platform == "win32":
                import ctypes
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TaKebong.AutoClaim")
            if icon.suffix.lower() == ".ico":
                self.iconbitmap(str(icon))
            else:
                image = tk.PhotoImage(file=str(icon))
                self._icon_image = image
                self.iconphoto(True, image)
        except Exception:
            return

    def browse(self, variable):
        chosen = filedialog.askdirectory(parent=self, initialdir=variable.get() or str(APP_DIR))
        if chosen:
            variable.set(chosen)

    def browse_template(self):
        chosen = filedialog.askopenfilename(
            parent=self,
            title="Chọn file claim cũ để lấy thông tin",
            initialdir=str(APP_DIR),
            filetypes=(("Excel", "*.xlsx *.xlsm"), ("Tất cả", "*.*")),
        )
        if not chosen:
            return
        if not core.template_has_claim_sheet(chosen):
            self.popup("Template không hợp lệ", "File không có sheet MTVN-Period expenses.", confirm=False)
            return
        # File cũ chỉ để lấy thông tin cá nhân, app vẫn dùng form chuẩn cạnh app.
        try:
            fields = core.template_personal_fields(chosen)
        except Exception:
            fields = {}
        self._fill_from_template(fields, {
            "STAFF_NAME_VI": self.staff_vi_var, "STAFF_NAME_EN": self.staff_en_var,
            "EMP_CODE": self.emp_code_var, "ACCOUNT": self.account_var,
            "BANK": self.bank_var, "BRANCH": self.branch_var,
        }, Path(chosen).name)
        self.refresh_highlights()

    def _fill_from_template(self, fields, variables, name):
        """Điền các ô Cấu hình từ file mẫu vừa chọn; ô file không có thì giữ nguyên để điền tay."""
        filled = 0
        for key, variable in variables.items():
            if fields.get(key):
                variable.set(fields[key])
                filled += 1
        note = "%s: đã điền %s/%s ô." % (name, filled, len(variables))
        if filled < len(variables):
            note += " Ô còn lại không có trong file, điền tay."
        self.log(note + " Bấm Lưu để dùng.")

    def current_settings(self):
        return {
            "LOCATION": self.location_var.get().strip().upper(),
            "SOURCE_DIR": self.source_var.get().strip(),
            "OUTPUT_DIR": self.output_var.get().strip(),
            "ALLOWANCE": str(core.parse_allowance(self.allowance_var.get()) or self.allowance_var.get().strip()),
            "OVERNIGHT": str(core.parse_allowance(self.overnight_var.get()) or self.overnight_var.get().strip()),
            "SETUP_DONE": self.settings.get("SETUP_DONE", ""),
            "STAFF_NAME": core.format_staff_name(self.staff_vi_var.get(), self.staff_en_var.get()),
            "STAFF_NAME_VI": self.staff_vi_var.get().strip(),
            "STAFF_NAME_EN": self.staff_en_var.get().strip(),
            "EMP_CODE": self.emp_code_var.get().strip(),
            "ACCOUNT": self.account_var.get().strip(),
            "BANK": self.bank_var.get().strip(),
            "BRANCH": self.branch_var.get().strip(),
            "PDF_DATE_FORMAT": core.normalize_pdf_date_format(self.pdf_date_format_var.get()),
            "OT_REQUEST_BY": self.ot_by_var.get().strip(),
            "OT_POSITION": self.ot_position_var.get().strip(),
            "OT_DEPARTMENT": self.ot_department_var.get().strip(),
            "OT_MANAGER": self.ot_manager_var.get().strip(),
            "OT_OUTPUT_DIR": self.ot_output_var.get().strip(),
            "OT_TEMPLATE": str(self.paths["ot_template"]),
            "OT_WINDOW_START": self.ot_window_start_var.get().strip(),
            "OT_WINDOW_END": self.ot_window_end_var.get().strip(),
            "OT_HOLIDAYS": self.ot_holidays_var.get().strip(),
            "OT_MAKEUP_WORK": self.ot_makeup_var.get().strip(),
        }

    def problems(self):
        return core.field_problems(
            self.location_var.get(),
            self.source_var.get(),
            self.output_var.get(),
            self.allowance_var.get(),
            self.scope_var.get(),
            self.city_date_var.get(),
            self.province_date_var.get(),
            self.overnight_var.get(),
        )

    def refresh_highlights(self):
        bad = self.problems()
        pairs = [
            (getattr(self, "city_date_entry", None), "city_date"),
            (getattr(self, "province_date_entry", None), "province_date"),
        ]
        if getattr(self, "location_entry", None) is not None:
            pairs.extend((
                (self.location_entry, "location"),
                (self.source_entry, "source"),
                (self.output_entry, "output"),
                (self.allowance_entry, "allowance"),
                (self.overnight_entry, "overnight"),
            ))
            if "template" in bad:
                for entry in (
                    getattr(self, "staff_vi_entry", None),
                    getattr(self, "staff_en_entry", None),
                    getattr(self, "emp_entry", None),
                    getattr(self, "account_entry", None),
                    getattr(self, "bank_entry", None),
                    getattr(self, "branch_entry", None),
                ):
                    if entry is not None:
                        pairs.append((entry, "template"))
        for entry, key in pairs:
            if entry is None:
                continue
            entry.configure(bg=BAD_BG if key in bad else ENTRY_BG)

    def prefill_dates(self):
        output = self.output_var.get().strip()
        location = core.normalize_location(self.location_var.get()) or "HCM"
        city = core.last_claim_date(output, location)
        province = core.last_claim_date(output, "TINH")
        self.city_date_var.set(city.strftime("%d/%m/%Y") if city else "")
        self.province_date_var.set(province.strftime("%d/%m/%Y") if province else "")
        if city or province:
            self.log("Đã điền ngày claim cuối từ thư mục kết quả.")
        else:
            self.log("Không thấy lịch sử claim. Hãy nhập ngày dd/mm/yyyy.")

    def _setup_form_problems(self):
        bad = set()
        if not core.normalize_location(self.location_var.get()):
            bad.add("location")
        source = self.source_var.get().strip()
        if not source or not Path(source).is_dir():
            bad.add("source")
        output = self.output_var.get().strip()
        if not output or (Path(output).exists() and not Path(output).is_dir()):
            bad.add("output")
        if core.parse_allowance(self.allowance_var.get()) is None:
            bad.add("allowance")
        if core.parse_allowance(self.overnight_var.get()) is None:
            bad.add("overnight")
        personal_ok = core.personal_fields_complete(
            self.staff_vi_var.get(), self.staff_en_var.get(), self.emp_code_var.get(),
            self.account_var.get(), self.bank_var.get(), self.branch_var.get(),
        )
        if not personal_ok or not self.paths["template"].is_file():
            bad.add("template")
        return bad

    def _ot_settings_problems(self):
        """OT fields that should not block first-run claim save unless they are invalid."""
        bad = set()
        if ot.parse_clock(self.ot_window_start_var.get()) is None:
            bad.add("ot_window_start")
        if ot.parse_clock(self.ot_window_end_var.get()) is None:
            bad.add("ot_window_end")
        output = self.ot_output_var.get().strip()
        if output and Path(output).exists() and not Path(output).is_dir():
            bad.add("ot_output")
        _dates, holiday_bad = ot.parse_date_list(self._holiday_raw())
        if holiday_bad:
            bad.add("ot_holidays")
        makeup = self.ot_makeup_var.get().strip()
        if makeup:
            _makeup, makeup_bad = ot.parse_date_list(makeup)
            if makeup_bad:
                bad.add("ot_makeup")
        return bad

    def _paint_ot_settings(self, bad):
        pairs = (
            (getattr(self, "ot_window_start_entry", None), "ot_window_start"),
            (getattr(self, "ot_window_end_entry", None), "ot_window_end"),
            (getattr(self, "ot_output_entry", None), "ot_output"),
            (getattr(self, "ot_makeup_entry", None), "ot_makeup"),
        )
        for entry, key in pairs:
            if entry is None:
                continue
            entry.configure(bg=BAD_BG if key in bad else ENTRY_BG)
        box = getattr(self, "_ot_holiday_box", None)
        if box is not None:
            try:
                box.configure(bg=BAD_BG if "ot_holidays" in bad else ENTRY_BG)
            except tk.TclError:
                pass

    def save_settings(self):
        try:
            self._commit_settings()
        except Exception as exc:
            detail = "".join(traceback.format_exception_only(type(exc), exc)).strip()
            self.log("Không lưu được cấu hình: %s" % detail)
            self.popup("Không lưu được", detail, confirm=False)

    def _commit_settings(self):
        dates, holiday_bad = ot.parse_date_list(self._holiday_raw())
        if not holiday_bad:
            self.ot_holidays_var.set(ot.format_date_list(dates))
        bad = self._setup_form_problems()
        self.refresh_highlights()
        if getattr(self, "location_entry", None) is not None:
            for entry, key in (
                (self.location_entry, "location"),
                (self.source_entry, "source"),
                (self.output_entry, "output"),
                (self.allowance_entry, "allowance"),
                (self.overnight_entry, "overnight"),
            ):
                entry.configure(bg=BAD_BG if key in bad else ENTRY_BG)
            template_bad = "template" in bad
            for entry in (
                getattr(self, "staff_vi_entry", None), getattr(self, "staff_en_entry", None),
                getattr(self, "emp_entry", None), getattr(self, "account_entry", None),
                getattr(self, "bank_entry", None), getattr(self, "branch_entry", None),
            ):
                if entry is not None:
                    entry.configure(bg=BAD_BG if template_bad else ENTRY_BG)
        ot_bad = self._ot_settings_problems()
        self._paint_ot_settings(ot_bad)
        if bad:
            if "template" in bad:
                self.log("Chưa lưu. Điền đủ tên Việt + tên Anh / mã NV / STK / ngân hàng / chi nhánh, hoặc lấy thông tin từ file cũ.")
            else:
                self.log("Chưa lưu. Ô tô đỏ cần sửa (khu vực, thư mục PDF, thư mục kết quả, hoặc tiền).")
            return
        if ot_bad:
            self.log("Chưa lưu. Phần OT Claim có ô tô đỏ (khung giờ HH:MM hoặc ngày lễ/làm bù).")
            return
        issue = ot.template_issue(self.paths["ot_template"])
        if issue:
            self.popup("Mẫu OT", issue, confirm=False)
            self.log(issue)
            return
        # Ghi thông tin vào 2 form chuẩn cạnh app; hiện khung Processing trong lúc ghi.
        self._set_wait_cursor(True)
        try:
            core.apply_personal_fields(
                self.paths["template"],
                core.format_staff_name(self.staff_vi_var.get(), self.staff_en_var.get()),
                self.emp_code_var.get(),
                self.account_var.get(), self.bank_var.get(), self.branch_var.get(),
            )
            ot.apply_template_fields(self.paths["ot_template"], {
                "OT_REQUEST_BY": self.ot_by_var.get(), "OT_POSITION": self.ot_position_var.get(),
                "OT_DEPARTMENT": self.ot_department_var.get(), "OT_MANAGER": self.ot_manager_var.get(),
            })
        except Exception as exc:
            self.log("Không cập nhật được template: %s" % exc)
            self.popup("Lỗi template", "Không ghi được vào file template (file đang mở?).\n%s" % exc, confirm=False)
            return
        finally:
            self._set_wait_cursor(False)
        payload = self.current_settings()
        payload["SETUP_DONE"] = "1"
        self.settings = core.save_settings(self.paths["settings"], payload)
        self._refresh_template_status()
        self._apply_action_lock()
        self._refresh_ot_identity()
        box = getattr(self, "_ot_holiday_box", None)
        if box is not None:
            try:
                if box.winfo_exists():
                    box.delete("1.0", "end")
                    box.insert("1.0", self.ot_holidays_var.get().replace(";", "\n"))
            except tk.TclError:
                pass
        self.log("Đã lưu cấu hình và cập nhật thông tin vào Template_Claim.xlsx, OT Form.docx.")
        self.refresh_highlights()
        self._take_settings_snapshot()
        popup = self._settings_popup
        if popup is not None:
            self._arm_settings_modal(popup)
            if self._setup_is_done():
                self._hide_popup(popup)
        self.popup(
            "Đã lưu",
            "Đã lưu cấu hình và cập nhật thông tin vào file template:\n"
            "• Template_Claim.xlsx: tên, mã NV, STK, ngân hàng, chi nhánh\n"
            "• OT Form.docx: người làm, chức danh, phòng, người duyệt",
            confirm=False,
        )

    def log(self, message):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _scan_signature(self):
        return (
            self.location_var.get().strip().upper(),
            self.source_var.get().strip(),
            self.scope_var.get().strip(),
            self.city_date_var.get().strip(),
            self.province_date_var.get().strip(),
            core.normalize_pdf_date_format(self.pdf_date_format_var.get()),
        )

    def _group_choices(self):
        location = core.normalize_location(self.location_var.get()) or "HCM"
        scope = self.scope_var.get().strip()
        if scope == "1":
            return [location]
        if scope == "2":
            return ["TINH"]
        return [location, "TINH"]

    def _default_manual_tag(self):
        choices = self._group_choices()
        if "TINH" in choices:
            return "TINH"
        return choices[0]

    def _clear_preview_rows(self):
        for widgets in self._preview_rows:
            widgets["frame"].destroy()
        self._preview_rows = []
        self._refresh_preview_totals()

    def _invalidate_preview(self):
        if self._claim_lock or self._preview is None:
            return
        self._preview = None
        self._fill_preview({})
        if not self._busy and getattr(self, "confirm_btn", None) is not None:
            self.confirm_btn.configure(state="disabled")
        self.log("Đã xóa xem trước PDF vì cấu hình quét đã đổi. Bấm Chạy lại.")

    def _refresh_group_choices(self):
        choices = self._group_choices()
        default = self._default_manual_tag()
        if self._manual_widgets:
            for widgets in self._manual_widgets:
                menu = widgets["option"]["menu"]
                menu.delete(0, "end")
                if widgets["tag"].get() not in choices:
                    widgets["tag"].set(default)
                for choice in choices:
                    menu.add_command(label=choice, command=lambda value=choice, var=widgets["tag"]: var.set(value))
        combo = getattr(self, "_attach_tag_combo", None)
        if combo is not None:
            try:
                if combo.winfo_exists():
                    combo.configure(values=choices)
                    if self._attach_tag_var.get() not in choices:
                        self._attach_tag_var.set(default)
            except tk.TclError:
                pass
        changed = False
        for item in self._attach_draft:
            if item["tag"] not in choices:
                item["tag"] = default
                changed = True
        if changed:
            self._rebuild_attach_list()

    def add_manual_row(self):
        choices = self._group_choices()
        specs = self._manual_column_specs()
        grid_row = len(self._manual_widgets) + 1
        tag_var = tk.StringVar(value=self._default_manual_tag())

        nhom_cell = self._manual_cell(grid_row, 0, specs[0]["px"])
        option = tk.OptionMenu(nhom_cell, tag_var, *choices)
        option.configure(bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", highlightthickness=0)
        option.pack(fill="both", expand=True)

        date_cell = self._manual_cell(grid_row, 1, specs[1]["px"])
        date_entry = tk.Entry(date_cell, bg=ENTRY_BG, relief="flat", justify="center")
        date_entry.pack(side="left", fill="both", expand=True, padx=1, pady=1)
        date_btn = tk.Button(
            date_cell, text="▾", bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=2, pady=0,
        )
        date_btn.configure(command=lambda e=date_entry, b=date_btn: self._open_calendar(anchor=b, entry=e))
        date_btn.pack(side="right", padx=(0, 1), pady=1)

        desc_cell = self._manual_cell(grid_row, 2, specs[2]["px"])
        desc_entry = tk.Entry(desc_cell, bg=ENTRY_BG, relief="flat")
        desc_entry.pack(fill="both", expand=True, padx=1, pady=1)

        invoice_cell = self._manual_cell(grid_row, 3, specs[3]["px"])
        invoice_entry = tk.Entry(invoice_cell, bg=ENTRY_BG, relief="flat", width=1)
        invoice_entry.pack(side="left", fill="both", expand=True, padx=1, pady=1)
        no_invoice_var = tk.BooleanVar(invoice_cell, value=False)
        no_invoice_check = tk.Checkbutton(
            invoice_cell, text="Không HĐ", variable=no_invoice_var,
            bg=PANEL, activebackground=PANEL, selectcolor=SELECT,
            font=("TkDefaultFont", 8), padx=0, pady=0,
        )
        no_invoice_check.pack(side="right", padx=(0, 1))

        def _toggle_no_invoice(*_args, entry=invoice_entry, var=no_invoice_var):
            # Tích Không HĐ: xóa và khóa ô số hóa đơn, giống bản web.
            if var.get():
                entry.delete(0, "end")
                entry.configure(state="disabled", disabledbackground=ENTRY_BG)
            else:
                entry.configure(state="normal", bg=ENTRY_BG)

        no_invoice_var.trace_add("write", _toggle_no_invoice)

        amounts = {}
        amount_cells = []
        col_index = 4
        for amount in self.entry_columns["amounts"]:
            cell = self._manual_cell(grid_row, col_index, specs[col_index]["px"])
            entry = tk.Entry(cell, bg=ENTRY_BG, relief="flat", justify="right")
            entry.pack(fill="both", expand=True, padx=1, pady=1)
            self._bind_manual_money(entry, amount["label"])
            amounts[amount["column"]] = entry
            amount_cells.append(cell)
            col_index += 1

        del_cell = self._manual_cell(grid_row, col_index, specs[-1]["px"])
        widgets = {
            "grid_row": grid_row,
            "tag": tag_var,
            "option": option,
            "date": date_entry,
            "description": desc_entry,
            "invoice": invoice_entry,
            "no_invoice": no_invoice_var,
            "amounts": amounts,
            "shells": [nhom_cell, date_cell, desc_cell, invoice_cell] + amount_cells + [del_cell],
        }
        delete_btn = tk.Button(
            del_cell, text="Xóa", command=lambda item=widgets: self.remove_manual_row(item),
            bg=DANGER_BTN, fg="#FFFFFF", relief="flat", highlightthickness=0,
        )
        delete_btn.pack(fill="both", expand=True)
        widgets["delete"] = delete_btn
        self._manual_widgets.append(widgets)
        self._refresh_manual_button()
        self._fit_manual_popup()

    def _bind_manual_money(self, entry, label):
        """Ô tiền Chi phí khác. Gõ số: tự chèn dấu nghìn. Dán hoặc rời ô: kiểm tra ngay.

        Tiền dán từ hóa đơn (1,234,567 đ / 1.234.567,00) được đổi về số; sai thì tô đỏ
        và báo ngay trong popup, không đợi tới lúc Xác nhận.
        """
        entry._money_label = label

        def on_type(event):
            key = event.keysym
            if not (key.isdigit() or key.startswith("KP_") or key in ("BackSpace", "Delete")):
                return
            raw = entry.get()
            if not re.fullmatch(r"[\d.]*", raw):
                return
            formatted, cursor = core.format_money_edit(raw, entry.index("insert"))
            if formatted != raw:
                entry.delete(0, "end")
                entry.insert(0, formatted)
                entry.icursor(cursor)
            if entry in self._manual_money_errors:
                self._check_manual_money(entry)

        entry.bind("<KeyRelease>", on_type)
        entry.bind("<FocusOut>", lambda _e: self._check_manual_money(entry))
        entry.bind("<<Paste>>", lambda _e: entry.after_idle(lambda: self._check_manual_money(entry)))
        return entry

    def _check_manual_money(self, entry):
        try:
            raw = entry.get()
        except tk.TclError:
            return
        number, problem = core.parse_pasted_money(raw)
        if number is not None:
            formatted = core.format_money(number)
            if formatted != raw:
                entry.delete(0, "end")
                entry.insert(0, formatted)
        if problem:
            entry.configure(bg=BAD_BG)
            self._manual_money_errors[entry] = problem
        else:
            entry.configure(bg=ENTRY_BG)
            self._manual_money_errors.pop(entry, None)
        self._manual_error_var.set("\n".join(self._manual_money_lines()))

    def _manual_money_lines(self):
        lines = []
        for index, widgets in enumerate(self._manual_widgets, start=1):
            for entry in widgets["amounts"].values():
                problem = self._manual_money_errors.get(entry)
                if problem:
                    lines.append("Dòng %s – %s: \"%s\" %s." % (
                        index, entry._money_label, entry.get().strip(), problem,
                    ))
        return lines

    def _relayout_manual_rows(self):
        for index, widgets in enumerate(self._manual_widgets):
            grid_row = index + 1
            widgets["grid_row"] = grid_row
            for column, shell in enumerate(widgets["shells"]):
                shell.grid(row=grid_row, column=column, sticky="nsew")

    def remove_manual_row(self, widgets):
        if widgets in self._manual_widgets:
            self._manual_widgets.remove(widgets)
        for entry in widgets.get("amounts", {}).values():
            self._manual_money_errors.pop(entry, None)
        self._manual_error_var.set("\n".join(self._manual_money_lines()))
        for shell in widgets.get("shells", []):
            shell.destroy()
        if not self._manual_widgets:
            self.add_manual_row()
        else:
            self._relayout_manual_rows()
        self._refresh_manual_button()
        self._fit_manual_popup()

    def confirm_manual(self):
        rows, errors = self._manual_rows_for_export()
        self._manual_error_var.set("\n".join(errors))
        if errors:
            for line in errors:
                self.log(line)
            return
        self._committed_manual = rows
        popup = getattr(self, "_manual_popup", None)
        self._hide_popup(popup)
        groups = self._preview["groups"] if self._preview else {}
        self._fill_preview(groups, keep_edits=True)
        if rows:
            self.log("Đã thêm %s dòng chi phí khác vào cuối xem trước." % len(rows))
        else:
            self.log("Không có dòng chi phí khác hợp lệ để thêm vào xem trước.")

    def _manual_preview_amount_text(self, item):
        amounts = item.get("amounts") or {}
        if not amounts:
            return ""
        return core.format_money(sum(amounts.values()))

    def _manual_rows_for_export(self):
        rows = []
        errors = []
        for index, widgets in enumerate(self._manual_widgets, start=1):
            date_text = widgets["date"].get().strip()
            description = widgets["description"].get().strip()
            invoice = widgets["invoice"].get().strip()
            no_invoice = bool(widgets["no_invoice"].get())
            amounts = {}
            filled = False
            bad = False
            for column, entry in widgets["amounts"].items():
                text = entry.get().strip()
                if not text:
                    entry.configure(bg=ENTRY_BG)
                    self._manual_money_errors.pop(entry, None)
                    continue
                filled = True
                number, problem = core.parse_pasted_money(text)
                if number is None:
                    entry.configure(bg=BAD_BG)
                    self._manual_money_errors[entry] = problem
                    bad = True
                else:
                    self._manual_money_errors.pop(entry, None)
                    entry.configure(bg=ENTRY_BG)
                    amounts[column] = number
            if not date_text and not description and not filled and not invoice and not no_invoice:
                widgets["date"].configure(bg=ENTRY_BG)
                widgets["invoice"].configure(bg=ENTRY_BG)
                continue
            parsed = core.parse_claim_date(date_text) if date_text else None
            if parsed is None:
                widgets["date"].configure(bg=BAD_BG)
                bad = True
            else:
                widgets["date"].configure(bg=ENTRY_BG)
            invoice_missing = not no_invoice and not invoice
            widgets["invoice"].configure(bg=BAD_BG if invoice_missing else ENTRY_BG)
            if bad:
                errors.append("Dòng tay %s: ngày hoặc số tiền không hợp lệ." % index)
                errors.extend(
                    line for line in self._manual_money_lines()
                    if line.startswith("Dòng %s –" % index)
                )
            if invoice_missing:
                errors.append("Dòng tay %s: nhập số hóa đơn hoặc tích Không HĐ." % index)
            if bad or invoice_missing:
                continue
            rows.append({
                "manual": True,
                "tag": widgets["tag"].get(),
                "date": parsed.strftime("%d/%m/%Y"),
                "description": description,
                "invoice": "" if no_invoice else invoice,
                "no_invoice": no_invoice,
                "amounts": amounts,
            })
        return rows, errors

    def _pack_preview_row(self, body, tag, item, is_tinh=False, extra=False, prior=None):
        default_allowance = self.allowance_var.get().strip() or core.DEFAULT_ALLOWANCE
        row_bg = "#E8EEF8" if extra else PANEL
        if extra:
            description = item.get("description") or ""
            editable = False
            amount_text = self._manual_preview_amount_text(item)
        else:
            if is_tinh:
                description = "%s - %s" % (item["company"], item["state"])
            else:
                description = item["company"]
            editable = item.get("company") != "N/A"
            amount_text = core.format_money(default_allowance) if editable else ""
            if prior and editable:
                amount_text = prior.get("amount", amount_text)
        overnight_on = bool(prior and prior.get("overnight") and not extra)
        row = tk.Frame(body, bg=row_bg)
        row.pack(fill="x", pady=1)
        row.columnconfigure(1, weight=1)
        tk.Label(row, text=item["date"], bg=row_bg, fg=INK, width=11, anchor="w").grid(
            row=0, column=0, sticky="w", padx=1,
        )
        tk.Label(row, text=description, bg=row_bg, fg=INK, width=1, anchor="w").grid(
            row=0, column=1, sticky="ew", padx=1,
        )
        overnight_flag = tk.BooleanVar(value=overnight_on)
        amount_var = tk.StringVar(value=amount_text)
        check = tk.Checkbutton(
            row, variable=overnight_flag, bg=row_bg, activebackground=row_bg,
            selectcolor=SELECT, state=("normal" if editable else "disabled"),
        )
        check.grid(row=0, column=2, sticky="e", padx=1)
        entry = tk.Entry(row, textvariable=amount_var, width=12, bg=ENTRY_BG, relief="flat", justify="right")
        entry.grid(row=0, column=3, sticky="e", padx=1)
        if extra:
            entry.configure(state="readonly", readonlybackground=ENTRY_BG)
        elif not editable:
            entry.configure(state="disabled")
            amount_var.set("")
        else:
            self._bind_money(entry)
        widgets = {
            "frame": row,
            "item": item,
            "tag": tag,
            "editable": editable,
            "extra": extra,
            "overnight": overnight_flag,
            "amount": amount_var,
            "entry": entry,
            "check": check,
            "_syncing": False,
        }
        minus = tk.Button(
            row, text="−", command=lambda w=widgets: self._remove_preview_row(w),
            bg=DANGER_BTN, fg="#FFFFFF", relief="flat", width=2, padx=2, pady=0,
            font=("TkDefaultFont", 9, "bold"), cursor="hand2",
            activebackground="#C0392B", activeforeground="#FFFFFF",
        )
        minus.grid(row=0, column=4, sticky="e", padx=(4, 2))
        widgets["minus"] = minus
        if editable:
            overnight_flag.trace_add(
                "write",
                lambda *_a, w=widgets: self._on_overnight_toggle(w),
            )
            amount_var.trace_add(
                "write",
                lambda *_a, w=widgets: self._on_preview_amount_edit(w),
            )
        self._preview_rows.append(widgets)

    def _fill_preview(self, groups, keep_edits=False):
        saved = {}
        if keep_edits:
            for widgets in self._preview_rows:
                item = widgets.get("item")
                if item is None or widgets.get("extra") or not widgets.get("editable"):
                    continue
                saved[id(item)] = {
                    "amount": widgets["amount"].get(),
                    "overnight": bool(widgets["overnight"].get()),
                }
        self._clear_preview_rows()
        used_panels = set()
        extra_panels = set()
        for tag in groups:
            meta = groups[tag]
            panel_key = "tinh" if tag == "TINH" else "city"
            body = self._preview_panels[panel_key]["body"]
            used_panels.add(panel_key)
            ordered = sorted(
                [item for item in meta["rows"] if not item.get("manual")],
                key=lambda item: datetime.strptime(item["date"], "%d/%m/%Y"),
            )
            for item in ordered:
                self._pack_preview_row(
                    body, tag, item, is_tinh=meta["is_tinh"], extra=False, prior=saved.get(id(item)),
                )
        for item in self._committed_manual:
            panel_key = "tinh" if item.get("tag") == "TINH" else "city"
            body = self._preview_panels[panel_key]["body"]
            used_panels.add(panel_key)
            extra_panels.add(panel_key)
            self._pack_preview_row(body, item.get("tag") or "TINH", item, extra=True)
        for panel_key in used_panels:
            canvas = self._preview_panels[panel_key]["canvas"]
            canvas.update_idletasks()
            canvas.configure(scrollregion=canvas.bbox("all"))
            if panel_key in extra_panels:
                canvas.yview_moveto(1.0)
        self._refresh_preview_totals()

    def _remove_preview_row(self, widgets):
        item = widgets.get("item")
        extra = widgets.get("extra") or (item or {}).get("manual")
        if extra:
            self._committed_manual = [row for row in self._committed_manual if row is not item]
        elif self._preview and item is not None:
            tag = widgets.get("tag")
            meta = (self._preview.get("groups") or {}).get(tag)
            if meta is not None:
                meta["rows"] = [row for row in meta["rows"] if row is not item]
        if widgets in self._preview_rows:
            self._preview_rows.remove(widgets)
        try:
            widgets["frame"].destroy()
        except tk.TclError:
            pass
        panel_key = "tinh" if widgets.get("tag") == "TINH" else "city"
        panel = self._preview_panels.get(panel_key)
        if panel is not None:
            canvas = panel["canvas"]
            canvas.update_idletasks()
            bbox = canvas.bbox("all")
            canvas.configure(scrollregion=bbox if bbox else (0, 0, 0, 0))
        self._refresh_preview_totals()

    def _format_total(self, value):
        return core.format_money(value) or "0"

    def _preview_row_amount(self, widgets):
        number = core.parse_allowance(widgets["amount"].get())
        return 0 if number is None else number

    def _refresh_preview_totals(self):
        city = 0
        tinh = 0
        for widgets in self._preview_rows:
            amount = self._preview_row_amount(widgets)
            if widgets.get("tag") == "TINH":
                tinh += amount
            else:
                city += amount
        city_panel = self._preview_panels.get("city")
        tinh_panel = self._preview_panels.get("tinh")
        location = core.normalize_location(self.location_var.get()) or "HCM/HN"
        if city_panel is not None:
            city_panel["panel"].configure(text=" %s    %s " % (location, self._format_total(city)))
        if tinh_panel is not None:
            tinh_panel["panel"].configure(text=" Ngoại thành    %s " % self._format_total(tinh))
        if self._preview_box is not None:
            self._preview_box.configure(
                text="%s    Tổng: %s " % (PREVIEW_CAPTION.rstrip(), self._format_total(city + tinh)),
            )

    def _on_overnight_toggle(self, widgets):
        if widgets.get("_syncing") or not widgets["editable"]:
            return
        widgets["_syncing"] = True
        try:
            if widgets["overnight"].get():
                widgets["amount"].set(
                    core.format_money(self.overnight_var.get().strip() or core.DEFAULT_OVERNIGHT),
                )
            else:
                widgets["amount"].set(
                    core.format_money(self.allowance_var.get().strip() or core.DEFAULT_ALLOWANCE),
                )
            widgets["entry"].configure(bg=ENTRY_BG)
        finally:
            widgets["_syncing"] = False
        self._refresh_preview_totals()

    def _on_preview_amount_edit(self, widgets):
        if widgets.get("_syncing") or not widgets["editable"]:
            return
        overnight = core.parse_allowance(self.overnight_var.get())
        current = core.parse_allowance(widgets["amount"].get())
        if widgets["overnight"].get() and (overnight is None or current != overnight):
            widgets["_syncing"] = True
            try:
                widgets["overnight"].set(False)
            finally:
                widgets["_syncing"] = False
        text = widgets["amount"].get().strip()
        if text and core.parse_allowance(text) is None:
            widgets["entry"].configure(bg=BAD_BG)
        else:
            widgets["entry"].configure(bg=ENTRY_BG)
        self._refresh_preview_totals()

    def _apply_preview_allowances(self):
        """Write per-row allowance onto scanned rows. Returns error messages."""
        errors = []
        for index, widgets in enumerate(self._preview_rows, start=1):
            item = widgets["item"]
            if widgets.get("extra") or item.get("manual") or not widgets["editable"]:
                item.pop("allowance", None)
                continue
            number = core.parse_allowance(widgets["amount"].get())
            if number is None:
                widgets["entry"].configure(bg=BAD_BG)
                errors.append("Dòng xem trước %s (%s): tiền ăn không hợp lệ." % (index, item.get("date", "")))
                continue
            widgets["entry"].configure(bg=ENTRY_BG)
            item["allowance"] = number
        return errors

    def _prepared_modes(self):
        location = core.normalize_location(self.location_var.get())
        scope, modes = core.modes_for_scope(self.scope_var.get(), location)
        self.scope_var.set(scope)
        dates = {
            location: core.parse_claim_date(self.city_date_var.get()),
            "TINH": core.parse_claim_date(self.province_date_var.get()),
        }
        for tag in list(modes):
            last_date = dates.get(tag)
            if last_date is None:
                return None, location
            modes[tag]["last_date"] = last_date
        return modes, location

    def run_scan(self):
        if self._busy:
            return
        if not self._setup_is_done():
            self.log("Hãy hoàn tất Cấu hình trước khi chạy.")
            self.open_settings()
            return
        self.refresh_highlights()
        bad = set(self.problems())
        if bad & {"location", "source", "city_date", "province_date"}:
            self.log("Chưa quét. Ô tô đỏ cần sửa (khu vực, thư mục PDF, hoặc ngày).")
            return
        modes, location = self._prepared_modes()
        if modes is None:
            self.log("Ngày claim cuối không hợp lệ.")
            return
        self._busy = True
        self.run_btn.configure(state="disabled")
        self.confirm_btn.configure(state="disabled")
        self.log("Đang quét PDF. Chưa ghi Excel hay PDF.")
        self._set_wait_cursor(True)
        date_format = core.normalize_pdf_date_format(self.pdf_date_format_var.get())
        worker = threading.Thread(
            target=self._scan_worker,
            args=(self.source_var.get().strip(), location, modes, self._scan_signature(), date_format),
            daemon=True,
        )
        worker.start()

    def _scan_worker(self, source, location, modes, signature, date_format):
        try:
            groups, logs, skips = core.preview_groups(source, location, modes, date_format)
            self.after(0, self._scan_done, groups, modes, logs, skips, signature, None)
        except Exception as exc:
            detail = "".join(traceback.format_exception_only(type(exc), exc)).strip()
            self.after(0, self._scan_done, {}, modes, [detail], [], signature, exc)

    def _scan_done(self, groups, modes, logs, skips, signature, error):
        self._busy = False
        self._set_wait_cursor(False)
        self._apply_action_lock()
        for line in logs:
            self.log(line)
        if error is not None or signature != self._scan_signature():
            self._preview = None
            self._fill_preview({})
            self.confirm_btn.configure(state="disabled")
            if error is not None:
                self.popup("Lỗi quét", str(error), confirm=False)
            return
        self._preview = {"groups": groups, "modes": modes, "signature": signature}
        self._fill_preview(groups)
        self.confirm_btn.configure(state="normal")
        count = sum(len(meta["rows"]) for meta in groups.values())
        self.log(
            "Xem trước %s dòng từ PDF. Tích Qua đêm, sửa tiền, hoặc bấm − để bỏ dòng, rồi Xác nhận xuất."
            % count
        )
        if skips:
            self.log("Đã loại %s report. Xem lý do trong thông báo." % len(skips))
            self._skip_reports_popup(skips)

    def _claim_snapshot(self):
        rows = []
        for widgets in self._preview_rows:
            if widgets.get("extra"):
                continue
            item = widgets.get("item") or {}
            amount = None
            if widgets.get("editable"):
                amount = core.parse_allowance(widgets["amount"].get())
            path = item.get("path")
            rows.append({
                "manual": False,
                "tag": widgets.get("tag") or "",
                "date": item.get("date") or "",
                "company": item.get("company") or "",
                "state": item.get("state") or "",
                "is_main": bool(item.get("is_main")),
                "path": "" if path is None else str(path),
                "allowance": amount,
                "overnight": bool(widgets["overnight"].get()) if widgets.get("editable") else False,
            })
        manual = []
        for item in self._committed_manual:
            amounts = {}
            for column, number in (item.get("amounts") or {}).items():
                amounts[str(column)] = number
            manual.append({
                "manual": True,
                "tag": item.get("tag") or "",
                "date": item.get("date") or "",
                "description": item.get("description") or "",
                "invoice": item.get("invoice") or "",
                "no_invoice": bool(item.get("no_invoice")),
                "amounts": amounts,
            })
        attachments = []
        for item in self._committed_attach:
            attachments.append({
                "tag": item.get("tag") or "",
                "path": item.get("path") or "",
                "name": item.get("name") or "",
            })
        return {
            "scope": self.scope_var.get().strip(),
            "city_date": self.city_date_var.get().strip(),
            "province_date": self.province_date_var.get().strip(),
            "location": self.location_var.get().strip(),
            "rows": rows,
            "manual": manual,
            "attachments": attachments,
        }

    def _remember_claim_history(self, payload):
        if not payload.get("rows") and not payload.get("manual"):
            return
        try:
            core.remember_claim_export(
                self.paths["claim_history"],
                payload,
                datetime.now().strftime("%d/%m/%Y %H:%M"),
            )
        except OSError as exc:
            self.log("Đã xuất claim. Không ghi được lịch sử (%s)." % exc)

    def _load_claim_history(self, item):
        self._claim_lock = True
        try:
            if item.get("scope"):
                self.scope_var.set(str(item.get("scope")))
            if item.get("city_date"):
                self.city_date_var.set(str(item.get("city_date")))
            if item.get("province_date"):
                self.province_date_var.set(str(item.get("province_date")))
        finally:
            self._claim_lock = False
        groups = {}
        for row in item.get("rows") or []:
            tag = row.get("tag") or "TINH"
            groups.setdefault(tag, {"rows": [], "is_tinh": tag == "TINH"})
            allowance = row.get("allowance")
            if isinstance(allowance, str):
                allowance = core.parse_allowance(allowance)
            restored = {
                "date": row.get("date") or "",
                "company": row.get("company") or "",
                "state": row.get("state") or "",
                "is_main": bool(row.get("is_main")),
                "path": Path(row.get("path") or ""),
                "allowance": allowance,
                "_keep_amount": "" if allowance is None else core.format_money(allowance),
                "_keep_overnight": bool(row.get("overnight")),
            }
            groups[tag]["rows"].append(restored)
        manual = []
        for row in item.get("manual") or []:
            amounts = {}
            for column, number in (row.get("amounts") or {}).items():
                try:
                    amounts[int(column)] = int(number)
                except (TypeError, ValueError):
                    continue
            manual.append({
                "manual": True,
                "tag": row.get("tag") or "TINH",
                "date": row.get("date") or "",
                "description": row.get("description") or "",
                "invoice": row.get("invoice") or "",
                "no_invoice": bool(row.get("no_invoice")),
                "amounts": amounts,
            })
        attachments = []
        missing = []
        for row in item.get("attachments") or []:
            path = str(row.get("path") or "")
            attachments.append({
                "tag": row.get("tag") or "",
                "path": path,
                "name": row.get("name") or Path(path).name,
            })
            if path and not Path(path).is_file():
                missing.append(row.get("name") or Path(path).name)
        self._committed_manual = manual
        self._committed_attach = [dict(one) for one in attachments]
        self._attach_draft = [dict(one) for one in attachments]
        modes, _location = self._prepared_modes()
        self._preview = {
            "groups": groups,
            "modes": modes or {},
            "signature": self._scan_signature(),
        }
        self._fill_preview_kept(groups)
        if getattr(self, "confirm_btn", None) is not None and self._setup_is_done():
            self.confirm_btn.configure(state="normal")
        if missing:
            self.log("Một số file đính kèm không còn: %s" % ", ".join(missing))
        self.log("Đã mở lại claim: %s" % item.get("label", ""))

    def _fill_preview_kept(self, groups):
        """Paint restored rows. Each item keeps the amount it was exported with."""
        self._clear_preview_rows()
        used_panels = set()
        extra_panels = set()
        for tag, meta in groups.items():
            panel_key = "tinh" if tag == "TINH" else "city"
            body = self._preview_panels[panel_key]["body"]
            used_panels.add(panel_key)
            ordered = sorted(
                [item for item in meta["rows"] if item.get("date")],
                key=lambda item: datetime.strptime(item["date"], "%d/%m/%Y"),
            )
            for item in ordered:
                prior = None
                if "_keep_amount" in item:
                    prior = {
                        "amount": item.pop("_keep_amount"),
                        "overnight": item.pop("_keep_overnight", False),
                    }
                self._pack_preview_row(
                    body, tag, item, is_tinh=meta["is_tinh"], extra=False, prior=prior,
                )
        for item in self._committed_manual:
            panel_key = "tinh" if item.get("tag") == "TINH" else "city"
            body = self._preview_panels[panel_key]["body"]
            used_panels.add(panel_key)
            extra_panels.add(panel_key)
            self._pack_preview_row(body, item.get("tag") or "TINH", item, extra=True)
        for panel_key in used_panels:
            canvas = self._preview_panels[panel_key]["canvas"]
            canvas.update_idletasks()
            canvas.configure(scrollregion=canvas.bbox("all"))
            if panel_key in extra_panels:
                canvas.yview_moveto(1.0)
        self._refresh_preview_totals()

    def open_claim_history(self):
        items = core.load_claim_history(self.paths["claim_history"])
        popup = tk.Toplevel(self)
        popup.title("Lịch sử claim")
        popup.configure(bg=CARD)
        popup.resizable(False, False)
        tk.Label(
            popup, text="10 lần xuất gần nhất", bg=CARD, fg=INK,
            font=("TkDefaultFont", 11, "bold"),
        ).pack(anchor="w", padx=12, pady=(10, 4))
        listing = tk.Listbox(popup, width=72, height=10, bg=ENTRY_BG, fg=INK, relief="flat")
        listing.pack(fill="x", padx=12, pady=4)
        if not items:
            listing.insert("end", "Chưa có lần xuất nào.")
        for item in items:
            listing.insert("end", "%s    %s" % (item.get("saved_at") or "", item.get("label") or "Claim"))

        def close():
            try:
                popup.grab_release()
            except tk.TclError:
                pass
            popup.destroy()

        def load_selected():
            if not items:
                return
            picked = listing.curselection()
            if not picked:
                self.popup("Lịch sử claim", "Chọn một lần xuất.", confirm=False)
                return
            try:
                popup.grab_release()
            except tk.TclError:
                pass
            if not self.ask_yes_no(
                "Mở lại claim",
                "Mở lại lần này sẽ thay bảng đang xem. Tiếp tục?",
                yes="Mở lại",
                no="Hủy",
            ):
                try:
                    if popup.winfo_exists():
                        popup.grab_set()
                except tk.TclError:
                    pass
                return
            self._load_claim_history(items[picked[0]])
            close()

        buttons = tk.Frame(popup, bg=CARD)
        buttons.pack(fill="x", padx=12, pady=(4, 10))
        tk.Button(
            buttons, text="Mở lại", command=load_selected,
            bg=RUN_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        ).pack(side="left")
        tk.Button(
            buttons, text="Đóng", command=close,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=12, pady=4,
        ).pack(side="left", padx=8)
        listing.bind("<Double-Button-1>", lambda _event: load_selected())
        place_popup(popup, self)
        popup.grab_set()

    def confirm_export(self):
        if self._busy:
            return
        if not self._setup_is_done():
            self.log("Hãy hoàn tất Cấu hình trước khi xuất.")
            self.open_settings()
            return
        if self._preview is None:
            self.log("Hãy bấm Chạy để xem trước, rồi mới xác nhận xuất.")
            return
        if self._preview.get("signature") != self._scan_signature():
            self._invalidate_preview()
            return
        self.refresh_highlights()
        bad = set(self.problems())
        if bad - {"output"}:
            self.log("Chưa xuất. Ô tô đỏ cần sửa (khu vực, thư mục PDF, tiền ăn, tiền qua đêm, hoặc ngày).")
            return
        allowance_errors = self._apply_preview_allowances()
        if allowance_errors:
            for line in allowance_errors:
                self.log(line)
            return
        groups = core.rows_for_export(self._preview["groups"], list(self._committed_manual))
        if not any(meta["rows"] for meta in groups.values()):
            self.log("Không có dòng để xuất.")
            return
        expected = self.ask_expected_date()
        if expected is None:
            self.log("Đã hủy xuất. Chưa nhập ngày dự kiến nhận.")
            return
        output = Path(self.output_var.get().strip())
        try:
            output.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.log("Không tạo được thư mục kết quả: %s" % exc)
            return
        self.refresh_highlights()
        modes = self._preview["modes"]
        for tag, meta in modes.items():
            last_date = meta["last_date"]
            newer = core.newer_result_folders(output, tag, last_date)
            if newer and not self.confirm_delete(tag, last_date, newer):
                self.log("Đã hủy xuất. Không đổi tên thư mục %s." % tag)
                return
            if newer:
                try:
                    backups = core.backup_result_folders(output, tag, newer)
                except OSError as exc:
                    self.log("Chưa đổi tên được thư mục cũ [%s] (file đang mở?): %s. Đã hủy xuất." % (tag, exc))
                    return
                self.log("Đã đổi tên thư mục %s mới hơn %s thành backup: %s" % (
                    tag, last_date.strftime("%d/%m/%Y"), ", ".join(backups)))
        write_groups = {tag: meta for tag, meta in groups.items() if meta["rows"]}
        self._pending_claim_history = self._claim_snapshot()
        self.save_settings()
        allowance = core.parse_allowance(self.allowance_var.get())
        attachments = [dict(item) for item in self._committed_attach]
        self._pending_track = {"expected": expected, "groups": write_groups, "allowance": allowance}
        self._busy = True
        self.run_btn.configure(state="disabled")
        self.confirm_btn.configure(state="disabled")
        self.log("Đang ghi Excel và PDF...")
        self._set_wait_cursor(True)
        worker = threading.Thread(
            target=self._export_worker,
            args=(write_groups, output, allowance, attachments),
            daemon=True,
        )
        worker.start()

    def _export_worker(self, groups, output, allowance, attachments):
        try:
            results, write_logs = core.export_groups(
                self.paths["template"], output, groups, allowance, attachments,
            )
            self.after(0, self._export_done, results, write_logs, None)
        except Exception as exc:
            detail = "".join(traceback.format_exception_only(type(exc), exc)).strip()
            self.after(0, self._export_done, [], [detail], exc)

    def _export_done(self, results, logs, error):
        pending = self._pending_claim_history
        self._pending_claim_history = None
        self._busy = False
        self._set_wait_cursor(False)
        self._apply_action_lock()
        if error is None and results and pending:
            self._remember_claim_history(pending)
        track = getattr(self, "_pending_track", None)
        self._pending_track = None
        if error is None and results and track:
            rows = [row for result in results for row in track["groups"][result["tag"]]["rows"]]
            label = core.claim_history_label(pending["rows"], pending["manual"]) if pending else "Job"
            self._add_tracking(core.make_job_item(
                label, core.job_due_amount(rows, track["allowance"]), track["expected"],
                datetime.now().isoformat(timespec="seconds"),
            ))
        if self._preview is not None and self._setup_is_done():
            self.confirm_btn.configure(state="normal")
        for line in logs:
            self.log(line)
        self._results = results
        self._show_results(results)
        if error is not None:
            self.popup("Lỗi xuất", str(error), confirm=False)

    def _show_results(self, results):
        for child in self.results_frame.winfo_children():
            child.destroy()
        for result in results:
            row = tk.Frame(self.results_frame, bg=PANEL)
            row.pack(fill="x", pady=2)
            tk.Label(
                row,
                text="%s: %s dòng" % (result["tag"], result["count"]),
                bg=PANEL, fg=INK, width=18, anchor="w",
            ).pack(side="left", padx=8, pady=4)
            if result.get("pdf"):
                tk.Button(
                    row, text="In PDF", command=lambda path=result["pdf"]: self.print_pdf(path),
                    bg="#8E7CC3", fg="#FFFFFF", relief="flat", padx=8,
                ).pack(side="left", padx=4)
                tk.Button(
                    row, text="Xem PDF", command=lambda path=result["pdf"]: self.preview_pdf(path),
                    bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=8,
                ).pack(side="left", padx=4)
            if result.get("excel"):
                tk.Button(
                    row, text="Xem Excel", command=lambda path=result["excel"]: self.preview_excel(path),
                    bg="#217346", fg="#FFFFFF", relief="flat", padx=8,
                ).pack(side="left", padx=4)
            tk.Button(
                row, text="Mở thư mục", command=lambda path=result["folder"]: self._open_path(path),
                bg=OPEN_BTN, fg="#FFFFFF", relief="flat", padx=8,
            ).pack(side="left", padx=4)

    def open_result_folder(self):
        if self._results:
            for result in self._results:
                self._open_path(result["folder"])
            return
        output = self.output_var.get().strip()
        if not output:
            self.log("Chưa có thư mục kết quả.")
            return
        path = Path(output)
        if not path.exists():
            self.log("Thư mục kết quả chưa tồn tại.")
            self.refresh_highlights()
            return
        self._open_path(path)

    def _open_path(self, path, print_file=False):
        try:
            message = core.open_in_shell(path, print_file=print_file)
        except Exception as exc:
            self.log("Không mở được %s: %s" % (path, exc))
            return
        if message:
            self.log(message)
        elif print_file:
            self.log("Đã gửi lệnh in: %s" % path)
        else:
            self.log("Mở: %s" % path)

    def print_pdf(self, path):
        self._open_path(path, print_file=True)

    def preview_pdf(self, path):
        self._open_path(path, print_file=False)

    def preview_excel(self, path):
        self._open_path(path, print_file=False)

    def ask_yes_no(self, title, body, yes="Tiếp tục", no="Hủy"):
        popup = tk.Toplevel(self)
        popup.title(title)
        popup.configure(bg=CARD)
        place_popup(popup, self)
        tk.Label(popup, text=body, bg=CARD, fg=INK, wraplength=420, justify="left").pack(
            anchor="w", padx=12, pady=12,
        )
        answer = {"ok": False}

        def choose(value):
            answer["ok"] = value
            popup.destroy()

        buttons = tk.Frame(popup, bg=CARD)
        buttons.pack(anchor="e", padx=12, pady=(0, 12))
        tk.Button(
            buttons, text=yes, command=lambda: choose(True),
            bg=DANGER_BTN, fg="#FFFFFF", relief="flat", padx=10,
        ).pack(side="left", padx=4)
        tk.Button(
            buttons, text=no, command=lambda: choose(False),
            bg=MUTED, fg="#FFFFFF", relief="flat", padx=10,
        ).pack(side="left")
        popup.grab_set()
        self.wait_window(popup)
        return answer["ok"]

    def ask_three(self, title, body):
        popup = tk.Toplevel(self)
        popup.title(title)
        popup.configure(bg=CARD)
        place_popup(popup, self)
        tk.Label(popup, text=body, bg=CARD, fg=INK, wraplength=460, justify="left").pack(
            anchor="w", padx=12, pady=12,
        )
        answer = {"value": None}

        def choose(value):
            answer["value"] = value
            popup.destroy()

        popup.protocol("WM_DELETE_WINDOW", lambda: choose(None))
        buttons = tk.Frame(popup, bg=CARD)
        buttons.pack(anchor="e", padx=12, pady=(0, 12))
        tk.Button(
            buttons, text="Tách 2 file", command=lambda: choose("split"),
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=10,
        ).pack(side="left", padx=4)
        tk.Button(
            buttons, text="Giữ 1 file", command=lambda: choose("keep"),
            bg=GOOD_BTN, fg="#FFFFFF", relief="flat", padx=10,
        ).pack(side="left", padx=4)
        tk.Button(
            buttons, text="Hủy", command=lambda: choose(None),
            bg=MUTED, fg="#FFFFFF", relief="flat", padx=10,
        ).pack(side="left")
        popup.grab_set()
        self.wait_window(popup)
        return answer["value"]

    def popup_wait(self, title, body):
        popup = tk.Toplevel(self)
        popup.title(title)
        popup.configure(bg=CARD)
        place_popup(popup, self)
        tk.Label(popup, text=body, bg=CARD, fg=INK, wraplength=520, justify="left").pack(
            anchor="w", padx=12, pady=12,
        )
        tk.Button(
            popup, text="Đóng", command=popup.destroy,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=10,
        ).pack(anchor="e", padx=12, pady=(0, 12))
        popup.protocol("WM_DELETE_WINDOW", popup.destroy)
        popup.grab_set()
        self.wait_window(popup)

    def uninstall_app(self):
        path = core.uninstaller_path(APP_DIR)
        if path is None:
            self.log(
                "Không thấy bộ gỡ cài. Vào Start > TaKebong > Gỡ cài đặt AutoClaim, "
                "hoặc Settings > Apps."
            )
            return
        if not self.ask_yes_no(
            "Gỡ cài đặt AutoClaim",
            "Gỡ AutoClaim khỏi máy? File claim đã xuất không bị xóa.",
        ):
            return
        try:
            message = core.open_in_shell(path)
        except Exception as exc:
            self.log("Không mở được bộ gỡ cài: %s" % exc)
            return
        if message:
            self.log(message)
            return
        self.destroy()

    def confirm_delete(self, tag, last_date, names):
        popup = tk.Toplevel(self)
        popup.title("Đổi tên thư mục kết quả")
        popup.configure(bg="#FDEDEC")
        place_popup(popup, self)
        tk.Label(
            popup,
            text="Ngày claim cuối %s cũ hơn các thư mục [%s] dưới đây. App sẽ đổi tên chúng "
            "thành bản backup (không xóa) rồi xuất:" % (last_date.strftime("%d/%m/%Y"), tag),
            bg="#FDEDEC", fg=INK, wraplength=420, justify="left",
        ).pack(anchor="w", padx=12, pady=(12, 4))
        for name in names:
            tk.Label(popup, text="    %s\\%s" % (tag, name), bg="#FDEDEC", fg=DANGER_BTN).pack(anchor="w", padx=12)
        answer = {"ok": False}

        def choose(value):
            answer["ok"] = value
            popup.destroy()

        buttons = tk.Frame(popup, bg="#FDEDEC")
        buttons.pack(anchor="e", padx=12, pady=12)
        tk.Button(buttons, text="Backup và xuất", command=lambda: choose(True), bg=DANGER_BTN, fg="#FFFFFF", relief="flat", padx=10).pack(side="left", padx=4)
        tk.Button(buttons, text="Hủy xuất", command=lambda: choose(False), bg=MUTED, fg="#FFFFFF", relief="flat", padx=10).pack(side="left")
        popup.grab_set()
        self.wait_window(popup)
        return answer["ok"]

    def _skip_reports_popup(self, skips):
        popup = tk.Toplevel(self)
        popup.title("Report bị loại")
        popup.configure(bg=CARD)
        tk.Label(
            popup, text="Các report sau không đưa vào claim:",
            bg=CARD, fg=INK, font=("TkDefaultFont", 10, "bold"),
        ).pack(anchor="w", padx=12, pady=(10, 4))
        wrap = tk.Frame(popup, bg=CARD)
        wrap.pack(fill="both", expand=True, padx=8, pady=4)
        canvas = tk.Canvas(wrap, bg=CARD, highlightthickness=0, width=580, height=min(36 + 96 * len(skips), 440))
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=canvas.yview)
        body = tk.Frame(canvas, bg=CARD)
        body.bind("<Configure>", lambda _e, c=canvas: c.configure(scrollregion=c.bbox("all")))
        window = canvas.create_window((0, 0), window=body, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        canvas.bind("<Configure>", lambda e, c=canvas, w=window: c.itemconfigure(w, width=e.width))
        for index, item in enumerate(skips):
            block = tk.Frame(body, bg=CARD)
            block.pack(fill="x", padx=8, pady=(0, 16) if index < len(skips) - 1 else (0, 4))
            header = tk.Frame(block, bg=CARD)
            header.pack(anchor="w", fill="x")
            if item.get("date"):
                tk.Label(
                    header, text=item["date"], bg=CARD, fg=SKIP_DATE_FG,
                    font=("TkDefaultFont", 11, "bold"),
                ).pack(side="left")
                tk.Label(header, text=" - ", bg=CARD, fg=SKIP_REASON_FG).pack(side="left")
            tk.Label(
                header, text=item.get("short") or "", bg=CARD, fg=SKIP_REASON_FG,
                font=("TkDefaultFont", 10, "bold"),
            ).pack(side="left")
            for line in item.get("details") or []:
                tk.Label(
                    block, text=line, bg=CARD, fg=INK,
                    wraplength=520, justify="left", anchor="w",
                ).pack(anchor="w", pady=(1, 0))
        tk.Button(
            popup, text="Đóng", command=popup.destroy,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=10,
        ).pack(anchor="e", padx=12, pady=(4, 10))
        place_popup(popup, self)

    def popup(self, title, body, confirm=False):
        popup = tk.Toplevel(self)
        popup.title(title)
        popup.configure(bg=CARD)
        place_popup(popup, self)
        tk.Label(popup, text=body, bg=CARD, fg=INK, wraplength=460, justify="left").pack(anchor="w", padx=12, pady=12)
        tk.Button(popup, text="Đóng", command=popup.destroy, bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=10).pack(anchor="e", padx=12, pady=(0, 12))

    def show_help(self):
        text = (
            "AutoClaim dùng để gom báo cáo dịch vụ Mettler Toledo thành phiếu chi phí.\n"
            "Produced by Nick Lai - Version %s\n\n"
            "1. Lần đầu: bắt buộc Cấu hình — khu vực, thư mục PDF, thư mục kết quả,\n"
            "   định dạng ngày trên PDF (Service Date), và thông tin cá nhân\n"
            "   (điền tên Việt + tên Anh / mã NV / STK / ngân hàng / chi nhánh và phần OT,\n"
            "   hoặc bấm Lấy thông tin từ file cũ: chỉ đọc thông tin, không chép file cũ vào app).\n"
            "   Bấm Lưu: app ghi thông tin vào 2 form chuẩn cạnh app (Template_Claim.xlsx, OT Form.docx).\n"
            "   Chưa lưu thì chưa được Chạy. Excel / xem trước luôn ghi dd/mm/yyyy.\n"
            "2. Bấm Cấu hình nếu cần đổi sau này. Sửa mà thoát chưa lưu, app hỏi lại trước khi bỏ thay đổi.\n"
            "   Gỡ cài đặt: Cấu hình > Gỡ cài đặt, hoặc Start > TaKebong > Gỡ cài đặt AutoClaim.\n"
            "3. Chọn phạm vi và ngày claim cuối (cùng một hàng). Bấm Lấy ngày nếu muốn điền từ lịch sử.\n"
            "4. Bấm Chạy để quét PDF. Kết quả xem trước chia 2 cột: nội thành | TINH.\n"
            "5. Tích Qua đêm hoặc sửa tiền từng dòng. Bấm − phía sau dòng để bỏ ngày không hợp lệ\n"
            "   (không xuất). Mỗi lần Chạy sẽ reset tiền về mặc định và hiện lại dòng PDF đã xóa.\n"
            "6. Bấm Chi phí khác để nhập khách sạn / chi phí (popup, mặc định nhóm TINH).\n"
            "   Thêm dòng = thêm hàng. Mỗi dòng nhập Số hóa đơn hoặc tích Không HĐ.\n"
            "   Dán tiền từ hóa đơn được (1,234,567 đ / 1.234.567,00). Số có phần lẻ khác 0\n"
            "   hoặc sai định dạng: ô tô đỏ và báo ngay trong popup.\n"
            "   Xác nhận = đóng và đưa dòng xuống cuối xem trước\n"
            "   (tỉnh bên tỉnh, nội thành bên nội thành; số tiền cùng cột công tác phí).\n"
            "   Dòng đã tích Qua đêm hoặc đã sửa tiền được giữ nguyên.\n"
            "   Đóng = lưu nháp, chưa thêm vào xem trước.\n"
            "7. Bấm Đính kèm để chọn hóa đơn / giấy đi đường / ảnh scan (PDF, jpg, png).\n"
            "   Chọn vùng rồi Thêm file (chọn nhiều file một lần). Xác nhận mới nối vào cuối\n"
            "   Report PDF của đúng vùng. Đóng = giữ nháp, chưa nối khi xuất.\n"
            "8. Bấm Xác nhận xuất để ghi Excel và PDF.\n"
            "   Mỗi lần xuất thành công được ghi vào lịch sử claim, giữ 10 lần gần nhất.\n"
            "   Bấm Lịch sử để mở lại bảng đó, sửa nếu cần, rồi xuất tiếp. App không quét PDF lại.\n"
            "9. Mở thư mục kết quả, In/Xem PDF, hoặc Xem Excel (in tay trong Excel).\n"
            "10. Mỗi lần xuất Claim hoặc OT, app hỏi Ngày dự kiến nhận và thêm 1 khoản vào tab Theo dõi.\n"
            "    Tab Theo dõi: xem Tổng chờ nhận / Quá hạn / Đã nhận, bấm Ghi nhận đợt nhận khi nhận tiền.\n"
            "    Nhận thiếu thì chọn lý do và chờ thêm (nhập ngày mới) hoặc đóng khoản. Dữ liệu lưu tracking.json cạnh app.\n\n"
            "Ngày claim cuối là mốc: chỉ PDF tạo sau ngày đó mới được lấy.\n"
            "Nếu để ngày sớm hơn thư mục đã có, app hỏi trước rồi đổi tên thư mục đó thành backup\n"
            "(vd 20261228_backup202612281015), không xóa. Xuất lại trong ngày cũng backup thư mục cũ.\n"
            "Lấy ngày đọc được thư mục do cả bản web và bản .pyw tạo.\n\n"
            "Cột ngày ghi đúng chuỗi dd/mm/yyyy đọc từ PDF, không cộng thêm ngày.\n"
            "Tiền ăn chỉ ghi khi công ty khác N/A.\n"
            "Logo WMF trên mẫu Excel được giữ lại sau khi lưu.\n"
            "Tab OT Claim điền OT Form.docx cạnh app rồi lưu PDF.\n"
            "OT trong tuần chỉ tính ngoài khung giờ trong Cấu hình (mặc định 07:15–18:15).\n"
            "Phần trùng giờ làm việc bị cắt, app hiện popup. Cuối tuần và ngày lễ giữ nguyên giờ.\n"
            "Bấm Thêm ngày OT để claim ngày rời. Form mới để trống Reason, bấm Copy từ form trước nếu muốn lấy lại.\n"
            "Trong ngày thì ngày kết thúc tự bằng ngày bắt đầu. Số ngày thì ngày kết thúc tự tính. Sửa tay ngày kết thúc vẫn được.\n"
            "Giờ gõ tay hoặc chọn, bước 15 phút. Giờ bắt đầu mở quanh 07:30, giờ kết thúc quanh 17:30.\n"
            "Mỗi form có nút Xuất PDF riêng. Break time mặc định 01:00.\n"
            "Mỗi lần xuất PDF được ghi vào lịch sử, giữ 10 lần gần nhất. Bấm Lịch sử để mở lại và sửa.\n"
            "Ca sang ngày hôm sau sẽ hỏi tách 2 file hay giữ 1 file. Mỗi ngày một PDF.\n"
            "Xuất PDF chỉ lưu file. Xuất và in hỏi một lần rồi in các file vừa lưu.\n"
            "Form chuẩn nằm cạnh app. Lần đầu điền thông tin cá nhân hoặc lấy từ file cũ, rồi bấm Lưu."
        ) % APP_VERSION
        self._text_popup("Hướng dẫn", text, extras=(("Mở file PDF", self.open_guide_pdf),))

    def open_guide_pdf(self):
        path = self.paths["guide"]
        if not path.is_file():
            self.popup("Hướng dẫn", "Chưa thấy file Huong_dan_AutoClaim.pdf cạnh app.", confirm=False)
            return
        self._open_path(path)

    def _text_popup(self, title, text, extras=()):
        popup = tk.Toplevel(self)
        popup.title(title)
        popup.configure(bg=BG)
        popup.geometry("720x480")
        place_popup(popup, self)
        box = scrolledtext.ScrolledText(popup, wrap="word", bg=LOG_BG, fg=LOG_FG, font=("TkFixedFont", 10))
        box.pack(fill="both", expand=True, padx=8, pady=8)
        box.insert("1.0", text)
        box.configure(state="disabled")
        bar = tk.Frame(popup, bg=BG)
        bar.pack(fill="x", padx=8, pady=(0, 8))
        for label, command in extras:
            tk.Button(
                bar, text=label, command=command,
                bg=OPEN_BTN, fg="#FFFFFF", relief="flat", padx=10,
            ).pack(side="left", padx=(0, 8))
        tk.Button(
            bar, text="Đóng", command=popup.destroy,
            bg=ACCENT_BTN, fg="#FFFFFF", relief="flat", padx=10,
        ).pack(side="right")
        return popup


def _startup_error(message):
    root = tk.Tk()
    root.title("AutoClaim - Lỗi")
    root.configure(bg="#FDEDEC")
    root.resizable(False, False)
    tk.Label(root, text=message, bg="#FDEDEC", fg=INK, justify="left", wraplength=520).pack(padx=16, pady=16)
    tk.Button(root, text="Đóng", command=root.destroy, bg=DANGER_BTN, fg="#FFFFFF", relief="flat").pack(pady=(0, 12))
    root.update_idletasks()
    w, h = root.winfo_reqwidth(), root.winfo_reqheight()
    x = max(40, (root.winfo_screenwidth() - w) // 2)
    y = max(40, (root.winfo_screenheight() - h) // 3)
    root.geometry("%dx%d+%d+%d" % (w, h, x, y))
    try:
        root.attributes("-topmost", True)
        root.lift()
        root.focus_force()
    except tk.TclError:
        pass
    root.mainloop()


def main():
    if not core.ensure_single_instance():
        _startup_error(
            "AutoClaim đang chạy ở cửa sổ khác (hoặc process cũ chưa tắt).\n"
            "Hãy tìm cửa sổ đang mở trên thanh taskbar.\n"
            "Nếu không thấy, mở Task Manager tắt pythonw.exe của AutoClaim rồi mở lại."
        )
        return
    try:
        app = AutoClaimApp()
    except Exception:
        _startup_error("Không mở được AutoClaim:\n\n%s" % traceback.format_exc())
        return
    app.mainloop()


if __name__ == "__main__":
    main()