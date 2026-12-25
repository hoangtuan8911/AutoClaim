# BÁO CÁO HOÀN THÀNH: Kết quả xuất và file Excel claim v1.0

## Đối chiếu spec
| Mã | Yêu cầu | Đã làm | Test | Ghi chú |
|---|---|---|---|---|
| F31 | Excel đã lưu chỉ hiện đường dẫn | ✅ | TC06 chưa chạy trên trình duyệt | Cần chọn thư mục lưu |
| F32 | PDF đã lưu: Xem và In từ thư mục | ✅ | TC07 chưa chạy trên trình duyệt | Cần chọn thư mục lưu |
| F33 | Không lưu được thì hiện Tải | ✅ | TC08 chưa chạy xuất thật | Máy local hiện chưa chọn thư mục lưu |
| F34 | Tổng và mã tài khoản hiện khi mở Excel | ✅ | TC01–TC03 đạt | Mở file mới bằng Excel, tổng hiện ngay |
| F35 | Không có số hóa đơn thì cột C trống | ✅ | TC04–TC05 đạt | |
| R1 | Hướng dẫn khớp khối kết quả | ✅ | TC10 đạt | Đã mở popup Hướng dẫn trên trang local |

## File đã tạo / sửa
- `web/js/claim-xlsx.js`
- `web/js/claim-logic.js`
- `web/js/folders.js`
- `web/js/app.js`
- `tests/web/logic.test.js`
- `docs/specs/autoclaim-result-excel/`

## Chưa kiểm chứng được
- Xuất claim hoặc OT vào thư mục thật, rồi bấm Xem / In. Trình duyệt tự động không chọn được thư mục Windows.
- File Excel anh gửi trước đó không bị sửa. Lần xuất sau mới có tổng sẵn.

## Quyết định nhỏ em đã tự đưa ra
- Dòng chi phí khác lưu thêm cờ Không HĐ để mở lại popup vẫn tích đúng, vì ô hóa đơn không còn giữ chữ `Không có hóa đơn`.
- Lịch sử cũ còn chữ `Không có hóa đơn` thì khi xuất vẫn để cột C trống.

## Hướng dẫn chạy
1. Mở http://127.0.0.1:8765/ hoặc link GitHub sau khi anh bảo đẩy lên.
2. Chọn thư mục lưu claim và OT, xuất lại.
3. File đã lưu: Excel hiện đường dẫn, PDF có Xem và In, không có Tải.
4. Mở Excel mới xuất: cột J hiện tổng, cột N hiện mã khi dòng có tiền từ cột D đến H.

## Đề xuất cho phiên bản sau (chưa làm)
- Đẩy bản này lên GitHub khi anh yêu cầu.
