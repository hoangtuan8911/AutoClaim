# TESTS: Tab OT Claim
🔒 Trạng thái: ĐÃ KHOÁ (2026-12-17)

Khung giờ trong mọi test logic là `07:15`–`18:15`, trừ khi test nói một khung khác.
Ngày lễ mặc định và ngày làm bù mặc định là danh sách mục 6.4 của spec. `22/08/2026` chỉ có trong test nào nói rằng ngày đó đã được thêm vào ngày làm bù.

| Mã | Chức năng | Loại | Điều kiện / Input | Thao tác | Kết quả mong đợi | Tự động? |
|---|---|---|---|---|---|---|
| TC01 | F4 | Bình thường | Thứ Tư 03/12/2026, 06:00–20:00 | Tính OT | 2 dòng: 06:00–07:15 và 18:15–20:00. Phần bỏ: 07:15–18:15 | Có |
| TC02 | F4, F5 | Lỗi nghiệp vụ | Thứ Tư 09:00–17:00 | Tính OT | Không còn dòng. Lý do: cả ca nằm trong khung. Không có tên file | Có |
| TC03 | F4 | Biên | Thứ Tư 07:15–18:15 | Tính OT | Không còn dòng | Có |
| TC04 | F4 | Biên | Thứ Tư 07:14–07:16 và 18:14–18:16, nhập thành hai lần tính riêng | Tính OT | Lần 1 giữ 07:14–07:15. Lần 2 giữ 18:15–18:16 | Có |
| TC05 | F3 | Bình thường | Thứ Bảy 31/10/2026, 08:00–17:00 | Tính OT | 1 dòng 08:00–17:00. Không bỏ phút nào | Có |
| TC06 | F3 | Bình thường | 01/01/2026, 08:00–17:00, ô Ngày lễ theo danh sách | Tính OT | 1 dòng 08:00–17:00. Không bỏ phút nào | Có |
| TC07 | F3 | Bình thường | 27/04/2026, 08:15–17:15 | Tính OT | 1 dòng nguyên ca. Đây là nghỉ bù Giỗ Tổ | Có |
| TC08 | F3 | Biên | 22/08/2026 đã thêm vào ngày làm bù, 08:00–19:00, ô Ngày lễ tắt | Tính OT | Chỉ giữ 18:15–19:00 | Có |
| TC09 | F3 | Bình thường | 03/12/2026, 08:00–20:00, anh bật Ngày lễ | Tính OT | Giữ 08:00–20:00 | Có |
| TC10 | F3 | Bình thường | 01/01/2026, 08:00–20:00, anh tắt Ngày lễ | Tính OT | Chỉ giữ 18:15–20:00 | Có |
| TC11 | F6 | Bình thường | Thứ Sáu 18:15 04/12/2026 đến thứ Bảy 10:00 05/12/2026, chọn Giữ 1 file | Tính OT | 1 file, 1 dòng 18:15 04/12 → 10:00 05/12. Request date của file là 04/12/2026 | Có |
| TC12 | F6 | Bình thường | Thứ Tư 06:00 02/12/2026 đến thứ Năm 20:00 03/12/2026, chọn Tách 2 file | Tính OT | File 02/12: 06:00–07:15 và 18:15–00:00 ngày 03/12. File 03/12: 00:00–07:15 và 18:15–20:00 | Có |
| TC13 | F7 | Biên | 01/12/2026 20:00 đến 03/12/2026 20:00 | Tính OT | 3 file, mỗi ngày một file. Không có lựa chọn gộp | Có |
| TC14 | F8 | Bình thường | Job `Lắp đặt máy X-ray`, Customer `Nhà máy bia Dung Quất`, WO `370383434` | Ghép Reason | `Lắp đặt máy X-ray cho Nhà máy bia Dung Quất - Work order: 370383434` | Có |
| TC15 | F2 | Bình thường | Mở Cấu hình, thêm 01/06/2026 vào ngày lễ, lưu, mở lại | Xem settings | Ngày 01/06/2026 còn trong danh sách. Các khóa claim công tác giữ nguyên | Thủ công |
| TC16 | F2 | Lỗi | Xóa đường dẫn mẫu | Xuất PDF | Báo chưa có mẫu. Không tạo PDF | Thủ công |
| TC17 | F5, F12 | Bình thường | Ca TC01 | Xem trước | Popup hoặc vùng xem trước có khoảng bị bỏ 07:15–18:15 và hai dòng được giữ. Break time hiện `01:00`, sửa thành `00:30` thì bản xem trước đổi theo | Thủ công |
| TC18 | F6 | Bình thường | Ca sang ngày hôm sau | Bấm Xuất PDF | Popup có Tách 2 file, Giữ 1 file, Hủy. Hủy thì chưa có PDF mới | Thủ công |
| TC19 | F9 | Bình thường | Một ngày cuối tuần, break `01:00`, đủ 3 ô nội dung | Điền docx tạm từ `OT Form.docx` | Request by, chức danh, phòng, quản lý, Reason, From/To, một dòng giờ ở Estimated và Actual, Break time `01:00` chỉ ở Actual. Chữ ký trống. Hai câu Please... không còn. Chữ mới màu đen. File gốc không đổi nội dung | Có |
| TC20 | F9 | Biên | Ca TC01, hai dòng | Điền docx tạm | Estimated và Actual đều có đúng 2 dòng giờ. Hàng Break time không bị ghi thành một ca | Có |
| TC21 | F10 | Bình thường | Ca 31/10/2026 08:00–17:00 | Xuất PDF | Có file `D:\Documents\Claim\OT\2026_10_31_OT Form.pdf`. Mở PDF thấy đúng giờ và Reason. Không có docx mới trong thư mục OT | Thủ công |
| TC22 | F10 | Lỗi | PDF cùng tên đã có, chọn không ghi đè | Xuất PDF | File cũ giữ nguyên | Thủ công |
| TC23 | F10 | Lỗi | Tắt Word hoặc máy không có Word | Xuất PDF | Báo cần Microsoft Word. Không có PDF 0 byte | Thủ công |
| TC24 | F11 | Bình thường | PDF vừa lưu, chọn Không in | Trả lời popup | Không có lệnh in. File PDF vẫn mở được | Thủ công |
| TC25 | F11 | Bình thường | PDF vừa lưu, chọn In | Trả lời popup | Word gửi PDF đó tới máy in mặc định | Thủ công |
| TC26 | F1 | Hồi quy | App có tab mới | Mở app, tab Claim công tác, bấm bước xem trước claim như hiện tại | Tab Claim công tác vẫn là tab đầu. Xem trước claim ra cùng kiểu kết quả như trước tab OT | Thủ công |
| TC27 | R1, R3 | Bình thường | App đang mở | Hướng dẫn, rồi Ctrl+Alt+T | Hướng dẫn có mục OT. Popup mã nguồn có code tab OT | Thủ công |
| TC28 | F4 | Lỗi | Ca tính ra 5 dòng giờ | Xuất | Không tạo PDF. Báo form chỉ chứa 4 dòng | Có |
| TC29 | F8 | Lỗi | Bỏ trống WO | Xuất PDF | Không tạo file. Ô WO được báo | Thủ công |

## Bổ sung spec 1.1
🔒 Trạng thái: ĐÃ KHOÁ (2026-12-17)

Các dòng TC01–TC29 ở trên giữ nguyên.

| Mã | Chức năng | Loại | Điều kiện / Input | Thao tác | Kết quả mong đợi | Tự động? |
|---|---|---|---|---|---|---|
| TC30 | F13 | Bình thường | Form 1: 03/12/2026 18:15–20:00. Form 2: 05/12/2026 08:00–12:00, thứ Bảy | Tính cả hai form | 2 file: `2026_12_03_OT Form.pdf` và `2026_12_05_OT Form.pdf`. Ngày 05/12 giữ 08:00–12:00 | Có |
| TC31 | F13 | Lỗi | Hai form cùng ra tên PDF 03/12/2026 | Xuất | Không tạo file nào. Báo ngày bị trùng | Có |
| TC32 | F14 | Lỗi | Giờ `07:10` | Kiểm tra ô giờ | Không xuất. Báo giờ phải là bước 15 phút | Có |
| TC33 | F2 | Bình thường | Chạy từ thư mục app | Đường dẫn mẫu mặc định | Trỏ tới `OT Form.docx` cạnh app | Có |
| TC34 | F11, F13 | Bình thường | Hai form ngày rời, mẫu có sẵn | Bấm Xuất và in, đồng ý | Hai PDF trong thư mục OT. Một câu hỏi trước khi ghi. Sau đó cả hai được gửi in | Thủ công |
| TC35 | F13 | Bình thường | Form 1 đã có job, customer, WO | Bấm Thêm ngày OT, rồi Copy từ form trước | Form 2 mở ra với ba ô Reason trống và break `01:00`. Bấm copy thì ba ô bằng Form 1. Xóa được Form 2. Không xóa khi chỉ còn một form | Thủ công |
| TC37 | F15 | Bình thường | Ngày bắt đầu 03/12/2026, Trong ngày | Tính ngày kết thúc | 03/12/2026 | Có |
| TC38 | F15 | Bình thường | Ngày bắt đầu 03/12/2026, số ngày 3 | Tính ngày kết thúc | 05/12/2026 | Có |
| TC39 | F15 | Bình thường | Bắt đầu 03/12/2026, sửa tay kết thúc 06/12/2026 | Đếm số ngày | 4 ngày | Có |
| TC40 | F16 | Bình thường | Xuất được một PDF | Xuất PDF | Popup hiện số file và đường dẫn đã lưu | Thủ công |
| TC36 | F14 | Bình thường | Mở ô giờ | Chọn giờ | Danh sách có `00:00`, `00:15`, … `23:45`. Break có `00:00` … `03:00` | Thủ công |
