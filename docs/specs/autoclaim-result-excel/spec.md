# SPEC: Kết quả xuất và file Excel claim
- Phiên bản spec: 1.0
- Ngày: 2026-12-25
- Cấp: M
- Trạng thái: Đã chốt
- Spec gốc: `docs/specs/autoclaim-web/spec.md`

## 1. Mục tiêu
Sau khi xuất, file đã lưu vào thư mục thì mở và in từ file đó. Nút Tải chỉ hiện khi không lưu được. File Excel claim mở ra phải thấy tổng và mã tài khoản. Không có số hóa đơn thì ô số hóa đơn để trống.

## 2. Người dùng & bối cảnh sử dụng
- Ai dùng: người đang dùng bản web AutoClaim.
- Tần suất: mỗi lần xuất claim hoặc OT.
- Môi trường: Chrome hoặc Edge trên Windows.

## 3. Input
| Mã | Input | Nguồn | Định dạng | File mẫu |
|---|---|---|---|---|
| I1 | File vừa xuất | Lần xuất hiện tại | xlsx hoặc PDF | |
| I2 | File Excel lỗi | Thư mục kết quả | xlsx | `D:\DOCUMENTS\Claim\Job\Claim_form\TINH\20261225\Claim_Summary_TINH_2026Dec25.xlsx` |
| I3 | Dòng chi phí khác | Popup Chi phí khác | ngày, nội dung, loại, số hóa đơn hoặc Không HĐ, số tiền | |

## 4. Output
| Mã | Output | Định dạng | Nơi lưu / tên file |
|---|---|---|---|
| O1 | Khối Kết quả xuất | Trên trang | Claim và OT |
| O2 | File Excel claim | xlsx | Giữ tên và thư mục như spec web |
| O3 | Ô số hóa đơn | Cột C sheet `MTVN-Period expenses` | Trống khi không có số hóa đơn |

## 5. Chức năng
| Mã | Chức năng | Mô tả hành vi (kiểm tra được) | Bắt buộc / Nên có |
|---|---|---|---|
| F31 | Excel đã lưu | Khi Excel claim đã ghi vào thư mục, dòng kết quả hiện đường dẫn file. Không có nút Tải | Bắt buộc |
| F32 | PDF đã lưu | Khi PDF claim hoặc PDF OT đã ghi vào thư mục, dòng kết quả có Xem và In. Hai nút đọc lại đúng file trong thư mục. Không có nút Tải | Bắt buộc |
| F33 | Không lưu được | Khi file không ghi được vào thư mục, dòng kết quả có nút Tải. PDF còn Xem và In từ file vừa tạo trên trang | Bắt buộc |
| F34 | Tổng Excel | Sau khi điền số tiền, mở file bằng Excel thì cột J từng dòng có tiền hiện tổng dòng đó. Dòng tổng hiện tổng các cột tiền. Cột J và cột N giữ công thức của mẫu | Bắt buộc |
| F35 | Ô số hóa đơn | Không có số hóa đơn thì ô cột C để trống. Có số hóa đơn thì ghi đúng số đó. Không ghi chữ `Không có hóa đơn` | Bắt buộc |

## 6. Quy tắc nghiệp vụ
- BR31: Áp dụng cho cả Claim công tác và OT Claim.
- BR32: Trình duyệt không mở được File Explorer và không chạy Excel bằng đường dẫn Windows. Đường dẫn trên dòng Excel là tên thư mục đã chọn cộng các thư mục con và tên file, ví dụ `Claim_form/TINH/20261225/Claim_Summary_TINH_2026Dec25.xlsx`.
- BR33: Xem và In PDF đã lưu đọc file từ thư mục đã chọn. Mất quyền đọc thì báo chưa mở được file trong thư mục, không tự chuyển sang bản trong bộ nhớ.
- BR34: Công thức cột J là tổng các cột tiền của dòng, như mẫu. Công thức cột N trả mã tài khoản theo cột tiền đang có số, như mẫu. Cột Chi phí khác không nằm trong công thức cột N của mẫu, nên dòng chỉ có Chi phí khác thì cột N vẫn trống.
- BR35: Khi xuất, ghi sẵn kết quả công thức vào file và yêu cầu Excel tính lại khi mở. Mở file phải thấy số, không thấy tổng bằng 0 hoặc ô trống trong khi số tiền đã có.
- BR36: Tích Không HĐ vẫn dùng để xác nhận dòng không có số hóa đơn. Ô Excel cột C để trống.
- BR37: Dòng quét từ CSA không có số hóa đơn thì cột C vẫn trống, như hiện tại.

## 7. Giao diện
Khối Kết quả xuất, từng file một dòng:
- Excel đã lưu: tên file và đường dẫn. Không có nút.
- PDF đã lưu: tên file, đường dẫn, Xem, In.
- File chưa lưu được: tên file, Tải. PDF thêm Xem, In.

## 8. Dữ liệu lưu trữ
Không thêm chỗ lưu mới. Đường dẫn lấy từ thư mục đã chọn trong phiên đang mở.

## 9. Xử lý lỗi & ngoại lệ
| Tình huống | Hành vi của app |
|---|---|
| Đã lưu PDF nhưng mất quyền đọc thư mục | Bấm Xem hoặc In thì báo chưa đọc được file trong thư mục |
| File trong thư mục đã bị xóa hoặc đổi tên | Báo không thấy file. Không tải bản khác |
| Không ghi được thư mục | Hiện Tải. PDF hiện thêm Xem và In |
| Dòng chi phí khác không có số hóa đơn | Xuất Excel, cột C trống |

## 10. Thao tác nguy hiểm & bảo vệ
| Thao tác | Cách bảo vệ |
|---|---|
| Ghi đè file trong thư mục | Giữ câu hỏi ghi đè như spec web |

## 11. Yêu cầu chuẩn (R1–R8)
| Mã | Áp dụng? | Ghi chú |
|---|---|---|
| R1 Nút Hướng dẫn | Có | Sửa câu về Tải, Xem, In cho khớp F31–F33 |
| R2 Logo TaKebong | Có | Không đổi |
| R3 Ctrl+Alt+T xem code | Có | Không đổi |
| R4 File .pyw | Không áp dụng | Bản web |
| R5 Màu + tô nổi bật | Có | Không đổi |
| R6 Popup theo cửa sổ app | Có | Không đổi |
| R7 PDF bằng reportlab | Không áp dụng | Bản web |
| R8 Lịch sử | Có | Không đổi |

## 12. Ngoài phạm vi
- Mở File Explorer hoặc mở file Excel từ trình duyệt.
- Đổi công thức mẫu, kể cả việc cột N chưa xét Chi phí khác.
- Sửa file Excel anh đã xuất trước đó. Lần xuất sau mới theo spec này.
- Đẩy GitHub, trừ khi anh yêu cầu.

## 13. Giả định
- A31: Anh mở file Excel bằng Microsoft Excel trên máy.
- A32: File mẫu gửi kèm là bản web vừa xuất, sau đó Excel đã lưu lại. Số tiền đã có. Cột J đang hiện dấu `-` vì kết quả công thức lưu trong file là 0. Tính lại toàn bộ thì tổng hiện đúng.
- A33: Tích Không HĐ cũng là trường hợp không có số hóa đơn, nên cột C để trống.

## 14. Tiêu chí hoàn thành
- Xuất claim vào thư mục: dòng Excel chỉ có đường dẫn. Dòng PDF có Xem và In, không có Tải. Xem và In dùng file trong thư mục.
- Xuất OT vào thư mục: PDF có Xem và In, không có Tải.
- Không lưu được thư mục: có nút Tải.
- File Excel mới xuất, mở bằng Excel, thấy tổng cột J và mã cột N khi dòng có tiền ở cột D đến H. Cột J và N vẫn là công thức.
- Dòng không có số hóa đơn thì cột C trống.

## Tác động ngược
- F14 và test cũ đang chờ chữ `Không có hóa đơn` trong cột C. Đổi thành ô trống.
- F16, F20, F21, khối kết quả hiện tại luôn có Tải. Đổi theo F31–F33.
- Hướng dẫn đang bảo bấm Tải sau khi xuất.

## Lịch sử thay đổi
| Ngày | Phiên bản | Thay đổi | Lý do |
|---|---|---|---|
| 2026-12-25 | 1.0 | Bản nháp | Anh chốt cách mở/in file đã lưu, báo tổng Excel không hiện, và ô số hóa đơn trống khi không có số |
| 2026-12-25 | 1.0 | Anh duyệt spec | Gate 1 |
