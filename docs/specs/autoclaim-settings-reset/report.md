# BÁO CÁO HOÀN THÀNH: Chọn thư mục lưu, xóa cấu hình, giữ bản xuất cũ

## Đối chiếu spec
| Mã | Yêu cầu | Đã làm | Test | Ghi chú |
|---|---|---|---|---|
| F1 | Đường dẫn lưu bất kỳ tên, hiện đủ đường dẫn | ✅ | Thủ công chưa chọn thư mục thật | Nút chọn kiểm tra đoạn cuối đường dẫn đang nhập |
| F2 | Tạo Claim_form và CSA | ✅ | Thủ công chưa chọn thư mục thật | |
| F3 | Chạy khi đã chọn thư mục | ✅ | Chưa chạy với thư mục thật | Chưa chọn thì báo chọn thư mục lưu |
| F4 | Xóa setting tài khoản đang đăng nhập | ✅ | Chưa bấm xóa trên tài khoản thật | Giữ lịch sử |
| F5 | Sau xóa phải cấu hình lại | ✅ | Tài khoản thử chưa đủ cấu hình thì Chạy mở Cấu hình | |
| F6 | Backup thư mục ngày lúc xuất | ✅ | TC07–TC08 ✅ tên backup | Chưa xuất file thật |

## File đã tạo / sửa
- `web/js/app.js`, `web/js/claim-logic.js`, `web/js/folders.js`, `web/js/store.js`, `web/index.html`
- `tests/web/logic.test.js`
- `docs/specs/autoclaim-settings-reset/`

## Chưa kiểm chứng được
- Chọn thư mục lưu thật, xóa setting trên tài khoản của anh, và xuất khi thư mục ngày đã có.

## Hướng dẫn chạy
1. Đăng nhập. Nếu cần cài lại, mở Cấu hình, bấm **Xóa setting**.
2. Nhập đủ đường dẫn lưu, bấm **Chọn thư mục lưu**, chọn đúng thư mục ở cuối đường dẫn.
3. Điền đủ cấu hình, Lưu, rồi Chạy.
