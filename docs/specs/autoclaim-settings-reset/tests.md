# TESTS: Chọn thư mục lưu, xóa cấu hình, giữ bản xuất cũ
🔒 Trạng thái: ĐÃ KHOÁ (2026-12-25)

| Mã | Chức năng | Loại | Điều kiện / Input | Thao tác | Kết quả mong đợi | Tự động? |
|---|---|---|---|---|---|---|
| TC01 | F1 | Bình thường | Đường dẫn kết thúc bằng `ClaimData` | Chọn thư mục `ClaimData` | Nhận thư mục. Tạo `Claim_form` và `CSA` | Thủ công |
| TC02 | F1 | Lỗi | Đường dẫn kết thúc bằng `ClaimData` | Chọn thư mục tên khác | Báo sai tên. Không nhận | Thủ công |
| TC03 | F3 | Bình thường | Đã cấu hình đủ và đã chọn thư mục lưu | Bấm Chạy | Không dừng vì tên thư mục khác `Job` | Thủ công |
| TC04 | F4 | Bình thường | Đã có cấu hình và lịch sử | Xóa setting, xác nhận | Ô cấu hình về trạng thái app mới. Lịch sử còn | Thủ công |
| TC05 | F4 | Lỗi | Hộp xác nhận xóa | Bấm Hủy | Cấu hình giữ nguyên | Thủ công |
| TC06 | F5 | Bình thường | Vừa xóa setting | Bấm Chạy | Mở Cấu hình. Chưa quét | Thủ công |
| TC07 | F6 | Bình thường | Đã có thư mục `20261217`, ngày xuất `20261225` | Xác nhận xuất vào thư mục đó | Thư mục cũ thành `20261217_backup20261225`. File mới nằm trong thư mục ngày mới | Có, tên backup |
| TC08 | F6 | Biên | Đã có `20261217_backup20261225` | Xuất lại | Tên backup tiếp theo là `20261217_backup20261225_2` | Có |
| TC09 | F6 | Bình thường | Chưa có thư mục ngày | Xác nhận xuất | Tạo thư mục ngày. Không tạo backup | Thủ công |
| TC10 | R1 | Bình thường | Đã đăng nhập | Mở Hướng dẫn | Có câu xóa setting và backup thư mục ngày | Thủ công |
