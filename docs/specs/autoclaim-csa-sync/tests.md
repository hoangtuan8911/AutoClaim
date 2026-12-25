# TESTS: Đồng bộ CSA vào thư mục Job
🔒 Trạng thái: ĐÃ KHOÁ (2026-12-25)

| Mã | Chức năng | Loại | Điều kiện / Input | Thao tác | Kết quả mong đợi | Tự động? |
|---|---|---|---|---|---|---|
| TC01 | F1 | Lỗi | Đường dẫn Job kết thúc bằng `Job` | Chọn thư mục `Claim_form` | Báo sai tên. Không nhận thư mục | Thủ công |
| TC02 | F2 | Bình thường | Job chưa có `Claim_form` và `CSA` | Chọn đúng Job | Có hai thư mục con. File cũ trong Job còn nguyên | Thủ công |
| TC03 | F4 | Bình thường | Nguồn có PDF mới | Chạy, chọn đúng CSA gốc | PDF xuất hiện trong `Job\CSA`, giữ thư mục con | Thủ công |
| TC04 | F4 | Biên | `Job\CSA` đã có cùng file, nguồn không mới hơn | Chạy lại | Không làm mất file. Vẫn quét được | Thủ công |
| TC05 | F4 | Bình thường | Nguồn có file mới hơn bản copy | Chạy lại | File trong `Job\CSA` được ghi đè | Thủ công |
| TC06 | F7 | Lỗi | Đang Chạy | Hủy chọn CSA gốc | Báo chưa chọn. Không quét | Thủ công |
| TC07 | F7 | Lỗi | Đường dẫn CSA gốc kết thúc bằng `ServiceAssignments` | Chọn thư mục khác tên | Báo sai tên. Không đồng bộ | Thủ công |
| TC08 | F3 | Bình thường | Đã đồng bộ và xem trước | Xác nhận xuất | Excel/PDF nằm trong `Job\Claim_form\<tag>\<YYYYMMDD>\` | Thủ công |
| TC09 | F6 | Bình thường | Đổi sang Job khác | Chọn Job mới, Chạy, xuất | Copy và file claim nằm ở Job mới | Thủ công |
| TC10 | F5 | Bình thường | Có report cũ hơn ngày claim cuối | Chạy | Vẫn bỏ report cũ như luật hiện tại | Có, luật ngày giữ nguyên |
| TC11 | BR1 | Bình thường | Tài khoản chưa lưu đường dẫn Job | Mở Cấu hình | Ô Job hiện `D:\Documents\Claim\Job` | Có |
| TC12 | F4 | Biên | So file nguồn và bản copy | Gọi hàm quyết định copy | File thiếu hoặc nguồn mới hơn thì copy; file đích mới hơn hoặc bằng thì bỏ qua | Có |
| TC13 | R1 | Bình thường | Đã đăng nhập | Mở Hướng dẫn | Có chọn Job, đồng bộ CSA mỗi lần Chạy, lưu claim vào Claim_form | Thủ công |
