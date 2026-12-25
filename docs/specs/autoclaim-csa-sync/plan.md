# PLAN: Đồng bộ CSA vào thư mục Job

## Công nghệ
| Thành phần | Lựa chọn | Lý do |
|---|---|---|
| App | HTML/JS hiện có | Không thêm thư viện |
| Ghi Job | File System Access, `showDirectoryPicker` readwrite | Job không nằm trong AppData |
| Đọc CSA gốc | `webkitdirectory` | Chrome chặn `showDirectoryPicker` với AppData |
| Lưu đường dẫn | Firebase setting theo tài khoản | Giữ cách lưu hiện tại |

## Phương án đã cân nhắc
- Phương án chọn: chọn Job một lần, mỗi lần Chạy chọn lại CSA gốc rồi copy PDF sang `Job\CSA`.
- Phương án bat/`mklink`: không chọn, vì trang web không chạy được bat và `Job\CSA` copy thì phải đồng bộ lại.

## Cấu trúc file
- Sửa `web/js/app.js`, `web/js/folders.js`, `web/js/claim-logic.js`, `web/index.html` nếu cần ô chọn thư mục.
- Test logic copy/đường dẫn trong `tests/web/logic.test.js`.

## Mô hình dữ liệu
- `OUTPUT_DIR`: đường dẫn Job, mặc định `D:\Documents\Claim\Job`.
- `SOURCE_DIR`: đường dẫn CSA gốc, giữ nguyên.
- Handle trình duyệt: `job` để ghi; `claim` là `Job\Claim_form`; quét đọc `Job\CSA`.

## Luồng xử lý chính
1. Cấu hình: lưu đường dẫn Job, chọn thư mục Job, tạo `Claim_form` và `CSA`.
2. Chạy: xác nhận CSA gốc, chọn thư mục nguồn, kiểm tra tên lá.
3. Copy PDF mới hoặc mới hơn sang `Job\CSA`, giữ thư mục con.
4. Quét `Job\CSA` theo luật ngày hiện tại.
5. Xuất file vào `Job\Claim_form\<tag>\<YYYYMMDD>\`.

## Đóng gói & chạy
Mở link app. Không cài thêm.

## Rủi ro kỹ thuật
| Rủi ro | Giảm thiểu |
|---|---|
| Mỗi lần Chạy hiện hộp chọn AppData | Báo trước trên popup xác nhận |
| Copy nhiều file chậm | Hiện số file đang đồng bộ |
| Handle Job cũ còn tên Claim_form | Chỉ nhận handle đúng tên lá của đường dẫn Job |
