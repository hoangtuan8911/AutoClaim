# PLAN: Tab OT Claim

## Công nghệ
| Thành phần | Lựa chọn | Lý do |
|---|---|---|
| Ngôn ngữ | Python 3, app hiện có | Tab mới nằm trong AutoClaim |
| GUI | Tkinter `ttk.Notebook` | Hai tab trên cùng cửa sổ |
| Điền form | Sửa `word/document.xml` trong bản sao docx | Giữ logo, header, footer. Điền đúng ô, đổi chữ sang màu đen |
| PDF và in | Microsoft Word qua `win32com` | Form chính thức là Word. reportlab không giữ được khung mẫu |
| Test logic | pytest | Luật giờ và câu Reason tách khỏi giao diện |

## Phương án đã cân nhắc
- Phương án chọn: một tab mới, logic giờ nằm ở hàm thuần, Word chỉ việc điền và xuất PDF.
- Phương án vẽ lại form bằng reportlab: bỏ, vì PDF sẽ lệch mẫu công ty.
- Phương án lưu docx rồi bảo anh tự xuất PDF: bỏ, vì yêu cầu là lưu PDF và in.

## Cấu trúc file
- `ot_claim.py` — luật giờ, câu Reason, ngày lễ, đọc/ghi các khóa OT.
- `AutoClaim.pyw` — tab, vùng nhập, xem trước, popup, gọi xuất PDF.
- `autoclaim_core.py` — thêm khóa OT vào `SETTING_KEYS` và giá trị mặc định khi đọc settings. Không đổi hàm claim.
- `tests/test_ot_claim.py` — test các hàm thuần.
- `docs/specs/ot-claim/` — spec, plan, tasks, tests.

## Mô hình dữ liệu
Một ca OT sau khi tính là danh sách file. Mỗi file có:

- `day` ngày của file
- `holiday` ô Ngày lễ của ngày đó
- `rows` danh sách `{start, end}` 
- `removed` các khoảng đã bỏ
- `break_time` chuỗi `HH:MM`
- `reason` chuỗi đã ghép
- `pdf_name` kiểu `2026_12_03_OT Form.pdf`

Ngày lễ và ngày làm bù trong settings là chuỗi ngày `dd/mm/yyyy` cách nhau bởi `;`.

## Luồng xử lý chính
1. Anh nhập giờ, ba ô nội dung, break time.
2. App kiểm tra ô bắt buộc và giờ hợp lệ.
3. Nếu ca sang đúng ngày hôm sau, hỏi tách hai file hay giữ một file.
4. Hàm thuần cắt giờ theo ngày lễ, cuối tuần, ngày làm bù và khung `07:15`–`18:15`.
5. Vùng xem trước hiện dòng sẽ ghi. Đổi Ngày lễ hoặc Break time thì chạy lại bước 4.
6. Xuất: chép `OT Form.docx` ra file tạm, điền ô, Word xuất PDF vào thư mục OT, xóa file tạm.
7. Hỏi in. Chọn In thì Word in các PDF vừa lưu.

Điền form theo nhãn trong bảng, không cứng một số hàng của file Triton:

- Ô giá trị cạnh `Request by`, `Position`, `Department`, `Request to (line manager)`, `Request date`, `Reason for request (details)`.
- Cụm `From:` / `To:` của Estimated và của Actual.
- Các hàng Date/Time phía dưới từng cụm. Hàng có chữ `Break time` chỉ nhận giờ nghỉ, không nhận một ca OT.
- Xóa chữ mẫu màu xanh ở các hàng giờ không dùng.
- Xóa hai đoạn `Please replace blue text...` và `Please refer to the MTVN guideline...`.

## Đóng gói & chạy
Vẫn mở `AutoClaim.pyw`. Máy xuất PDF cần Microsoft Word. Gói cài đặt hiện tại sẽ được cập nhật sau khi tab chạy đúng trên máy này. Bản này chưa dựng lại `AutoClaim_Setup.exe`.

## Rủi ro kỹ thuật
| Rủi ro | Giảm thiểu |
|---|---|
| Word không cài hoặc đang bận | Báo lỗi rõ. Không để lại PDF cắt dở. File tạm được xóa |
| python-docx làm rơi ảnh header | Không dùng python-docx để save cả file. Chỉ sửa text trong XML |
| Bọc giao diện cũ vào tab làm lệch claim công tác | Chỉ chuyển khung hiện tại vào tab 1. Test hồi quy mở app và xem một lượt claim |
| Mẫu OT bị sửa tay, lệch nhãn | Thiếu `General Information` hoặc `Break time` thì dừng, không xuất |
