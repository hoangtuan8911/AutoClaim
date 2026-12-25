"""Capture AutoClaim screens and build Huong_dan_su_dung_AutoClaim.pdf."""

import sys
import time
import ctypes
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageGrab
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    CondPageBreak,
    Flowable,
    HRFlowable,
    Image as RLImage,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

SHOTS = ROOT / "docs" / "guide" / "shots"
OUT_PDF = ROOT / "Huong_dan_su_dung_AutoClaim.pdf"
INK = HexColor("#2E4053")
HEADER = HexColor("#1B4F72")
ACCENT = HexColor("#1A5276")
GREEN = HexColor("#1E8449")
RED = HexColor("#C0392B")
MUTED = HexColor("#5D6D7E")
LINE = HexColor("#D5D8DC")
SOFT = HexColor("#EAF2F8")
CARD_BG = HexColor("#F7F9FC")
NOTE_BG = HexColor("#FCF3CF")
TIP_BG = HexColor("#D5F5E3")
WARN_BG = HexColor("#FADBD8")
STEP_BG = HexColor("#1A5276")
TH_BG = HexColor("#1B4F72")
ROW_ALT = HexColor("#F4F7FB")
PAGE_W, PAGE_H = A4
CONTENT_W = 178 * mm


def set_dpi_aware():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def hwnd_of(widget):
    return ctypes.windll.user32.GetAncestor(int(widget.winfo_id()), 2)


def grab_widget(widget, dest):
    widget.update()
    widget.lift()
    try:
        widget.attributes("-topmost", True)
    except Exception:
        pass
    widget.update_idletasks()
    time.sleep(0.35)
    hwnd = hwnd_of(widget)
    rect = wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    bbox = (rect.left, rect.top, rect.right, rect.bottom)
    if bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
        raise RuntimeError("Khong lay duoc kich thuoc cua so: %s" % dest.name)
    img = ImageGrab.grab(bbox=bbox, all_screens=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest)
    try:
        widget.attributes("-topmost", False)
    except Exception:
        pass
    return dest


def cancel_afters(app):
    raw = str(app.tk.call("after", "info") or "")
    for item in app.splitlist(raw):
        try:
            app.after_cancel(item)
        except Exception:
            pass


def hide_toplevels(app, keep=()):
    for child in app.winfo_children():
        if child in keep:
            continue
        try:
            if child.winfo_class() == "Toplevel":
                child.withdraw()
        except Exception:
            pass


def _fill_extra_row(widgets, date, desc, money_by_col):
    widgets["date"].delete(0, "end")
    widgets["date"].insert(0, date)
    widgets["description"].delete(0, "end")
    widgets["description"].insert(0, desc)
    for col, entry in widgets["amounts"].items():
        entry.delete(0, "end")
        if col in money_by_col:
            entry.insert(0, money_by_col[col])


def capture_screens():
    import importlib.util
    import tkinter as tk

    spec = importlib.util.spec_from_file_location("AutoClaim", ROOT / "AutoClaim.pyw")
    ac = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ac)

    set_dpi_aware()
    SHOTS.mkdir(parents=True, exist_ok=True)
    app = ac.AutoClaimApp()
    cancel_afters(app)
    app._fit_to_work_area()
    app.geometry("1220x720+40+40")
    app.city_date_var.set("08/12/2026")
    app.province_date_var.set("08/12/2026")
    hide_toplevels(app)
    app.update()
    grab_widget(app, SHOTS / "01_main.png")

    dummy_city = [
        {"date": "14/10/2026", "company": "Công ty TNHH ABC", "state": "Ho Chi Minh City", "path": Path("a.pdf")},
        {"date": "15/10/2026", "company": "Công ty TNHH XYZ", "state": "Ho Chi Minh City", "path": Path("b.pdf")},
    ]
    dummy_tinh = [
        {"date": "16/10/2026", "company": "Công ty TNHH Đồng Nai", "state": "Dong Nai", "path": Path("c.pdf")},
        {"date": "18/10/2026", "company": "N/A", "state": "Binh Duong", "path": Path("d.pdf")},
    ]
    groups = {
        "HCM": {"rows": dummy_city, "is_tinh": False},
        "TINH": {"rows": dummy_tinh, "is_tinh": True},
    }
    app._committed_manual = [
        {
            "manual": True,
            "tag": "TINH",
            "date": "20/10/2026",
            "description": "Khách sạn",
            "amounts": {6: 850000},
        }
    ]
    app._preview = {"groups": groups, "modes": {}, "signature": app._scan_signature()}
    app._fill_preview(groups)
    app.confirm_btn.configure(state="normal")
    app.update()
    grab_widget(app, SHOTS / "02_preview.png")

    app._show_results([
        {
            "tag": "HCM", "count": 2,
            "pdf": Path("Report_HCM.pdf"),
            "excel": Path("Claim_Summary_HCM.xlsx"),
            "folder": Path(r"D:\Claim\Claim_form\HCM\20261020"),
        },
        {
            "tag": "TINH", "count": 3,
            "pdf": Path("Report_TINH.pdf"),
            "excel": Path("Claim_Summary_TINH.xlsx"),
            "folder": Path(r"D:\Claim\Claim_form\TINH\20261020"),
        },
    ])
    app.update()
    grab_widget(app, SHOTS / "08_results.png")
    for child in app.results_frame.winfo_children():
        child.destroy()

    saved_personal = {
        "vi": app.staff_vi_var.get(),
        "en": app.staff_en_var.get(),
        "emp": app.emp_code_var.get(),
        "acc": app.account_var.get(),
        "bank": app.bank_var.get(),
        "branch": app.branch_var.get(),
        "source": app.source_var.get(),
        "output": app.output_var.get(),
    }
    app.staff_vi_var.set("Nguyễn Văn A")
    app.staff_en_var.set("Nguyen Van A")
    app.emp_code_var.set("10000000")
    app.account_var.set("0000000000")
    app.bank_var.set("Vietcombank")
    app.branch_var.set("Chi nhánh mẫu")
    app.source_var.set(str(ROOT))
    app.output_var.set(str(ROOT))
    app.open_settings()
    app.update()
    popup = app._settings_popup
    grab_widget(popup, SHOTS / "03_settings.png")
    app._hide_popup(popup)
    app.staff_vi_var.set(saved_personal["vi"])
    app.staff_en_var.set(saved_personal["en"])
    app.emp_code_var.set(saved_personal["emp"])
    app.account_var.set(saved_personal["acc"])
    app.bank_var.set(saved_personal["bank"])
    app.branch_var.set(saved_personal["branch"])
    app.source_var.set(saved_personal["source"])
    app.output_var.set(saved_personal["output"])

    btn = None
    for child in app.city_date_entry.master.winfo_children():
        if child.winfo_class() == "Button":
            btn = child
            break
    app._open_calendar(variable=app.city_date_var, anchor=btn or app.city_date_entry)
    app.update()
    grab_widget(app._date_popup, SHOTS / "04_calendar.png")
    try:
        app._date_popup.destroy()
    except tk.TclError:
        pass

    app.open_manual()
    app.update()
    if app._manual_widgets:
        _fill_extra_row(app._manual_widgets[0], "20/10/2026", "Khách sạn", {6: "850.000"})
    app.add_manual_row()
    if len(app._manual_widgets) > 1:
        _fill_extra_row(app._manual_widgets[1], "21/10/2026", "Taxi sân bay", {7: "250.000"})
    app.update()
    grab_widget(app._manual_popup, SHOTS / "05_extra.png")
    app._hide_popup(app._manual_popup)

    app.open_attach()
    app._attach_draft = [
        {"tag": "TINH", "path": "hoa_don_khach_san.pdf", "name": "hoa_don_khach_san.pdf"},
        {"tag": "TINH", "path": "giay_di_duong.jpg", "name": "giay_di_duong.jpg"},
        {"tag": "HCM", "path": "hoa_don_taxi.png", "name": "hoa_don_taxi.png"},
    ]
    app._rebuild_attach_list()
    app.update()
    grab_widget(app._attach_popup, SHOTS / "06_attach.png")
    app._hide_popup(app._attach_popup)

    app._skip_reports_popup(
        [
            {
                "date": "14/10/2026",
                "short": "Trùng ngày",
                "details": [
                    "bỏ qua: Công ty Trách Nhiệm Hữu Hạn ABC",
                    "lấy: Công ty TNHH Đồng Nai",
                ],
            },
            {
                "date": "15/11/2026",
                "short": "Sai format",
                "details": [
                    "bỏ qua: Công ty TNHH XYZ",
                    "sai format: 11/15/2026 Service Technician",
                ],
            },
        ]
    )
    app.update()
    skip_win = None
    for child in app.winfo_children():
        try:
            if child.winfo_class() == "Toplevel" and "loai" in child.title().lower():
                skip_win = child
                break
        except tk.TclError:
            continue
    if skip_win is None:
        for child in app.winfo_children():
            try:
                if child.winfo_class() == "Toplevel" and child.winfo_viewable():
                    title = child.title()
                    if "Report" in title or "loại" in title:
                        skip_win = child
                        break
            except tk.TclError:
                continue
    if skip_win is not None:
        grab_widget(skip_win, SHOTS / "07_skip.png")
        skip_win.destroy()

    app.destroy()
    return True


def fonts():
    candidates = [
        (Path(r"C:\Windows\Fonts\calibri.ttf"), Path(r"C:\Windows\Fonts\calibrib.ttf")),
        (Path(r"C:\Windows\Fonts\segoeui.ttf"), Path(r"C:\Windows\Fonts\segoeuib.ttf")),
        (Path(r"C:\Windows\Fonts\arial.ttf"), Path(r"C:\Windows\Fonts\arialbd.ttf")),
    ]
    for regular, bold in candidates:
        if regular.exists():
            pdfmetrics.registerFont(TTFont("Guide", str(regular)))
            pdfmetrics.registerFont(TTFont("Guide-Bold", str(bold if bold.exists() else regular)))
            return "Guide", "Guide-Bold"
    return "Helvetica", "Helvetica-Bold"


def styles():
    base, bold = fonts()
    sheet = getSampleStyleSheet()
    sheet.add(ParagraphStyle(
        "CoverTitle", fontName=bold, fontSize=26, leading=32, textColor=HEADER,
        alignment=TA_CENTER, spaceAfter=6,
    ))
    sheet.add(ParagraphStyle(
        "CoverSub", fontName=base, fontSize=12, leading=17, textColor=MUTED,
        alignment=TA_CENTER, spaceAfter=10,
    ))
    sheet.add(ParagraphStyle(
        "H1", fontName=bold, fontSize=14, leading=18, textColor=HEADER,
        spaceBefore=4, spaceAfter=8,
    ))
    sheet.add(ParagraphStyle(
        "H2", fontName=bold, fontSize=12, leading=16, textColor=ACCENT,
        spaceBefore=10, spaceAfter=4,
    ))
    sheet.add(ParagraphStyle(
        "Body", fontName=base, fontSize=10.5, leading=15.5, textColor=INK,
        alignment=TA_JUSTIFY, spaceAfter=6,
    ))
    sheet.add(ParagraphStyle(
        "BodyLeft", fontName=base, fontSize=10.5, leading=15, textColor=INK,
        alignment=TA_LEFT, spaceAfter=3,
    ))
    sheet.add(ParagraphStyle(
        "BulletBody", fontName=base, fontSize=10.5, leading=15, textColor=INK,
        leftIndent=4, spaceAfter=2,
    ))
    sheet.add(ParagraphStyle(
        "Caption", fontName=base, fontSize=9, leading=12, textColor=MUTED,
        alignment=TA_CENTER, spaceBefore=3, spaceAfter=10,
    ))
    sheet.add(ParagraphStyle(
        "StepTitle", fontName=bold, fontSize=11, leading=14, textColor=HEADER, spaceAfter=2,
    ))
    sheet.add(ParagraphStyle(
        "StepBody", fontName=base, fontSize=10.5, leading=15, textColor=INK, alignment=TA_LEFT,
    ))
    sheet.add(ParagraphStyle(
        "Badge", fontName=bold, fontSize=12, leading=14, textColor=white, alignment=TA_CENTER,
    ))
    sheet.add(ParagraphStyle(
        "Th", fontName=bold, fontSize=9, leading=12, textColor=white, alignment=TA_LEFT,
    ))
    sheet.add(ParagraphStyle(
        "Td", fontName=base, fontSize=9, leading=12.5, textColor=INK, alignment=TA_LEFT,
    ))
    sheet.add(ParagraphStyle(
        "TdBold", fontName=bold, fontSize=9, leading=12.5, textColor=INK, alignment=TA_LEFT,
    ))
    sheet.add(ParagraphStyle(
        "CardTitle", fontName=bold, fontSize=11, leading=14, textColor=white, alignment=TA_CENTER,
    ))
    sheet.add(ParagraphStyle(
        "CardBody", fontName=base, fontSize=9, leading=12.5, textColor=INK, alignment=TA_CENTER,
    ))
    sheet.add(ParagraphStyle(
        "Callout", fontName=base, fontSize=10, leading=14, textColor=INK, alignment=TA_LEFT,
    ))
    sheet.add(ParagraphStyle(
        "CalloutTitle", fontName=bold, fontSize=10, leading=13, textColor=INK,
    ))
    sheet.add(ParagraphStyle(
        "TocItem", fontName=base, fontSize=11, leading=18, textColor=INK,
    ))
    sheet.add(ParagraphStyle(
        "Footer", fontName=base, fontSize=8, leading=10, textColor=MUTED, alignment=TA_CENTER,
    ))
    sheet.add(ParagraphStyle(
        "SmallMute", fontName=base, fontSize=8.5, leading=11, textColor=MUTED, alignment=TA_CENTER,
    ))
    return sheet


class Bookmark(Flowable):
    def __init__(self, key, title, level=0):
        Flowable.__init__(self)
        self.key = key
        self.title = title
        self.level = level
        self.width = 0
        self.height = 0

    def draw(self):
        self.canv.bookmarkPage(self.key)
        self.canv.addOutlineEntry(self.title, self.key, self.level, closed=0)


def hrule():
    return HRFlowable(width="100%", thickness=0.5, color=LINE, spaceBefore=2, spaceAfter=8)


def save_logo_png():
    logo = ROOT / "tkb.ico"
    png = SHOTS / "logo.png"
    if not logo.exists():
        return None
    try:
        ico = Image.open(logo)
        frames = []
        n = getattr(ico, "n_frames", 1)
        for i in range(n):
            try:
                ico.seek(i)
                frames.append(ico.copy())
            except EOFError:
                break
        best = max(frames, key=lambda frame: frame.size[0] * frame.size[1]) if frames else ico
        best.convert("RGBA").save(png)
        return png
    except Exception:
        return None


def shot_flow(path, caption, sty, max_w=CONTENT_W, max_h=88 * mm):
    if not path.exists():
        return [Paragraph("<i>(Chưa chụp được: %s)</i>" % path.name, sty["Caption"])]
    img = Image.open(path)
    w, h = img.size
    scale = min(max_w / w, max_h / h, 1.0)
    flow = RLImage(str(path), width=w * scale, height=h * scale)
    flow.hAlign = "CENTER"
    return [KeepTogether([flow, Paragraph(caption, sty["Caption"])])]


def bullets(items, sty):
    bits = []
    for item in items:
        bits.append(ListItem(Paragraph(item, sty["BulletBody"]), leftIndent=12, bulletColor=ACCENT))
    return ListFlowable(bits, bulletType="bullet", start="•", leftIndent=14, spaceAfter=6)


def numbered(items, sty):
    bits = []
    for item in items:
        bits.append(ListItem(Paragraph(item, sty["BulletBody"]), leftIndent=12, bulletColor=ACCENT))
    return ListFlowable(bits, bulletType="1", leftIndent=16, spaceAfter=6, bulletFontName="Guide-Bold")


def step(num, title, body, sty):
    badge = Paragraph(str(num), sty["Badge"])
    inner = [
        Paragraph(title, sty["StepTitle"]),
        Paragraph(body, sty["StepBody"]),
    ]
    t = Table([[badge, inner]], colWidths=[11 * mm, CONTENT_W - 11 * mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), STEP_BG),
        ("BACKGROUND", (1, 0), (1, 0), CARD_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("LEFTPADDING", (0, 0), (0, 0), 2),
        ("RIGHTPADDING", (0, 0), (0, 0), 2),
        ("TOPPADDING", (0, 0), (0, 0), 8),
        ("BOTTOMPADDING", (0, 0), (0, 0), 8),
        ("LEFTPADDING", (1, 0), (1, 0), 8),
        ("RIGHTPADDING", (1, 0), (1, 0), 8),
        ("TOPPADDING", (1, 0), (1, 0), 5),
        ("BOTTOMPADDING", (1, 0), (1, 0), 6),
        ("BOX", (0, 0), (-1, -1), 0.3, LINE),
    ]))
    t.hAlign = "LEFT"
    return KeepTogether([t, Spacer(1, 3.5 * mm)])


def callout(kind, title, body, sty):
    bg = {"note": NOTE_BG, "tip": TIP_BG, "warn": WARN_BG}.get(kind, NOTE_BG)
    bar = {"note": HexColor("#D4AC0D"), "tip": GREEN, "warn": RED}.get(kind, HexColor("#D4AC0D"))
    inner = Paragraph("<b>%s.</b> %s" % (title, body), sty["Callout"])
    t = Table([[inner]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, 0), 3.2, bar),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    t.hAlign = "LEFT"
    return KeepTogether([t, Spacer(1, 3 * mm)])


def kv_table(rows, sty, widths=None):
    data = [[Paragraph(h, sty["Th"]) for h in rows[0]]]
    for i, row in enumerate(rows[1:]):
        styled = []
        for j, cell in enumerate(row):
            style = sty["TdBold"] if j == 0 else sty["Td"]
            styled.append(Paragraph(cell, style))
        data.append(styled)
    if widths is None:
        n = len(rows[0])
        if n == 3:
            widths = [42 * mm, 78 * mm, CONTENT_W - 120 * mm]
        elif n == 2:
            widths = [48 * mm, CONTENT_W - 48 * mm]
        else:
            widths = [CONTENT_W / n] * n
    t = Table(data, colWidths=widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), TH_BG),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("GRID", (0, 0), (-1, -1), 0.25, HexColor("#C5D0DC")),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            cmds.append(("BACKGROUND", (0, i), (-1, i), ROW_ALT))
        else:
            cmds.append(("BACKGROUND", (0, i), (-1, i), white))
    t.setStyle(TableStyle(cmds))
    t.hAlign = "LEFT"
    return KeepTogether([t, Spacer(1, 4 * mm)])


def chapter_banner(code, title, sty):
    t = Table(
        [[
            Paragraph(code, sty["Badge"]),
            Paragraph(title, sty["H1"]),
        ]],
        colWidths=[16 * mm, CONTENT_W - 16 * mm],
    )
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), HEADER),
        ("BACKGROUND", (1, 0), (1, 0), SOFT),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("LEFTPADDING", (1, 0), (1, 0), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    t.hAlign = "LEFT"
    return KeepTogether([Spacer(1, 2 * mm), t, Spacer(1, 4 * mm)])


def cover_cards(sty):
    cards = [
        ("#1", "Cài đặt", "Cài file Setup, tạo shortcut, cập nhật bản mới, gỡ app."),
        ("#2", "Cấu hình", "Khu vực, thư mục PDF, thư mục kết quả, format ngày, template, tiền ăn."),
        ("#3", "Sử dụng", "Chọn ngày → Chạy xem trước → sửa / thêm → Xác nhận xuất."),
    ]
    colors = [HexColor("#1A5276"), HexColor("#117A65"), HexColor("#B9770E")]
    cells = []
    for i, (code, title, body) in enumerate(cards):
        inner = Table(
            [
                [Paragraph(code, sty["CardTitle"])],
                [Paragraph(title, sty["CardTitle"])],
                [Paragraph(body, sty["CardBody"])],
            ],
            colWidths=[54 * mm],
        )
        inner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 1), colors[i]),
            ("BACKGROUND", (0, 2), (-1, 2), CARD_BG),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, 1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, 1), 4),
            ("TOPPADDING", (0, 2), (-1, 2), 8),
            ("BOTTOMPADDING", (0, 2), (-1, 2), 10),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("BOX", (0, 0), (-1, -1), 0.4, colors[i]),
        ]))
        cells.append(inner)
    wrap = Table([cells], colWidths=[58 * mm, 58 * mm, 58 * mm])
    wrap.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))
    wrap.hAlign = "CENTER"
    return wrap


def add_header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(HEADER)
    canvas.rect(0, PAGE_H - 11 * mm, PAGE_W, 11 * mm, fill=1, stroke=0)
    canvas.setFillColor(white)
    font_bold = "Guide-Bold" if "Guide-Bold" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"
    font = "Guide" if "Guide" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
    canvas.setFont(font_bold, 9)
    canvas.drawString(16 * mm, PAGE_H - 7.2 * mm, "AutoClaim  ·  Hướng dẫn sử dụng")
    canvas.setFont(font, 8)
    canvas.drawRightString(PAGE_W - 16 * mm, PAGE_H - 7.2 * mm, "Version 2.0")
    canvas.setFillColor(HexColor("#1A5276"))
    canvas.rect(0, 0, PAGE_W, 9 * mm, fill=1, stroke=0)
    canvas.setFillColor(white)
    canvas.setFont(font, 8)
    canvas.drawString(16 * mm, 3.4 * mm, "Cài đặt  ·  Cấu hình  ·  Sử dụng")
    canvas.drawRightString(PAGE_W - 16 * mm, 3.4 * mm, "Trang %s" % canvas.getPageNumber())
    canvas.restoreState()


def build_pdf():
    sty = styles()
    story = []
    logo = save_logo_png()
    if logo is not None:
        img = RLImage(str(logo), width=20 * mm, height=20 * mm)
        img.hAlign = "CENTER"
        story.append(img)
        story.append(Spacer(1, 4 * mm))
    story.append(Paragraph("Hướng dẫn sử dụng AutoClaim", sty["CoverTitle"]))
    story.append(Paragraph(
        "Gom báo cáo dịch vụ Mettler Toledo (CSA) thành phiếu chi phí Excel và PDF Report",
        sty["CoverSub"],
    ))
    story.append(cover_cards(sty))
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph(
        "Tài liệu này đi theo đúng thứ tự khi dùng app lần đầu: cài đặt máy → điền cấu hình → chạy claim hàng ngày. "
        "Hình là ảnh chụp cửa sổ app trên Windows. Thông tin cá nhân trên ảnh là dữ liệu mẫu.",
        sty["Body"],
    ))
    story.append(callout(
        "tip",
        "Quy tắc vàng",
        "Nút <b>Chạy</b> chỉ xem trước, chưa ghi file. Chỉ khi bấm <b>Xác nhận xuất</b> app mới tạo Excel và PDF.",
        sty,
    ))

    story.append(Paragraph("Mục lục", sty["H2"]))
    story.append(Paragraph(
        "A. Cài đặt — chạy Setup, shortcut, cập nhật, gỡ cài đặt<br/>"
        "B. Cấu hình — lần đầu bắt buộc, từng ô, template, định dạng ngày, lưu<br/>"
        "C. Sử dụng — chọn ngày, chạy, xem trước, chi phí khác, đính kèm, xuất file<br/>"
        "D. Sự cố thường gặp",
        sty["TocItem"],
    ))
    story.append(hrule())

    # ---------- A. INSTALL ----------
    story.append(Bookmark("install", "A. Cài đặt", 0))
    story.append(chapter_banner("A", "Cài đặt", sty))
    story.append(Paragraph(
        "Cài bằng file <b>AutoClaim_Setup.exe</b>. Không cần quyền Administrator. "
        "App nằm trong thư mục người dùng, không ghi vào Program Files.",
        sty["Body"],
    ))

    story.append(Paragraph("A1. Chuẩn bị", sty["H2"]))
    story.append(bullets([
        "Máy Windows 64-bit.",
        "File cài: <b>AutoClaim_Setup.exe</b>.",
        "Sẵn thư mục chứa PDF CSA (báo cáo dịch vụ) và thư mục sẽ lưu phiếu claim. Có thể tạo sau, trong bước Cấu hình.",
        "Nếu Windows hỏi SmartScreen: chọn <b>More info</b> rồi <b>Run anyway</b> (file chưa có chữ ký số).",
    ], sty))

    story.append(Paragraph("A2. Các bước trên màn hình Setup", sty["H2"]))
    story.append(step(1, "Chạy file cài",
        "Double-click <b>AutoClaim_Setup.exe</b>. Màn hình Welcome hiện ra → bấm <b>Next</b>.", sty))
    story.append(step(2, "Chọn thư mục cài",
        "Mặc định: <b>%LOCALAPPDATA%\\TaKebong\\AutoClaim</b> "
        "(thường là <b>C:\\Users\\&lt;tên đăng nhập&gt;\\AppData\\Local\\TaKebong\\AutoClaim</b>).<br/>"
        "Có thể bấm Browse để đổi. Nên giữ mặc định. Bấm <b>Next</b>.", sty))
    story.append(step(3, "Shortcut Desktop",
        "Màn hình Tasks: tích <b>Tạo shortcut trên Desktop</b> nếu muốn icon ngoài màn hình. "
        "Menu Start luôn có nhóm <b>TaKebong → AutoClaim</b>, kể cả khi không tích. Bấm <b>Next</b> rồi <b>Install</b>.", sty))
    story.append(step(4, "Mở app lần đầu",
        "Màn hình xong: có thể tích <b>Mở AutoClaim</b> rồi <b>Finish</b>. "
        "Lần sau mở bằng shortcut Desktop, hoặc Start → TaKebong → AutoClaim.", sty))

    story.append(callout(
        "note",
        "Lần mở đầu tiên",
        "Cửa sổ <b>Cấu hình</b> tự hiện. Chưa Lưu thì chưa bấm được Chạy / Chi phí khác / Đính kèm. "
        "Không đóng được cửa sổ này cho đến khi lưu thành công — xem phần B.",
        sty,
    ))

    story.append(Paragraph("A3. File được cài trên máy", sty["H2"]))
    story.append(kv_table([
        ["File", "Vai trò"],
        ["AutoClaim.exe", "Chương trình chính"],
        ["Template_Claim.xlsx", "Mẫu phiếu Excel. Chỉ copy vào nếu máy chưa có file này."],
        ["settings.dat", "Lưu khu vực, thư mục, tiền, format ngày. Chỉ tạo nếu chưa có."],
        ["tkb.ico", "Icon app"],
    ], sty, widths=[48 * mm, CONTENT_W - 48 * mm]))

    story.append(Paragraph("A4. Cài đè bản mới (cập nhật)", sty["H2"]))
    story.append(Paragraph(
        "Chạy <b>AutoClaim_Setup.exe</b> bản mới, chọn đúng thư mục đang dùng, Install.",
        sty["Body"],
    ))
    story.append(bullets([
        "<b>Được cập nhật:</b> AutoClaim.exe (và icon).",
        "<b>Không bị ghi đè:</b> Template_Claim.xlsx và settings.dat nếu đã có trên máy. "
        "Cấu hình và mẫu phiếu của bạn được giữ nguyên.",
        "Nên đóng AutoClaim trước khi cài đè (nếu đang mở, Setup có thể không ghi được exe).",
    ], sty))

    story.append(Paragraph("A5. Gỡ cài đặt", sty["H2"]))
    story.append(numbered([
        "Start → TaKebong → <b>Gỡ cài đặt AutoClaim</b>, hoặc",
        "Trong app: <b>Cấu hình</b> → nút <b>Gỡ cài đặt</b> (nếu thấy), hoặc",
        "Windows Settings → Apps → AutoClaim → Uninstall.",
    ], sty))
    story.append(callout(
        "note",
        "File claim đã xuất",
        "Gỡ app <b>không xóa</b> thư mục kết quả (Excel / PDF đã tạo). Shortcut Desktop bị gỡ cùng app.",
        sty,
    ))

    # ---------- B. SETTINGS ----------
    story.append(CondPageBreak(40 * mm))
    story.append(Bookmark("config", "B. Cấu hình", 0))
    story.append(chapter_banner("B", "Cấu hình", sty))
    story.append(Paragraph(
        "Cấu hình chỉ cần làm kỹ <b>một lần</b>. Sau đó mỗi ngày chủ yếu chạy phần C. "
        "Muốn sửa: bấm nút vàng <b>Cấu hình</b> góc trên phải.",
        sty["Body"],
    ))
    story.extend(shot_flow(
        SHOTS / "03_settings.png",
        "Hình 1. Cửa sổ Cấu hình. Ô tô hồng = thiếu hoặc sai, chưa lưu được.",
        sty, max_w=168 * mm, max_h=92 * mm,
    ))

    story.append(Paragraph("B1. Lần đầu dùng", sty["H2"]))
    story.append(numbered([
        "Mở AutoClaim → cửa sổ Cấu hình hiện ngay, <b>không có nút Đóng</b>.",
        "Nút X trên cửa sổ này không tắt được cho đến khi lưu thành công.",
        "Điền đủ các ô bắt buộc (bảng dưới). Ô sai / thiếu tô hồng.",
        "Bấm <b>Lưu cấu hình</b> (nút cam). Thành công: cửa sổ đóng, dòng log báo “Đã lưu cấu hình. Có thể dùng app.”",
        "Nút <b>Chạy</b>, <b>Chi phí khác</b>, <b>Đính kèm</b> lúc này mới bật.",
    ], sty))

    story.append(Paragraph("B2. Ý nghĩa từng ô", sty["H2"]))
    story.append(kv_table([
        ["Ô", "Điền gì", "Bắt buộc"],
        ["Khu vực", "Chỉ nhận <b>HCM</b> hoặc <b>HN</b> (chữ hoa/thường đều được). Đây là nội thành của bạn.", "Có"],
        ["Thư mục PDF (CSA)", "Folder chứa báo cáo dịch vụ PDF. Bấm <b>Chọn...</b> cho chắc, đừng gõ tay nếu dễ sai. Phải là thư mục đang tồn tại.", "Có"],
        ["Thư mục kết quả (Claim_form)", "Nơi app tạo folder HCM / TINH và file Excel + PDF. Nếu chưa có, app tạo khi xuất.", "Có"],
        ["Định dạng ngày trên PDF", "Đúng kiểu <b>Service Date</b> in trên report CSA. App không tự đoán. Excel vẫn luôn dd/mm/yyyy. Xem B4.", "Có"],
        ["Tiền ăn công tác", "Mức tiền khi không tích Qua đêm. Mặc định 120.000. Gõ 120000 hoặc 120.000 đều được.", "Có"],
        ["Tiền qua đêm", "Mức khi tích Qua đêm trên từng dòng xem trước. Mặc định 160.000.", "Có"],
        ["Template phiếu chi phí", "Chọn file Excel mẫu của bạn, <b>hoặc</b> điền 6 ô thông tin người claim (B3). Không để trống cả hai.", "Có"],
    ], sty))
    story.append(callout(
        "warn",
        "Ô hồng",
        "Bấm Lưu mà chưa đủ: log báo “Chưa lưu”. Sửa ô hồng rồi Lưu lại. "
        "Thư mục PDF phải tồn tại sẵn. Thư mục kết quả được phép chưa có.",
        sty,
    ))

    story.append(Paragraph("B3. Template — chọn một trong hai cách", sty["H2"]))
    story.append(Paragraph("<b>Cách 1 — có sẵn file Excel mẫu</b> (nên dùng nếu đã có phiếu của mình):", sty["BodyLeft"]))
    story.append(numbered([
        "Bấm <b>Chọn file...</b> → chọn file .xlsx / .xlsm.",
        "File phải có sheet tên đúng <b>MTVN-Period expenses</b>. Sai sheet thì app báo template không hợp lệ.",
        "App copy file đó thành Template_Claim.xlsx trong thư mục cài (lần sau không cần chọn lại).",
        "Đã chọn file thì <b>không cần</b> điền tên / mã NV / STK bên dưới.",
    ], sty))
    story.append(Paragraph("<b>Cách 2 — chưa có file mẫu:</b> để app ghi vào template mặc định.", sty["BodyLeft"]))
    story.append(kv_table([
        ["Ô", "Ghi chú"],
        ["Tên tiếng Việt", "Có dấu, đúng như trên phiếu."],
        ["Tên tiếng Anh", "Không dấu."],
        ["Mã nhân viên", "Mã trên hệ thống."],
        ["Số tài khoản", "STK nhận hoàn ứng."],
        ["Ngân hàng", "Tên ngân hàng."],
        ["Chi nhánh", "Chi nhánh mở STK."],
    ], sty, widths=[42 * mm, CONTENT_W - 42 * mm]))
    story.append(Paragraph(
        "Phải điền đủ cả 6 ô. App ghi vào template theo dạng <b>Tên Việt (Tên Anh)</b>. "
        "Lần sau mở lại, các ô này đã có trong settings.",
        sty["Body"],
    ))
    story.append(callout(
        "note",
        "Đổi template khi đã dùng rồi",
        "Chọn file mới hoặc sửa thông tin rồi Lưu: app hỏi <b>Ghi đè Template_Claim.xlsx đang dùng</b>. "
        "Không đồng ý thì giữ mẫu cũ. Phiếu Excel đã xuất trước đó không bị đổi.",
        sty,
    ))

    story.append(Paragraph("B4. Định dạng ngày trên PDF (Service Date)", sty["H2"]))
    story.append(Paragraph(
        "Mở một file CSA, nhìn dòng ngày trên report, chọn đúng kiểu trong danh sách. "
        "Ngày kiểu <b>03/04/2026</b> có thể là 3 tháng 4 hoặc 4 tháng 3 — vì vậy app <b>không tự nhận</b>.",
        sty["Body"],
    ))
    story.append(kv_table([
        ["Trên PDF CSA", "Chọn trong Cấu hình", "Hiện trên Excel / xem trước"],
        ["14/10/2026", "dd/mm/yyyy", "14/10/2026"],
        ["10/14/2026", "mm/dd/yyyy", "14/10/2026"],
        ["14-Oct-2026", "dd-MMM-yyyy", "14/10/2026"],
        ["2026-10-14", "yyyy-mm-dd", "14/10/2026"],
    ], sty))
    story.append(Paragraph(
        "Một số kiểu khác trong danh sách: dd.mm.yyyy, MMM dd, yyyy, dd/mm/yy... "
        "Sai format → report bị loại, popup <b>Sai format</b> (phần C5). Đổi format rồi bấm Chạy lại.",
        sty["Body"],
    ))

    story.append(Paragraph("B5. Lưu và dùng tiếp", sty["H2"]))
    story.append(bullets([
        "Bấm <b>Lưu cấu hình</b>. Không có bước “Apply” riêng.",
        "Đổi khu vực / thư mục PDF / format ngày sau này: xem trước đang hiện sẽ bị xóa, phải <b>Chạy</b> lại.",
        "Nút <b>Hướng dẫn</b> góc phải mở tóm tắt trong app. Tài liệu này là bản đủ.",
    ], sty))

    # ---------- C. USE ----------
    story.append(CondPageBreak(55 * mm))
    story.append(Bookmark("use", "C. Sử dụng hàng ngày", 0))
    story.append(chapter_banner("C", "Sử dụng hàng ngày", sty))
    story.append(Paragraph("Luồng chuẩn mỗi lần claim:", sty["BodyLeft"]))
    flow = kv_table([
        ["Bước", "Nút / chỗ bấm", "Kết quả"],
        ["1", "Phạm vi + Ngày cuối (+ Lấy ngày)", "Chốt kỳ cần gom"],
        ["2", "Chạy (xanh)", "Xem trước 2 cột, chưa ghi file"],
        ["3", "Sửa trên xem trước", "Tích Qua đêm, sửa tiền, nút − bỏ dòng"],
        ["4", "Chi phí khác / Đính kèm (nếu có)", "Khách sạn, taxi, hóa đơn, giấy đi đường"],
        ["5", "Xác nhận xuất (xanh lá)", "Ghi Excel + PDF vào thư mục kết quả"],
        ["6", "Xem Excel / Xem PDF / In PDF", "Kiểm tra rồi in"],
    ], sty, widths=[18 * mm, 62 * mm, CONTENT_W - 80 * mm])
    story.append(flow)

    story.append(Paragraph("C1. Màn hình chính", sty["H2"]))
    story.extend(shot_flow(
        SHOTS / "01_main.png",
        "Hình 2. Màn hình chính khi chưa chạy: phạm vi, ngày, các nút, hai cột xem trước trống.",
        sty, max_h=82 * mm,
    ))
    story.append(kv_table([
        ["Vùng", "Làm gì"],
        ["Cấu hình (cam)", "Mở cửa sổ phần B."],
        ["Hướng dẫn (vàng)", "Tóm tắt trong app."],
        ["Phạm vi", "1 Nội thành · 2 Tỉnh · 3 Cả hai. Chọn đúng kỳ đang claim."],
        ["Ngày cuối (HCM/HN)", "Mốc nội thành. Chỉ lấy PDF có ngày tạo file <b>sau</b> ngày này."],
        ["Ngày cuối (TINH)", "Mốc ngoại thành, cùng quy tắc."],
        ["Lấy ngày", "Điền hai mốc từ tên folder kết quả lần trước (ví dụ HCM\\20261208 → 08/12/2026)."],
        ["Chạy", "Quét PDF, hiện xem trước. Chưa ghi Excel/PDF."],
        ["Xác nhận xuất", "Khóa sau khi Chạy thành công. Bấm mới ghi file."],
        ["Mở thư mục kết quả", "Mở folder claim (sau khi xuất thì mở đúng folder vừa tạo)."],
        ["Chi phí khác", "Nhập khách sạn / taxi / chi phí tay."],
        ["Đính kèm", "Hóa đơn, giấy đi đường — nối cuối Report PDF."],
        ["Hai cột xem trước", "Trái: nội thành (HCM hoặc HN). Phải: Ngoại thành. Tiêu đề có tổng tiền."],
        ["Thanh log (xám dưới)", "Báo đang quét, đã lưu, lỗi, số dòng, số report bị loại."],
    ], sty, widths=[48 * mm, CONTENT_W - 48 * mm]))

    story.append(Paragraph("C2. Chọn ngày claim cuối", sty["H2"]))
    story.append(Paragraph(
        "Ngày cuối <b>không</b> phải ngày trên report. Đó là mốc “đã claim tới đâu”. "
        "App chỉ mở PDF CSA có <b>ngày tạo file trên đĩa sau mốc này</b>. "
        "Tên folder kết quả dạng yyyyMMdd (ví dụ 20261208) dùng khi bấm <b>Lấy ngày</b>.",
        sty["Body"],
    ))
    story.extend(shot_flow(
        SHOTS / "04_calendar.png",
        "Hình 3. Lịch chọn ngày. Bấm một ngày để điền. Mũi tên đổi tháng. Esc hoặc bấm ra ngoài để đóng.",
        sty, max_w=78 * mm, max_h=70 * mm,
    ))
    story.append(bullets([
        "Gõ tay <b>dd/mm/yyyy</b> (ví dụ 08/12/2026) hoặc bấm nút lịch cạnh ô.",
        "Nút lịch cũng có trên từng dòng Chi phí khác.",
        "Ngày không hợp lệ: ô tô hồng, không Chạy được.",
        "Để ngày sớm hơn folder đã có: khi xuất app hỏi trước khi xóa folder mới hơn — xem C7.",
    ], sty))

    story.append(Paragraph("C3. Bấm Chạy — xem trước", sty["H2"]))
    story.append(Paragraph(
        "App quét thư mục PDF (cả thư mục con). Bỏ file tên bắt đầu <b>VT</b> và file có chữ <b>coverpage</b>. "
        "Còn lại, lọc theo ngày tạo file so với ngày cuối. Đọc Service Date theo format đã chọn.",
        sty["Body"],
    ))
    story.extend(shot_flow(
        SHOTS / "02_preview.png",
        "Hình 4. Sau khi Chạy: hai cột, tổng từng vùng và Tổng cả claim. Dòng Khách sạn (xanh nhạt) là chi phí khác.",
        sty, max_h=82 * mm,
    ))
    story.append(kv_table([
        ["Thao tác trên dòng", "Hiệu lực"],
        ["Tích Qua đêm", "Ô tiền đổi sang mức qua đêm (mặc định 160.000). Bỏ tích thì về tiền ăn công tác."],
        ["Sửa số tiền tay", "Được. Sửa tay thì ô Qua đêm tự bỏ tích. Mỗi lần Chạy lại, tiền PDF reset về mặc định."],
        ["Nút − đỏ", "Bỏ dòng khỏi claim lần này (ngày không hợp lệ, không muốn xuất). Chạy lại thì dòng PDF hiện lại."],
        ["Công ty N/A", "Không điền tiền ăn, không tích Qua đêm được."],
        ["Dòng chi phí khác", "Nền xanh nhạt, nằm cuối cột đúng nhóm. Không có file PDF CSA đi kèm."],
    ], sty, widths=[42 * mm, CONTENT_W - 42 * mm]))
    story.append(callout(
        "tip",
        "Tổng tiền",
        "Tiêu đề cột HCM / Ngoại thành hiện tổng từng vùng. Dòng “Xem trước … Tổng:” là cả claim. "
        "Dùng để đối chiếu nhanh trước khi xuất.",
        sty,
    ))

    story.append(Paragraph("C4. Chi phí khác (khách sạn, taxi...)", sty["H2"]))
    story.append(Paragraph(
        "Bấm <b>Chi phí khác</b>. Mặc định nhóm <b>TINH</b>. Có thể đổi HCM/HN trên từng dòng. "
        "Một dòng = một khoản. Bấm <b>Thêm dòng</b> nếu có nhiều khoản.",
        sty["Body"],
    ))
    story.extend(shot_flow(
        SHOTS / "05_extra.png",
        "Hình 5. Popup chi phí khác — ví dụ khách sạn và taxi. Nút lịch cạnh ô Date.",
        sty, max_w=CONTENT_W, max_h=42 * mm,
    ))
    story.append(kv_table([
        ["Nút", "Hành vi"],
        ["Xác nhận (xanh)", "Đóng popup, đưa dòng xuống <b>cuối</b> cột xem trước đúng nhóm. Khi xuất, các dòng này nằm <b>cuối Excel</b>, không xen theo ngày CSA."],
        ["Đóng (cam)", "Giữ nháp trong popup, chưa đưa vào xem trước / Excel."],
        ["Xóa", "Bỏ dòng đang nhập."],
    ], sty, widths=[42 * mm, CONTENT_W - 42 * mm]))
    story.append(Paragraph(
        "Điền Date (dd/mm/yyyy), Description, và số tiền đúng cột (Hotel, Transportation, Others...). "
        "Để trống cột không dùng. Số tiền gõ 850000 hoặc 850.000.",
        sty["Body"],
    ))

    story.append(Paragraph("C5. Report bị loại khi Chạy", sty["H2"]))
    story.append(Paragraph(
        "File không vào claim thì hiện popup, mỗi report một khối. "
        "Hàng trên: <font color='#1E8449'><b>ngày</b></font> — <font color='#C0392B'><b>lý do ngắn</b></font>. "
        "Bên dưới, chữ đen: chi tiết.",
        sty["Body"],
    ))
    story.extend(shot_flow(
        SHOTS / "07_skip.png",
        "Hình 6. Hai lý do thường gặp: Trùng ngày và Sai format.",
        sty, max_w=145 * mm, max_h=72 * mm,
    ))
    story.append(kv_table([
        ["Lý do", "Nghĩa", "Cách xử lý"],
        ["Trùng ngày", "Cùng ngày có cả CSA nội thành và tỉnh. App ưu tiên bản tỉnh, bỏ bản còn lại.", "Không cần làm gì nếu đúng. Muốn lấy bản kia: đó là quy tắc cố định."],
        ["Sai format", "Dòng Service Date không khớp format đang chọn trong Cấu hình.", "Cấu hình → đổi Định dạng ngày trên PDF cho khớp report → Chạy lại."],
    ], sty))

    story.append(Paragraph("C6. Đính kèm hóa đơn / giấy đi đường", sty["H2"]))
    story.append(Paragraph(
        "Nối vào <b>cuối Report PDF</b> của đúng vùng. Không ghi vào Excel. "
        "Nhận PDF (hết các trang) và ảnh jpg/png (mỗi ảnh một trang A4).",
        sty["Body"],
    ))
    story.extend(shot_flow(
        SHOTS / "06_attach.png",
        "Hình 7. Chọn vùng → Thêm file (chọn nhiều file một lần). Hộp thoại mở sẵn thư mục kết quả.",
        sty, max_w=155 * mm, max_h=78 * mm,
    ))
    story.append(numbered([
        "Chọn <b>Vùng</b> (HCM / HN / TINH) trùng với claim sẽ nhận file.",
        "Bấm <b>Thêm file...</b>. Cửa sổ chọn file mở tại thư mục kết quả. Giữ Ctrl để chọn nhiều file.",
        "File hiện trong bảng. Nút − xóa khỏi danh sách nháp.",
        "Muốn thêm vùng khác: đổi Vùng, Thêm file lần nữa. Một file chỉ thuộc một vùng — không gắn cùng lúc cả nội thành và tỉnh.",
        "<b>Xác nhận</b>: khóa danh sách, sẽ nối khi xuất. <b>Đóng</b>: giữ nháp, chưa nối.",
    ], sty))

    story.append(Paragraph("C7. Xác nhận xuất", sty["H2"]))
    story.append(Paragraph(
        "Khi xem trước ổn: bấm <b>Xác nhận xuất</b>. App ghi theo ngày hôm nay (yyyyMMdd):",
        sty["Body"],
    ))
    story.append(kv_table([
        ["File", "Đường dẫn (ví dụ)"],
        ["Excel nội thành", "[thư mục kết quả]\\HCM\\20261212\\Claim_Summary_HCM.xlsx"],
        ["PDF nội thành", "[thư mục kết quả]\\HCM\\20261212\\Report_HCM.pdf"],
        ["Excel tỉnh", "[thư mục kết quả]\\TINH\\20261212\\Claim_Summary_TINH.xlsx"],
        ["PDF tỉnh", "[thư mục kết quả]\\TINH\\20261212\\Report_TINH.pdf"],
    ], sty, widths=[42 * mm, CONTENT_W - 42 * mm]))
    story.append(bullets([
        "Excel: dòng CSA xếp theo ngày, chi phí khác luôn ở cuối.",
        "PDF Report: trang CSA theo thứ tự, rồi mới đến file đính kèm của đúng vùng.",
        "Nếu đã có folder kết quả <b>mới hơn</b> ngày claim cuối: app hỏi trước khi xóa folder đó. Không đồng ý thì hủy xuất, không xóa gì.",
        "Excel đang mở / file đang khóa: xuất có thể thất bại — đóng file rồi xuất lại.",
    ], sty))

    story.append(Paragraph("C8. Sau khi xuất", sty["H2"]))
    story.extend(shot_flow(
        SHOTS / "08_results.png",
        "Hình 8. Hàng nút dưới xem trước: In PDF, Xem PDF, Xem Excel, Mở thư mục — từng vùng một hàng.",
        sty, max_h=82 * mm,
    ))
    story.append(kv_table([
        ["Nút", "Dùng khi nào"],
        ["Xem Excel", "Mở phiếu trong Excel. In tay từ Excel (app không tự in Excel)."],
        ["Xem PDF", "Mở Report bằng trình đọc PDF mặc định."],
        ["In PDF", "Gửi Report ra máy in mặc định."],
        ["Mở thư mục", "Mở đúng folder HCM\\yyyyMMdd hoặc TINH\\yyyyMMdd vừa ghi."],
        ["Mở thư mục kết quả (cam)", "Nếu vừa xuất: mở các folder vừa tạo. Nếu chưa xuất: mở thư mục kết quả đã cấu hình."],
    ], sty, widths=[48 * mm, CONTENT_W - 48 * mm]))

    # ---------- D. TROUBLE ----------
    story.append(CondPageBreak(50 * mm))
    story.append(Bookmark("faq", "D. Sự cố thường gặp", 0))
    story.append(chapter_banner("D", "Sự cố thường gặp", sty))
    story.append(kv_table([
        ["Hiện tượng", "Nguyên nhân / cách xử lý"],
        ["Không bấm được Chạy", "Chưa Lưu cấu hình lần đầu, hoặc đang quét/xuất. Hoàn tất phần B."],
        ["Ô hồng, chưa lưu", "Khu vực không phải HCM/HN; thư mục PDF không tồn tại; tiền không phải số; chưa có template (chọn file hoặc đủ 6 ô)."],
        ["Cấu hình không tắt được", "Đúng với lần đầu. Điền đủ rồi Lưu. Các lần sau có nút Đóng."],
        ["Chạy xong không thấy PDF", "File tên VT... hoặc coverpage bị bỏ; ngày tạo file không sau ngày cuối; PDF nằm ngoài thư mục nguồn."],
        ["Popup Sai format", "Định dạng ngày trên PDF chưa khớp Service Date. Đổi ở Cấu hình, Chạy lại."],
        ["Popup Trùng ngày", "Cùng ngày có hai CSA; app lấy bản tỉnh. Không phải lỗi."],
        ["Xem trước biến mất", "Vừa đổi khu vực / thư mục PDF / ngày / format / phạm vi. Bấm Chạy lại."],
        ["Dòng − rồi mất, Chạy lại lại hiện", "Đúng thiết kế: − chỉ bỏ cho lần xuất này. Chạy lại lấy lại dòng PDF."],
        ["Chi phí khác không ra Excel", "Mới Đóng (nháp), chưa Xác nhận. Phải Xác nhận rồi mới xuất."],
        ["Đính kèm không có trong PDF", "Chưa Xác nhận ở popup Đính kèm, hoặc gắn nhầm vùng."],
        ["Xuất lỗi / không ghi được", "Đóng Excel/PDF đang mở trùng tên; kiểm tra quyền ghi thư mục kết quả."],
        ["Cài đè mất cấu hình?", "Không. settings.dat và Template_Claim.xlsx được giữ nếu đã có trên máy."],
    ], sty, widths=[52 * mm, CONTENT_W - 52 * mm]))

    story.append(callout(
        "tip",
        "Nhắc lại",
        "Chạy = xem. Xác nhận xuất = ghi file. File VT* và coverpage không bao giờ vào claim. "
        "Excel luôn ghi ngày dd/mm/yyyy.",
        sty,
    ))

    doc = SimpleDocTemplate(
        str(OUT_PDF),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=14 * mm,
        title="Hướng dẫn sử dụng AutoClaim",
        author="TaKebong",
        subject="Cài đặt, cấu hình và sử dụng AutoClaim 2.0",
    )
    doc.build(story, onFirstPage=add_header_footer, onLaterPages=add_header_footer)
    return OUT_PDF


def main():
    if "--pdf-only" not in sys.argv:
        capture_screens()
    path = build_pdf()
    print("PDF:", path)


if __name__ == "__main__":
    main()
