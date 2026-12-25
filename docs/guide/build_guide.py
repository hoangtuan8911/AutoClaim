"""Build Huong_dan_AutoClaim.pdf. Run: py -3 docs/guide/build_guide.py"""

import ctypes
import sys
import time
from pathlib import Path

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except (AttributeError, OSError):
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

IMAGE_DIR = Path(__file__).resolve().parent / "images"
PDF_PATH = ROOT / "Huong_dan_AutoClaim.pdf"

RED = "#C0392B"
BLUE = "#1A5276"
INK = "#1C2833"
MUTED = "#5D6D7E"


def _find_canvas(widget):
    if widget.winfo_class() == "Canvas":
        return widget
    for child in widget.winfo_children():
        found = _find_canvas(child)
        if found is not None:
            return found
    return None


def _grab(widget):
    from PIL import ImageGrab

    widget.update_idletasks()
    widget.update()
    x = widget.winfo_rootx()
    y = widget.winfo_rooty()
    width = max(widget.winfo_width(), 1)
    height = max(widget.winfo_height(), 1)
    return ImageGrab.grab(bbox=(x, y, x + width, y + height), all_screens=True)


def _mask_secrets(app):
    saved = {
        "emp": app.emp_code_var.get(),
        "account": app.account_var.get(),
        "bank": app.bank_var.get(),
        "branch": app.branch_var.get(),
    }
    app.emp_code_var.set("********")
    app.account_var.set("**********")
    app.bank_var.set("********")
    app.branch_var.set("********")
    return saved


def _restore_secrets(app, saved):
    app.emp_code_var.set(saved["emp"])
    app.account_var.set(saved["account"])
    app.bank_var.set(saved["bank"])
    app.branch_var.set(saved["branch"])


def _file_card(path):
    from PIL import Image, ImageDraw, ImageFont

    font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 28)
    bold = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 32)
    image = Image.new("RGB", (1400, 180), "#F4F6F7")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((16, 16, 1384, 164), radius=16, fill="#FFFFFF", outline="#D5D8DC", width=2)
    draw.text((48, 40), "AutoClaim_Setup.exe", font=bold, fill="#1A5276")
    draw.text((48, 96), "File cài đặt  ·  chạy file này để cài AutoClaim", font=font, fill="#5D6D7E")
    image.save(path)


def capture(image_dir):
    import tkinter as tk

    import AutoClaim

    image_dir.mkdir(parents=True, exist_ok=True)
    app = AutoClaim.AutoClaimApp()
    saved = None
    try:
        app.geometry("1100x700+40+30")
        app.deiconify()
        app.lift()
        app.attributes("-topmost", True)
        app.update()
        time.sleep(0.6)
        app.update()

        app.open_settings()
        popup = app._settings_popup
        popup.geometry("860x620+60+30")
        popup.lift()
        app.update()
        time.sleep(0.3)
        saved = _mask_secrets(app)
        app.update()
        canvas = _find_canvas(popup)
        if canvas is not None:
            canvas.yview_moveto(0)
        app.update()
        _grab(popup).save(image_dir / "settings_top.png")
        if canvas is not None:
            canvas.yview_moveto(1)
            app.update()
            time.sleep(0.2)
            _grab(popup).save(image_dir / "settings_ot.png")
        _restore_secrets(app, saved)
        saved = None
        popup.destroy()
        app.update()
        time.sleep(0.4)

        app._notebook.select(0)
        app.update()
        _grab(app).save(image_dir / "claim.png")

        form = app._ot_forms[0]
        app._ot_lock = True
        form["span"].set("day")
        form["day_count"].set("1")
        form["start_date"].set("13/12/2026")
        form["end_date"].set("13/12/2026")
        form["start_time"].set("07:30")
        form["end_time"].set("22:00")
        form["job"].set("Lắp đặt máy X-ray")
        form["customer"].set("Nhà máy bia Dung Quất")
        form["wo"].set("370383434")
        form["break"].set("01:00")
        app._ot_lock = False
        app._notebook.select(1)
        app.update()
        time.sleep(0.2)
        _grab(app).save(image_dir / "ot.png")
    finally:
        if saved is not None:
            _restore_secrets(app, saved)
        try:
            app.attributes("-topmost", False)
        except tk.TclError:
            pass
        app.destroy()
    _file_card(image_dir / "setup.png")


def _styles():
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
    from reportlab.lib.styles import ParagraphStyle

    return {
        "title": ParagraphStyle(
            "title", fontName="Arial-Bold", fontSize=18, leading=24,
            alignment=TA_CENTER, textColor=RED, spaceAfter=10,
        ),
        "intro": ParagraphStyle(
            "intro", fontName="Arial", fontSize=11, leading=16,
            alignment=TA_CENTER, textColor=RED, spaceAfter=3,
        ),
        "h1": ParagraphStyle(
            "h1", fontName="Arial-Bold", fontSize=14, leading=18,
            textColor=RED, spaceBefore=14, spaceAfter=6, keepWithNext=True,
        ),
        "lead": ParagraphStyle(
            "lead", fontName="Arial-Bold", fontSize=11, leading=15,
            textColor=BLUE, spaceBefore=2, spaceAfter=3,
        ),
        "body": ParagraphStyle(
            "body", fontName="Arial", fontSize=11, leading=15,
            alignment=TA_JUSTIFY, textColor=INK, spaceAfter=4,
        ),
        "field": ParagraphStyle(
            "field", fontName="Arial", fontSize=11, leading=15,
            alignment=TA_LEFT, textColor=INK, leftIndent=12, spaceAfter=2,
        ),
        "caption": ParagraphStyle(
            "caption", fontName="Arial", fontSize=9, leading=12,
            alignment=TA_CENTER, textColor=MUTED, spaceBefore=2, spaceAfter=8,
        ),
    }


def _image(path, max_width, max_height):
    from PIL import Image as PILImage
    from reportlab.platypus import Image

    with PILImage.open(path) as raw:
        width, height = raw.size
    scale = min(max_width / width, max_height / height)
    return Image(str(path), width=width * scale, height=height * scale, hAlign="CENTER")


def _field(styles, name, text):
    from reportlab.platypus import Paragraph

    return Paragraph(
        '<font color="%s"><b>%s</b></font>  %s' % (RED, name, text),
        styles["field"],
    )


def build_pdf(image_dir, destination):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        BaseDocTemplate, CondPageBreak, Frame, KeepTogether, PageTemplate, Paragraph, Spacer,
    )

    pdfmetrics.registerFont(TTFont("Arial", r"C:\Windows\Fonts\arial.ttf"))
    pdfmetrics.registerFont(TTFont("Arial-Bold", r"C:\Windows\Fonts\arialbd.ttf"))
    styles = _styles()
    story = []

    def heading(text):
        return Paragraph("<u>%s</u>" % text, styles["h1"])

    def lead(text):
        return Paragraph(text, styles["lead"])

    def body(text):
        from reportlab.platypus import Paragraph as P
        return P(text, styles["body"])

    def shot(name, caption, max_height=115 * mm):
        from reportlab.platypus import Paragraph as P
        return KeepTogether([
            Spacer(1, 2 * mm),
            _image(image_dir / name, 170 * mm, max_height),
            P(caption, styles["caption"]),
        ])

    story.append(Paragraph("<u>Hướng dẫn sử dụng AutoClaim</u>", styles["title"]))
    story.append(Paragraph("Claim công tác và OT Claim", styles["intro"]))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        "App hỗ trợ Field Tech thực hiện việc claim tiền công tác phí và OT hằng tháng.",
        styles["intro"],
    ))
    story.append(Paragraph(
        "App được viết bởi Nick Lai. Vui lòng không sử dụng nếu không có sự cho phép.",
        styles["intro"],
    ))
    story.append(Paragraph(
        "Người sử dụng chịu trách nhiệm về các vấn đề phát sinh.",
        styles["intro"],
    ))

    story.append(heading("1. Cài đặt"))
    story.append(shot("setup.png", "File dùng để cài app", 40 * mm))
    story.append(lead("Tải và chạy file AutoClaim_Setup.exe để cài đặt."))
    story.append(body(
        "Có thể chọn đường dẫn, hoặc để mặc định: "
        "C:\\Users\\&lt;tên&gt;\\AppData\\Local\\TaKebong\\AutoClaim."
    ))
    story.append(body(
        "Sau khi cài, app tự mở. Lần sau mở AutoClaim trên Desktop, hoặc trong Start &gt; TaKebong. "
        "Cùng thư mục với app có mẫu phiếu chi phí, mẫu OT Form và file hướng dẫn này."
    ))

    story.append(heading("2. Cấu hình lần đầu"))
    story.append(lead("Bấm Cấu hình ở góc trên phải. Lần đầu app tự mở cửa sổ này."))
    story.append(body(
        "Điền xong thì bấm Lưu cấu hình. Chưa lưu thì nút Chạy chưa dùng được. "
        "Đổi mẫu phiếu hoặc mẫu OT mà file đích đã có, app hỏi trước khi ghi đè."
    ))
    story.append(shot("settings_top.png", "Phần claim công tác trong Cấu hình. Mã nhân viên và tài khoản đã được che trên ảnh."))
    story.append(Paragraph("Trong đó:", styles["lead"]))
    story.append(_field(styles, "Khu vực.", "HCM hoặc HN, tùy văn phòng của bạn."))
    story.append(_field(
        styles, "Thư mục PDF (CSA).",
        "Nơi chứa các file CSA. Thường là thư mục GeneratedDocument.",
    ))
    story.append(_field(
        styles, "Thư mục kết quả (Claim_form).",
        "Nơi app xuất file Excel và PDF cuối cùng.",
    ))
    story.append(_field(
        styles, "Định dạng ngày trên PDF.",
        "Chọn đúng kiểu ngày Service Date trên report. File Excel vẫn ghi dd/mm/yyyy.",
    ))
    story.append(_field(
        styles, "Tiền ăn công tác và Tiền qua đêm.",
        "Mặc định 120.000 và 160.000. Sửa ở đây thì các lần sau dùng số mới.",
    ))
    story.append(_field(
        styles, "Template phiếu chi phí.",
        "Chọn file Excel của bạn, hoặc dùng mẫu cạnh app. "
        "Nếu chưa chọn file thì điền tên tiếng Việt, tên tiếng Anh, mã nhân viên, số tài khoản, ngân hàng và chi nhánh. "
        "Trên phiếu, tên ghi dạng Tên Việt (Tên Anh).",
    ))
    story.append(shot("settings_ot.png", "Phần OT Claim trong Cấu hình, kéo xuống cuối cửa sổ."))
    story.append(_field(
        styles, "OT - Người làm, chức danh, phòng, quản lý.",
        "Các dòng này in lên form OT.",
    ))
    story.append(_field(
        styles, "Thư mục PDF OT.",
        "Nơi lưu file PDF OT. Mặc định D:\\Documents\\Claim\\OT.",
    ))
    story.append(_field(
        styles, "Mẫu OT Form.",
        "App luôn điền từ file OT Form.docx cạnh app. Bấm Chọn file nếu muốn thay mẫu đó.",
    ))
    story.append(_field(
        styles, "OT ngoài khung, từ … đến ….",
        "Giờ hành chính là 08:15–17:15, cộng trừ 1 tiếng. "
        "Khung mặc định 07:15–18:15 không tính OT trong ngày đi làm.",
    ))
    story.append(_field(
        styles, "Ngày lễ OT.",
        "Mỗi ngày một dòng, dạng dd/mm/yyyy. Ngày có trong danh sách được tính OT cả ngày. "
        "Danh sách sửa được, không cần mạng.",
    ))
    story.append(_field(
        styles, "Ngày làm bù.",
        "Thứ Bảy hoặc Chủ nhật vẫn đi làm thì ghi vào đây. Những ngày đó bị cắt khung giờ như ngày thường.",
    ))

    story.append(CondPageBreak(80 * mm))
    story.append(heading("3. Claim công tác"))
    story.append(shot("claim.png", "Tab Claim công tác."))
    story.append(lead("Chạy chỉ xem trước. Xác nhận xuất mới ghi file."))
    story.append(body(
        "Chọn phạm vi trên cùng một hàng với ngày claim cuối: 1 Nội thành, 2 Tỉnh, hoặc 3 Cả hai. "
        "Bấm Lấy ngày nếu muốn điền mốc từ lần xuất trước."
    ))
    story.append(body(
        "Bấm Chạy để quét PDF. Con trỏ đổi thành vòng chờ cho đến khi quét xong. "
        "Xem trước chia hai cột: nội thành và tỉnh. Lúc này chưa ghi Excel hay PDF."
    ))
    story.append(body(
        "Tích Qua đêm hoặc sửa tiền ngay trên dòng. Bấm − phía sau dòng để bỏ ngày không xuất. "
        "Mỗi lần Chạy lại đưa tiền về mặc định và hiện lại dòng đã bỏ."
    ))
    story.append(body(
        "Chi phí khác dùng cho khách sạn và chi phí thêm. Bấm Thêm dòng để có thêm hàng. "
        "Xác nhận thì đưa các dòng xuống cuối xem trước, đúng cột của vùng đã chọn. Đóng chỉ giữ nháp."
    ))
    story.append(body(
        "Đính kèm dùng cho hóa đơn, giấy đi đường hoặc ảnh scan (PDF, jpg, png). "
        "Chọn vùng, bấm Thêm file (chọn được nhiều file), rồi Xác nhận để nối vào cuối report PDF của vùng đó."
    ))
    story.append(body(
        "Bấm Xác nhận xuất để ghi Excel và PDF vào thư mục kết quả. "
        "Trong lúc ghi, con trỏ cũng chuyển vòng chờ. "
        "Nếu thư mục kết quả đã có bản mới hơn ngày claim cuối, app hỏi trước khi xóa."
    ))
    story.append(body(
        "Xong thì dùng Mở thư mục kết quả, In PDF, Xem PDF hoặc Xem Excel. In Excel thì in tay trong Excel."
    ))
    story.append(body(
        "Ngày claim cuối là mốc: chỉ PDF tạo sau ngày đó mới được lấy. "
        "Cột ngày ghi đúng chuỗi dd/mm/yyyy đọc từ PDF. Tiền ăn chỉ ghi khi công ty khác N/A."
    ))

    story.append(CondPageBreak(80 * mm))
    story.append(heading("4. OT Claim"))
    story.append(shot("ot.png", "Một form OT đã điền. Đây là ví dụ, chưa xuất file."))
    story.append(lead("Mỗi form là một khoảng ngày. Xuất PDF chỉ lưu. Xuất và in mới gửi máy in."))
    story.append(body(
        "Điền ngày, giờ, job description, customer name và WO. "
        "Câu Reason trên form Word ghép thành: job description, chữ cho, tên khách, rồi - Work order: và số WO."
    ))
    story.append(body(
        "Trong ngày thì ngày kết thúc tự bằng ngày bắt đầu. "
        "Số ngày thì gõ số ngày (ví dụ 3 ngày bắt đầu 03/12 kết thúc 05/12). Sửa tay ngày kết thúc vẫn được."
    ))
    story.append(body(
        "Giờ bắt đầu và giờ kết thúc là bước 15 phút. Gõ tay hoặc chọn trong danh sách. "
        "Bấm vào giờ bắt đầu, danh sách mở quanh 07:30. Giờ kết thúc mở quanh 17:30. "
        "Giờ lẻ như 07:10 bị báo lỗi."
    ))
    story.append(body(
        "Ngày đi làm, đoạn giờ nằm trong khung 07:15–18:15 bị cắt ra. "
        "App hiện một popup: phần bỏ và phần giữ. Nếu không còn giờ OT thì không tạo file. "
        "Cuối tuần và ngày lễ giữ nguyên giờ đã nhập, kể cả 08:00–17:00. "
        "Bỏ tick Ngày lễ trên một ngày có trong danh sách thì ngày đó tính như ngày đi làm."
    ))
    story.append(body(
        "Break time mặc định 01:00. Chọn bước 15 phút, từ 00:00 đến 03:00. Số này chỉ ghi ở phần Actual trên form."
    ))
    story.append(body(
        "Ca sang ngày hôm sau thì app hỏi Tách 2 file, Giữ 1 file, hoặc Hủy. "
        "Tách thì cắt tại 00:00. Giữ thì gộp thành một dòng, ngày trên form là ngày bắt đầu. "
        "Nếu kéo dài từ hai đêm trở lên, mỗi ngày một file, không có lựa chọn gộp."
    ))
    story.append(body(
        "Làm vài ngày liền thì để một form. Làm các ngày rời nhau thì bấm Thêm ngày OT. "
        "Form mới để trống Reason và Break về 01:00. Bấm Copy từ form trước nếu muốn lấy lại job, khách hàng và WO. "
        "Không xóa được form cuối cùng."
    ))
    story.append(body(
        "Bấm Xem trước để kiểm tra dòng giờ trước khi xuất. "
        "Mỗi form có nút Xuất PDF riêng, chỉ xuất form đó. "
        "Nút Xuất PDF phía dưới xuất mọi form đang nhập. "
        "Một form rơi trọn trong giờ làm thì form đó không tạo file, các form khác vẫn xuất. "
        "Hai form cùng một ngày thì không xuất file nào và báo ngày bị trùng. "
        "Nhiều hơn 4 dòng giờ trên một file thì không xuất."
    ))
    story.append(body(
        "Mỗi ngày một file, tên dạng 2026_12_13_OT Form.pdf, lưu vào thư mục PDF OT. "
        "File đã có thì app hỏi trước khi ghi đè. Sau khi lưu, app báo số file và đường dẫn. "
        "Xuất và in hỏi một lần. Đồng ý thì lưu hết rồi mới in. Hủy thì không tạo file. "
        "In lỗi thì file PDF vẫn còn."
    ))
    story.append(body(
        "Mỗi lần xuất thành công được ghi vào lịch sử, giữ 10 lần gần nhất. "
        "Bấm Lịch sử, chọn một lần, rồi Mở lại. App hỏi trước khi thay form đang nhập."
    ))
    story.append(Spacer(1, 4 * mm))
    story.append(body(
        "Trong lúc quét PDF, ghi Excel hoặc Word đang xuất OT, con trỏ là vòng chờ. "
        "Xong hoặc gặp lỗi thì con trỏ về mũi tên. Popup hỏi ghi đè hoặc hủy vẫn dùng mũi tên thường."
    ))

    def draw_page(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(MUTED)
        canvas.setFont("Arial", 9)
        canvas.drawString(18 * mm, 10 * mm, "AutoClaim  ·  Hướng dẫn sử dụng")
        canvas.drawRightString(192 * mm, 10 * mm, "Trang %d" % doc.page)
        canvas.restoreState()

    document = BaseDocTemplate(
        str(destination), pagesize=A4,
        leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
        title="Hướng dẫn sử dụng AutoClaim", author="Nick Lai",
    )
    frame = Frame(
        document.leftMargin, document.bottomMargin, document.width, document.height, id="body",
    )
    document.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=draw_page)])
    document.build(story)
    return destination


def main():
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    capture(IMAGE_DIR)
    build_pdf(IMAGE_DIR, PDF_PATH)
    print(PDF_PATH)


if __name__ == "__main__":
    main()
