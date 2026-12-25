# BÁO CÁO HOÀN THÀNH: Đồng bộ CSA vào thư mục Job v1.0

## Đối chiếu spec
| Mã | Yêu cầu | Đã làm | Test | Ghi chú |
|---|---|---|---|---|
| F1 | Chọn thư mục Job, sai tên thì không nhận | ✅ | Thủ công chưa chạy hộp chọn | Cấu hình hiện nút Chọn thư mục Job |
| F2 | Tạo Claim_form và CSA | ✅ | Thủ công chưa chọn Job thật | Tạo khi chọn Job và khi Chạy |
| F3 | Xuất và Lấy ngày dùng Claim_form | ✅ | Chưa xuất file thật | Handle claim lấy từ Job\Claim_form |
| F4 | Mỗi lần Chạy copy PDF sang Job\CSA | ✅ | TC12 ✅ | Copy file thiếu hoặc nguồn mới hơn |
| F5 | Quét sau đồng bộ, giữ luật ngày | ✅ | TC10 ✅ | Luật ngày cũ vẫn đạt |
| F6 | Đổi Job thì dùng thư mục mới | ✅ | Thủ công chưa đổi Job | Handle Job mới thay handle cũ |
| F7 | Chặn khi chưa chọn hoặc chọn sai | ✅ | Thủ công chưa bấm Chạy với thư mục thật | |
| TC11 | Đường dẫn Job mặc định | ✅ | ✅ | |

## File đã tạo / sửa
- `web/js/app.js`, `web/js/claim-logic.js`, `web/index.html`
- `tests/web/logic.test.js`
- `docs/specs/autoclaim-csa-sync/`

## Chưa kiểm chứng được
- Hộp chọn thư mục Job, hộp chọn CSA gốc, copy PDF thật, và xuất vào `Job\Claim_form`. Các bước này cần anh chọn thư mục trên máy.

## Quyết định nhỏ
- Đường dẫn cũ kết thúc bằng `Claim_form` được hiểu là thư mục cha `Job`.
- Không xóa PDF chỉ còn trong `Job\CSA`.

## Hướng dẫn chạy
1. Đăng nhập, mở Cấu hình, kiểm tra đường dẫn Job `D:\Documents\Claim\Job`.
2. Bấm **Chọn thư mục Job**, chọn đúng thư mục `Job`.
3. Bấm **Chạy**, xác nhận đường dẫn CSA, chọn thư mục `ServiceAssignments`.
4. Xem trước, rồi **Xác nhận xuất**. File nằm trong `Job\Claim_form`.

## Đề xuất cho phiên bản sau
- Không có.
