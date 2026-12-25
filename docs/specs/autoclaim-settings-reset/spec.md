# SPEC: Chọn thư mục lưu, xóa cấu hình, giữ bản xuất cũ
- Phiên bản spec: 1.0
- Ngày: 2026-12-25
- Cấp: M
- Trạng thái: Đã chốt

## 1. Mục tiêu
Thư mục lưu claim nhận mọi tên. Ô cấu hình hiện đủ đường dẫn. Có nút xóa cấu hình của tài khoản đang đăng nhập để cài lại từ đầu. Khi xuất, nếu thư mục ngày đã có thì đổi tên thư mục cũ thành bản backup, không xóa.

## 2. Người dùng & bối cảnh sử dụng
- Ai dùng: người đã đăng nhập AutoClaim web.
- Tần suất: mỗi lần cấu hình lại hoặc xuất claim.
- Môi trường: Chrome hoặc Edge trên Windows.

## 3. Input
| Mã | Input | Nguồn | Định dạng | File mẫu |
|---|---|---|---|---|
| I1 | Đường dẫn thư mục lưu | Ô cấu hình, anh nhập đủ đường dẫn | chữ | `D:\Documents\Claim\Job` hoặc đường dẫn khác |
| I2 | Thư mục lưu | Nút chọn thư mục | thư mục trên máy | Tên bất kỳ, khớp đoạn cuối đường dẫn |
| I3 | Nút Xóa setting | Cấu hình | bấm nút | |

## 4. Output
| Mã | Output | Định dạng | Nơi lưu |
|---|---|---|---|
| O1 | Cấu hình đã xóa | dữ liệu tài khoản | Firebase, chỉ tài khoản đang đăng nhập |
| O2 | Thư mục backup | thư mục | cạnh thư mục ngày cũ, ví dụ `20261217_backup20261225` |
| O3 | File claim mới | Excel, PDF | thư mục ngày mới trong `Claim_form` |

## 5. Chức năng
| Mã | Chức năng | Mô tả hành vi (kiểm tra được) | Bắt buộc / Nên có |
|---|---|---|---|
| F1 | Đường dẫn lưu bất kỳ tên | Ô đường dẫn lưu hiện đủ đường dẫn đã lưu. Không bắt tên thư mục là `Job`. Chọn thư mục thì tên thư mục phải khớp đoạn cuối đường dẫn đã nhập. Sai tên thì báo, không nhận | Bắt buộc |
| F2 | Tạo thư mục con | Sau khi chọn đúng thư mục lưu, app tạo `Claim_form` và `CSA` bên trong nếu chưa có | Bắt buộc |
| F3 | Chạy khi đã chọn thư mục | Đã lưu cấu hình đủ và đã chọn đúng thư mục lưu thì **Chạy** đi tiếp bước xác nhận CSA. Chưa chọn thì báo chọn thư mục lưu, không để dòng trạng thái đứng ở **Sẵn sàng.** | Bắt buộc |
| F4 | Xóa setting | Cấu hình có nút **Xóa setting**. Hỏi xác nhận. Đồng ý thì xóa toàn bộ cấu hình và template riêng của tài khoản đang đăng nhập, quên thư mục lưu đã chọn. Lịch sử claim, lịch sử OT và khoản theo dõi giữ nguyên | Bắt buộc |
| F5 | Cấu hình lại từ đầu | Sau khi xóa, **Chạy** mở Cấu hình. Phải nhập lại và lưu đủ các ô bắt buộc như lần đầu | Bắt buộc |
| F6 | Backup thư mục ngày | Lúc **Xác nhận xuất**, nếu thư mục ngày sắp ghi đã có, đổi tên thư mục đó thành `tênCũ_backupYYYYMMDD`. Nếu tên đó đã có, dùng `tênCũ_backupYYYYMMDD_2`, rồi `_3`, tăng dần. Không xóa thư mục cũ | Bắt buộc |

## 6. Quy tắc nghiệp vụ
- BR1: Trình duyệt không đọc được đường dẫn đầy đủ từ hộp chọn. Anh nhập đường dẫn, app chỉ kiểm tra tên thư mục khớp đoạn cuối.
- BR2: `YYYYMMDD` trong tên backup là ngày xuất, ví dụ hôm nay 25/12/2026 thì `20261225`.
- BR3: Ví dụ thư mục `20261217` thành `20261217_backup20261225`.
- BR4: Xóa setting không xóa tài khoản đăng nhập.
- BR5: Bản cập nhật không tự xóa cấu hình đang lưu. Chỉ xóa khi bấm **Xóa setting**.

## 7. Giao diện
- Cấu hình: ô đường dẫn lưu hiện đủ đường dẫn, nút chọn thư mục lưu, nút **Xóa setting**.
- Nút **Xóa setting** màu cảnh báo, nằm trong Cấu hình.
- Sau khi xóa, các ô cấu hình về trống hoặc giá trị mặc định của app mới, template về mẫu mặc định.

## 8. Dữ liệu lưu trữ
- Cấu hình và template riêng lưu theo tài khoản trên Firebase.
- Xóa setting ghi cấu hình trống và xóa template riêng của tài khoản đó.
- Không xóa `claim_history`, `ot_history`, `tracking`.

## 9. Xử lý lỗi & ngoại lệ
| Tình huống | Hành vi của app |
|---|---|
| Chọn thư mục sai tên so với đường dẫn | Báo tên vừa chọn khác đường dẫn. Không nhận |
| Chưa chọn thư mục lưu rồi bấm Chạy | Báo chọn thư mục lưu trong Cấu hình |
| Hủy xác nhận xóa setting | Không xóa gì |
| Không đổi tên được thư mục cũ | Báo lỗi, không ghi đè thư mục cũ |
| Tên backup đã có | Thử số tiếp theo `_2`, `_3` |

## 10. Thao tác nguy hiểm & bảo vệ
| Thao tác | Cách bảo vệ |
|---|---|
| Xóa setting | Hỏi xác nhận. Chỉ tài khoản đang đăng nhập |
| Thư mục ngày đã có | Đổi tên thành backup. Không xóa file cũ |

## 11. Yêu cầu chuẩn
| Mã | Áp dụng? | Ghi chú |
|---|---|---|
| R1 Nút Hướng dẫn | Có | Thêm câu xóa setting và backup thư mục ngày |
| R2 Logo TaKebong | Có | Giữ nguyên |
| R3 Ctrl+Alt+T | Có | Giữ nguyên |
| R4 File .pyw | Không áp dụng | Bản web |
| R5 Màu + tô nổi bật | Có | Nút Xóa setting màu cảnh báo |
| R6 Popup theo cửa sổ app | Có | Giữ nguyên |
| R7 reportlab | Không áp dụng | Bản web |
| R8 Lịch sử | Có | Xóa setting không xóa lịch sử |

## 12. Ngoài phạm vi
- Tự xóa cấu hình mọi tài khoản.
- Xóa lịch sử hoặc khoản theo dõi.
- Đổi tên thư mục lúc bấm Chạy.

## 13. Giả định
- A1: Đường dẫn mặc định vẫn có thể là `D:\Documents\Claim\Job`, chỉ là ví dụ.
- A2: Thư mục ngày là thư mục `YYYYMMDD` trong `Claim_form\<tag>\`.
- A3: Các ô bắt buộc sau khi xóa giữ như lần cấu hình đầu: khu vực, thông tin cá nhân, tiền, định dạng ngày, đường dẫn, template nếu bắt buộc.

## 14. Tiêu chí hoàn thành
- Chọn thư mục lưu tên khác `Job`, sau khi nhập đường dẫn khớp, thì Chạy được.
- Xóa setting xong, Chạy mở lại Cấu hình. Lịch sử vẫn còn.
- Xuất lại vào thư mục ngày đã có thì thư mục cũ đổi tên backup, file mới nằm trong thư mục ngày mới.

## Lịch sử thay đổi
| Ngày | Phiên bản | Thay đổi | Lý do |
|---|---|---|---|
| 2026-12-25 | 1.0 | Bản nháp | Anh chốt tên thư mục bất kỳ, xóa setting, backup lúc xuất |
