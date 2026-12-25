# TESTS: Kết quả xuất và file Excel claim
🔒 Trạng thái: ĐÃ KHOÁ (2026-12-25)

| Mã | Chức năng | Loại | Điều kiện / Input | Thao tác | Kết quả mong đợi | Tự động? |
|---|---|---|---|---|---|---|
| TC01 | F34 | Bình thường | Một dòng CSA tiền ăn 120000 và một dòng khách sạn 800000 | Điền mẫu rồi mở bằng Excel | J dòng CSA = 120000. J dòng khách sạn = 800000. Dòng tổng J bằng tổng các dòng. Cột J và N vẫn là công thức | Có, phần ghi file. Mở Excel thì thủ công |
| TC02 | F34 | Bình thường | Dòng tiền ăn 120000 | Đọc file vừa điền, chưa mở Excel | Ô J và ô N của dòng đó đã có kết quả tính sẵn. Công thức vẫn còn | Có |
| TC03 | F34 | Biên | Dòng chỉ có Chi phí khác 500000 | Điền mẫu | J của dòng = 500000. N của dòng trống, đúng công thức mẫu | Có |
| TC04 | F35 | Bình thường | Dòng chi phí khác, tích Không HĐ, không có số hóa đơn | Điền mẫu | Cột C trống. Không có chữ `Không có hóa đơn` | Có |
| TC05 | F35 | Bình thường | Dòng chi phí khác, số hóa đơn `12345` | Điền mẫu | Cột C = `12345` | Có |
| TC06 | F31 | Bình thường | Xuất claim vào thư mục thành công | Xem khối kết quả | Dòng Excel có đường dẫn. Không có nút Tải | Thủ công |
| TC07 | F32 | Bình thường | PDF claim và PDF OT đã lưu thư mục | Bấm Xem, rồi In | Mở và in đúng file trong thư mục. Không có nút Tải | Thủ công |
| TC08 | F33 | Lỗi | Không ghi được thư mục | Xuất | Có nút Tải. PDF còn Xem và In | Thủ công |
| TC09 | F32 | Lỗi | PDF đã lưu, rồi mất quyền đọc hoặc file bị xóa | Bấm Xem | Báo chưa đọc được file trong thư mục | Thủ công |
| TC10 | R1 | Bình thường | Đã đăng nhập | Mở Hướng dẫn | Câu xuất file khớp: đã lưu thì xem đường dẫn, PDF xem và in từ thư mục, chưa lưu được mới Tải | Thủ công |
| TC11 | F14 | Hồi quy | Dòng chi phí khác có nội dung và số tiền | Xác nhận, xem trước | Nội dung và số tiền vẫn hiện như trước | Thủ công |
