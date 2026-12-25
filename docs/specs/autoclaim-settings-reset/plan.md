# PLAN: Chọn thư mục lưu, xóa cấu hình, giữ bản xuất cũ

## Công nghệ
| Thành phần | Lựa chọn | Lý do |
|---|---|---|
| App | HTML/JS hiện có | Không thêm thư viện |
| Đổi tên thư mục | File System Access | Trình duyệt không có lệnh rename trực tiếp. Đọc file sang thư mục backup rồi xóa thư mục cũ sau khi copy xong |
| Xóa cấu hình | Firebase theo uid đang đăng nhập | Đúng phạm vi anh chốt |

## Phương án đã cân nhắc
- Phương án chọn: kiểm tra tên thư mục với đoạn cuối đường dẫn anh nhập; backup bằng copy rồi mới bỏ thư mục cũ.
- So khớp cứng tên `Job`: bỏ, vì tên thư mục bất kỳ.

## Cấu trúc file
- Sửa `web/js/app.js`, `web/js/claim-logic.js`, `web/js/store.js`, `web/js/folders.js`.
- Test tên backup và điều kiện cấu hình trong `tests/web/logic.test.js`.

## Mô hình dữ liệu
- `OUTPUT_DIR`: đường dẫn đầy đủ anh nhập.
- Sau xóa: settings về mặc định trống các ô cá nhân, `SETUP_DONE` trống, template riêng bị xóa.

## Luồng xử lý chính
1. Nhập đường dẫn lưu, chọn thư mục khớp đoạn cuối, app tạo `Claim_form` và `CSA`.
2. Xóa setting: xác nhận, xóa cấu hình và template riêng, quên thư mục, mở lại Cấu hình.
3. Xác nhận xuất: nếu thư mục ngày đã có, copy sang tên backup chưa trùng, rồi tạo thư mục ngày mới và ghi file.

## Đóng gói & chạy
Mở link app.

## Rủi ro kỹ thuật
| Rủi ro | Giảm thiểu |
|---|---|
| Trình duyệt không rename thư mục | Copy đủ file sang backup rồi mới xóa thư mục cũ. Copy lỗi thì giữ thư mục cũ |
| Xóa nhầm lịch sử | Chỉ ghi settings và templates của uid hiện tại |
