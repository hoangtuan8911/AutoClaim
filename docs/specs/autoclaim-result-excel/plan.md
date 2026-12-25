# PLAN: Kết quả xuất và file Excel claim

## Công nghệ
| Thành phần | Lựa chọn | Lý do |
|---|---|---|
| Giao diện kết quả | `web/js/app.js` | Khối kết quả đang nằm ở đây |
| Đọc file đã lưu | File System Access API trong `web/js/folders.js` | Đọc lại PDF từ thư mục đã chọn |
| Ghi Excel | `web/js/claim-xlsx.js` | Chỗ đang điền mẫu claim |
| Test | Vitest | Kiểm tra ô Excel và luật hóa đơn |

## Phương án đã cân nhắc
- Phương án chọn: giữ công thức mẫu. Sau khi điền tiền, ghi kết quả công thức vào file và giữ yêu cầu Excel tính lại khi mở.
- Xóa công thức, chỉ ghi số: không chọn, vì mẫu đang dùng công thức cột J và cột N.
- Chỉ bật tính lại khi mở: chưa đủ. File anh gửi đã được Excel lưu với kết quả 0, mở lại vẫn thấy tổng trống.

## Cấu trúc file
- Sửa `web/js/app.js`, `web/js/folders.js`, `web/js/claim-xlsx.js`, `web/js/claim-logic.js`
- Sửa test `tests/web/logic.test.js`
- Không sửa bản desktop

## Mô hình dữ liệu
Mỗi file trong khối kết quả thêm: đã lưu thư mục hay chưa, đường dẫn hiện trên trang, và chỗ đọc lại file nếu đã lưu.

## Luồng xử lý chính
1. Xuất file. Ghi được thư mục thì đánh dấu đã lưu và giữ đường dẫn con.
2. Vẽ khối kết quả theo F31–F33.
3. Xem hoặc In PDF đã lưu thì đọc file từ thư mục, rồi mở hoặc in.
4. Điền Excel: ghi ngày, nội dung, số tiền. Cột C chỉ ghi khi có số hóa đơn.
5. Tính kết quả công thức cột J, cột N, dòng tổng. Ghi kết quả đó vào file, giữ công thức.

## Đóng gói & chạy
Trang tĩnh như hiện tại. Chưa đẩy GitHub trong lần này.

## Rủi ro kỹ thuật
| Rủi ro | Giảm thiểu |
|---|---|
| Trình duyệt không trả đường dẫn ổ đĩa đầy đủ của thư mục lưu | Hiện tên thư mục đã chọn cộng đường dẫn con |
| Excel tin kết quả cũ trong file | Ghi kết quả đúng và yêu cầu tính lại khi mở |
| Đọc PDF từ thư mục mất quyền | Báo lỗi, không im lặng dùng bản khác |
