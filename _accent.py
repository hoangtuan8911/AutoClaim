from pathlib import Path

PAIRS = [
    (
        "AUTO CLAIM dung de gom bao cao dich vu Mettler Toledo thanh phieu chi phi.\n\n"
        "1. Bam Hien cau hinh neu can doi khu vuc, thu muc, tien an / tien qua dem, roi Luu.\n"
        "2. Chon pham vi va ngay claim cuoi (cung mot hang). Bam Lay ngay neu muon dien tu lich su.\n"
        "3. Bam Chay de quet PDF. Ket qua xem truoc chia 2 cot: noi thanh | TINH.\n"
        "4. Tich Qua dem hoac sua tien tung dong. Moi lan Chay se reset tien ve mac dinh.\n"
        "5. Nhap them khach san / chi phi khac neu can (mac dinh nhom TINH).\n"
        "6. Bam Xac nhan xuat de ghi Excel va PDF.\n"
        "7. Mo thu muc ket qua, In PDF, hoac Xem PDF. Khong co cau hoi Yes/No.\n\n"
        "Ngay claim cuoi la moc: chi PDF tao sau ngay do moi duoc lay.\n"
        "Neu de ngay som hon thu muc da co, app hoi truoc khi xoa.\n\n"
        "Cot ngay ghi dung chuoi dd/mm/yyyy doc tu PDF, khong cong them ngay.\n"
        "Tien an chi ghi khi cong ty khac N/A.\n"
        "Logo WMF tren mau Excel duoc giu lai sau khi luu.\n"
        "Ctrl+Alt+T mo ma nguon ngay trong cua so nay.\n"
        "File template nam canh AutoClaim.pyw, khong co o chon template.",
        "AUTO CLAIM dùng để gom báo cáo dịch vụ Mettler Toledo thành phiếu chi phí.\n\n"
        "1. Bấm Hiện cấu hình nếu cần đổi khu vực, thư mục, tiền ăn / tiền qua đêm, rồi Lưu.\n"
        "2. Chọn phạm vi và ngày claim cuối (cùng một hàng). Bấm Lấy ngày nếu muốn điền từ lịch sử.\n"
        "3. Bấm Chạy để quét PDF. Kết quả xem trước chia 2 cột: nội thành | TINH.\n"
        "4. Tích Qua đêm hoặc sửa tiền từng dòng. Mỗi lần Chạy sẽ reset tiền về mặc định.\n"
        "5. Nhập thêm khách sạn / chi phí khác nếu cần (mặc định nhóm TINH).\n"
        "6. Bấm Xác nhận xuất để ghi Excel và PDF.\n"
        "7. Mở thư mục kết quả, In PDF, hoặc Xem PDF. Không có câu hỏi Yes/No.\n\n"
        "Ngày claim cuối là mốc: chỉ PDF tạo sau ngày đó mới được lấy.\n"
        "Nếu để ngày sớm hơn thư mục đã có, app hỏi trước khi xóa.\n\n"
        "Cột ngày ghi đúng chuỗi dd/mm/yyyy đọc từ PDF, không cộng thêm ngày.\n"
        "Tiền ăn chỉ ghi khi công ty khác N/A.\n"
        "Logo WMF trên mẫu Excel được giữ lại sau khi lưu.\n"
        "Ctrl+Alt+T mở mã nguồn ngay trong cửa sổ này.\n"
        "File template nằm cạnh AutoClaim.pyw, không có ô chọn template.",
    ),
    (
        "AUTO CLAIM dang chay o cua so khac (hoac process cu chua tat).\n"
        "Hay tim cua so dang mo tren thanh taskbar.\n"
        "Neu khong thay, mo Task Manager tat pythonw.exe cua AutoClaim roi mo lai.",
        "AUTO CLAIM đang chạy ở cửa sổ khác (hoặc process cũ chưa tắt).\n"
        "Hãy tìm cửa sổ đang mở trên thanh taskbar.\n"
        "Nếu không thấy, mở Task Manager tắt pythonw.exe của AutoClaim rồi mở lại.",
    ),
    ("Khong mo duoc AUTO CLAIM:", "Không mở được AUTO CLAIM:"),
    ("San sang. Cau hinh duoc tai tu settings.dat canh file chuong trinh.", "Sẵn sàng. Cấu hình được tải từ settings.dat cạnh file chương trình."),
    ("An de danh cho cho bang ket qua.", "Ẩn để dành chỗ cho bảng kết quả."),
    ("Thu muc ket qua (Claim_form)", "Thư mục kết quả (Claim_form)"),
    ("Thu muc PDF (CSA)", "Thư mục PDF (CSA)"),
    ("Tien an cong tac", "Tiền ăn công tác"),
    ("Tien qua dem", "Tiền qua đêm"),
    ("Mac dinh 120000", "Mặc định 120000"),
    ("Mac dinh 160000", "Mặc định 160000"),
    ("Noi thanh / Tinh", "Nội thành / Tỉnh"),
    ("Hien cau hinh", "Hiện cấu hình"),
    ("An cau hinh", "Ẩn cấu hình"),
    ("Luu cau hinh", "Lưu cấu hình"),
    (" Cau hinh ", " Cấu hình "),
    (" Chay claim ", " Chạy claim "),
    ("1 Noi thanh", "1 Nội thành"),
    ("2 Tinh", "2 Tỉnh"),
    ("3 Ca hai", "3 Cả hai"),
    ("Pham vi", "Phạm vi"),
    ("Lay ngay", "Lấy ngày"),
    ("Xac nhan xuat", "Xác nhận xuất"),
    ("Mo thu muc ket qua", "Mở thư mục kết quả"),
    ("Chay = xem truoc. Xac nhan xuat moi ghi file.", "Chạy = xem trước. Xác nhận xuất mới ghi file."),
    (" Xem truoc (tich Qua dem / sua tien tren tung dong) ", " Xem trước (tích Qua đêm / sửa tiền trên từng dòng) "),
    (" Hoa don khach san va chi phi khac (nhap tay) ", " Hóa đơn khách sạn và chi phí khác (nhập tay) "),
    ("Them dong", "Thêm dòng"),
    ("Khu vuc", "Khu vực"),
    ("HCM hoac HN", "HCM hoặc HN"),
    ("Chon...", "Chọn..."),
    ("Qua dem", "Qua đêm"),
    ("Ngay cuoi (TINH)", "Ngày cuối (TINH)"),
    ("Ngay cuoi (%s)", "Ngày cuối (%s)"),
    ("Tien an", "Tiền ăn"),
    ("Nhom", "Nhóm"),
    ("Da dien ngay claim cuoi tu thu muc ket qua.", "Đã điền ngày claim cuối từ thư mục kết quả."),
    ("Khong thay lich su claim. Hay nhap ngay dd/mm/yyyy.", "Không thấy lịch sử claim. Hãy nhập ngày dd/mm/yyyy."),
    ("Da luu settings.dat.", "Đã lưu settings.dat."),
    ("Da xoa xem truoc vi cau hinh quet da doi. Bam Chay lai.", "Đã xóa xem trước vì cấu hình quét đã đổi. Bấm Chạy lại."),
    ("Dong tay %s: ngay hoac so tien khong hop le.", "Dòng tay %s: ngày hoặc số tiền không hợp lệ."),
    ("Dong xem truoc %s (%s): tien an khong hop le.", "Dòng xem trước %s (%s): tiền ăn không hợp lệ."),
    ("Chua quet. O to do can sua (khu vuc, thu muc PDF, hoac ngay).", "Chưa quét. Ô tô đỏ cần sửa (khu vực, thư mục PDF, hoặc ngày)."),
    ("Ngay claim cuoi khong hop le.", "Ngày claim cuối không hợp lệ."),
    ("Dang quet PDF. Chua ghi Excel hay PDF.", "Đang quét PDF. Chưa ghi Excel hay PDF."),
    ("Xem truoc %s dong tu PDF. Tich Qua dem hoac sua tien neu can, roi bam Xac nhan xuat.", "Xem trước %s dòng từ PDF. Tích Qua đêm hoặc sửa tiền nếu cần, rồi bấm Xác nhận xuất."),
    ("Hay bam Chay de xem truoc, roi moi xac nhan xuat.", "Hãy bấm Chạy để xem trước, rồi mới xác nhận xuất."),
    ("Chua xuat. O to do can sua (khu vuc, thu muc PDF, tien an, tien qua dem, hoac ngay).", "Chưa xuất. Ô tô đỏ cần sửa (khu vực, thư mục PDF, tiền ăn, tiền qua đêm, hoặc ngày)."),
    ("Khong co dong de xuat.", "Không có dòng để xuất."),
    ("Khong tao duoc thu muc ket qua: %s", "Không tạo được thư mục kết quả: %s"),
    ("Da huy xuat. Khong xoa thu muc %s.", "Đã hủy xuất. Không xóa thư mục %s."),
    ("Da xoa thu muc %s moi hon %s: %s", "Đã xóa thư mục %s mới hơn %s: %s"),
    ("Dang ghi Excel va PDF...", "Đang ghi Excel và PDF..."),
    ("Chua co thu muc ket qua.", "Chưa có thư mục kết quả."),
    ("Thu muc ket qua chua ton tai.", "Thư mục kết quả chưa tồn tại."),
    ("Khong mo duoc %s: %s", "Không mở được %s: %s"),
    ("Da gui lenh in: %s", "Đã gửi lệnh in: %s"),
    ("Xoa thu muc ket qua", "Xóa thư mục kết quả"),
    ("Reset ngay %s se XOA thu muc [%s] moi hon ngay nay:", "Reset ngày %s sẽ XÓA thư mục [%s] mới hơn ngày này:"),
    ("Xoa va xuat", "Xóa và xuất"),
    ("Khong xoa", "Không xóa"),
    ("Loi quet", "Lỗi quét"),
    ("Loi xuat", "Lỗi xuất"),
    ("Ma nguon", "Mã nguồn"),
    ("(khong doc duoc: %s)", "(không đọc được: %s)"),
    ("AUTO CLAIM - LOI", "AUTO CLAIM - LỖI"),
    ("Huong dan", "Hướng dẫn"),
    ("Mo thu muc", "Mở thư mục"),
    ('text="Chay"', 'text="Chạy"'),
    ('text="Xoa"', 'text="Xóa"'),
    ('text="Dong"', 'text="Đóng"'),
    ('text="%s: %s dong"', 'text="%s: %s dòng"'),
    ('self.log("Mo: %s" % path)', 'self.log("Mở: %s" % path)'),
    ("Thieu thu vien. Hay chay: py -m pip install pdfplumber PyPDF2 openpyxl", "Thiếu thư viện. Hãy chạy: py -m pip install pdfplumber PyPDF2 openpyxl"),
    ("Khong thay template: %s", "Không thấy template: %s"),
    ("Trung ngay %s [%s]: uu tien file tinh %s.", "Trùng ngày %s [%s]: ưu tiên file tỉnh %s."),
    ("Bo qua file trung ngay noi thanh: %s (%s).", "Bỏ qua file trùng ngày nội thành: %s (%s)."),
    ("Khop [%s]: %s - %s", "Khớp [%s]: %s - %s"),
    ("[%s]: khong co du lieu moi, bo qua.", "[%s]: không có dữ liệu mới, bỏ qua."),
    ("Khong the xoa thu muc cu (file dang mo): %s", "Không thể xóa thư mục cũ (file đang mở): %s"),
    ("[%s]: khong co PDF de gop, chi ghi Excel.", "[%s]: không có PDF để gộp, chỉ ghi Excel."),
    ("Da luu [%s]: %s dong -> %s", "Đã lưu [%s]: %s dòng -> %s"),
    ("In PDF chi chay tren Windows.", "In PDF chỉ chạy trên Windows."),
]


def main():
    files = [
        Path(r"D:\TEMP\AUTOCLAIM\AutoClaim.pyw"),
        Path(r"D:\TEMP\AUTOCLAIM\autoclaim_core.py"),
    ]
    for path in files:
        text = path.read_text(encoding="utf-8")
        orig = text
        missing = []
        for old, new in PAIRS:
            if old not in text:
                missing.append(old[:80])
            else:
                text = text.replace(old, new)
        path.write_text(text, encoding="utf-8")
        print(path.name, "changed" if text != orig else "unchanged")
        for item in missing:
            print("  MISSING:", item)


if __name__ == "__main__":
    main()
