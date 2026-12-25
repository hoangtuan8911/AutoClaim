# SPEC: Đồng bộ CSA vào thư mục Job
- Phiên bản spec: 1.0
- Ngày: 2026-12-25
- Cấp: M
- Trạng thái: Đã chốt

## 1. Mục tiêu
Người dùng chọn thư mục `Job`. App tạo `Job\Claim_form` và `Job\CSA` nếu chưa có. Mỗi lần **Chạy**, app đồng bộ report từ thư mục CSA gốc sang `Job\CSA`, rồi quét `Job\CSA`. File claim lưu trong `Job\Claim_form`.

## 2. Người dùng & bối cảnh sử dụng
- Ai dùng: người đã đăng nhập AutoClaim web, kể cả người dùng đầu tiên.
- Tần suất: mỗi lần claim công tác.
- Môi trường: Chrome hoặc Edge trên Windows, mở bằng link.

## 3. Input
| Mã | Input | Nguồn | Định dạng | File mẫu |
|---|---|---|---|---|
| I1 | Thư mục Job | Nút chọn thư mục | thư mục trên máy | `D:\Documents\Claim\Job` |
| I2 | Thư mục CSA gốc | Chọn lại mỗi lần Chạy | PDF report | `C:\Users\...\ServiceAssignments` |
| I3 | Đường dẫn CSA gốc và đường dẫn Job | Cấu hình, lưu theo tài khoản | chữ | |

## 4. Output
| Mã | Output | Định dạng | Nơi lưu / tên file |
|---|---|---|---|
| O1 | Bản copy report | PDF | `Job\CSA\...` giữ cấu trúc thư mục con của nguồn |
| O2 | File claim | Excel, PDF | `Job\Claim_form\<tag>\<YYYYMMDD>\` như hiện tại |
| O3 | Trạng thái | chữ trên tab Claim | đang đồng bộ, đang quét, hoặc lỗi |

## 5. Chức năng
| Mã | Chức năng | Mô tả hành vi (kiểm tra được) | Bắt buộc / Nên có |
|---|---|---|---|
| F1 | Chọn thư mục Job | Cấu hình có nút **Chọn thư mục Job**. Tên thư mục vừa chọn phải khớp đoạn cuối đường dẫn Job đã lưu. Sai tên thì báo, không nhận thư mục đó | Bắt buộc |
| F2 | Tạo thư mục con | Sau khi chọn đúng Job, app tạo `Claim_form` và `CSA` trong Job nếu chưa có. Thư mục đã có thì giữ nguyên, không xóa file cũ | Bắt buộc |
| F3 | Lưu claim vào Claim_form | Xuất claim và **Lấy ngày** dùng `Job\Claim_form`, không ghi vào `Job\CSA` | Bắt buộc |
| F4 | Đồng bộ mỗi lần Chạy | Bấm **Chạy**, xác nhận đường dẫn CSA gốc, rồi chọn thư mục CSA gốc. App copy PDF từ nguồn sang `Job\CSA`. File chưa có thì thêm. File nguồn mới hơn thì ghi đè. Không xóa file chỉ còn trong `Job\CSA` | Bắt buộc |
| F5 | Quét sau đồng bộ | Đồng bộ xong mới quét `Job\CSA`. Luật bỏ report cũ theo ngày claim cuối giữ như hiện tại | Bắt buộc |
| F6 | Đổi thư mục Job | Chọn Job khác thì các lần Chạy sau đồng bộ vào `Job\CSA` mới, lưu claim vào `Claim_form` mới | Bắt buộc |
| F7 | Chặn khi chưa sẵn sàng | Chưa chọn Job, hủy chọn CSA gốc, hoặc chọn sai tên thư mục CSA gốc thì dừng Chạy, báo lý do, không quét | Bắt buộc |

## 6. Quy tắc nghiệp vụ
- BR1: Đường dẫn Job mặc định `D:\Documents\Claim\Job`. Đường dẫn CSA gốc mặc định giữ như hiện tại.
- BR2: Mỗi lần Chạy phải chọn lại thư mục CSA gốc, vì trình duyệt không giữ quyền đọc AppData.
- BR3: Đồng bộ chỉ copy file `.pdf`.
- BR4: Không tạo và không yêu cầu chạy `Tao_CSA.bat` trong luồng này.
- BR5: Đổi đường dẫn Job trên cấu hình mà chưa chọn lại thư mục Job thì Chạy báo chưa chọn thư mục Job.

## 7. Giao diện
- Cấu hình: ô **Đường dẫn Job**, ô **Đường dẫn CSA**, nút **Chọn thư mục Job**, nút **Chọn thư mục lưu OT**.
- Bỏ nút chọn riêng thư mục `Claim_form`.
- Tab Claim: dòng trạng thái thư mục hiện Job, Claim_form, OT.
- Chạy: xác nhận đường dẫn CSA gốc → chọn thư mục CSA gốc → hiện đang đồng bộ → hiện đang đọc report → xem trước.

## 8. Dữ liệu lưu trữ
- Đường dẫn Job và đường dẫn CSA gốc lưu theo tài khoản trên Firebase.
- Quyền thư mục Job nhớ trên trình duyệt như thư mục claim hiện tại.
- Không lưu report lên GitHub hay Firebase.

## 9. Xử lý lỗi & ngoại lệ
| Tình huống | Hành vi của app |
|---|---|
| Chưa chọn Job | Báo chọn thư mục Job trong Cấu hình. Không Chạy |
| Chọn Job sai tên | Báo tên vừa chọn khác đường dẫn Job. Không nhận |
| Hủy chọn CSA gốc | Báo chưa chọn thư mục CSA gốc. Không quét |
| Chọn CSA gốc sai tên | Báo tên thư mục khác đường dẫn đã lưu. Không đồng bộ |
| Không ghi được Job | Báo chưa ghi được thư mục Job. Không Chạy |
| Nguồn không có PDF | Báo không có report để đồng bộ. Không quét |

## 10. Thao tác nguy hiểm & bảo vệ
| Thao tác | Cách bảo vệ |
|---|---|
| Ghi đè PDF trong Job\CSA khi nguồn mới hơn | Chỉ ghi đè file cùng đường dẫn tương đối. Không xóa file khác |
| Tạo Claim_form và CSA | Chỉ tạo khi chưa có. Không xóa thư mục đã có |

## 11. Yêu cầu chuẩn
| Mã | Áp dụng? | Ghi chú |
|---|---|---|
| R1 Nút Hướng dẫn | Có | Sửa câu chọn Job và đồng bộ CSA |
| R2 Logo TaKebong | Có | Giữ nguyên |
| R3 Ctrl+Alt+T xem code | Có | Giữ nguyên |
| R4 File .pyw | Không áp dụng | Bản web |
| R5 Màu + tô nổi bật | Có | Dòng lỗi đồng bộ tô đỏ như trạng thái lỗi hiện tại |
| R6 Popup theo cửa sổ app | Có | Giữ nguyên |
| R7 PDF bằng reportlab | Không áp dụng | Bản web |
| R8 Lịch sử | Có | Giữ nguyên |

## 12. Ngoài phạm vi
- Tự chạy file bat hoặc tạo liên kết `mklink`.
- Tự đọc AppData mà không chọn thư mục.
- Đồng bộ nền khi không bấm Chạy.
- Đổi cách xuất OT.

## 13. Giả định
- A1: Người dùng đầu tiên chọn thư mục `Job` đã có hoặc vừa tạo.
- A2: Tên thư mục lưu claim vẫn là `Claim_form`.
- A3: Thư mục CSA gốc vẫn là thư mục lá của đường dẫn CSA đã lưu, mặc định `ServiceAssignments`.

## 14. Tiêu chí hoàn thành
- Chọn đúng Job thì có `Claim_form` và `CSA`.
- Chạy xong, PDF nguồn có trong `Job\CSA`, preview lấy từ bản copy.
- Xuất claim nằm trong `Job\Claim_form`.
- Hủy hoặc chọn sai thư mục thì không quét.

## Lịch sử thay đổi
| Ngày | Phiên bản | Thay đổi | Lý do |
|---|---|---|---|
| 2026-12-25 | 1.0 | Bản nháp đồng bộ CSA vào Job | Anh chốt copy lại mỗi lần Chạy |
| 2026-12-25 | 1.0 | Anh duyệt spec và bộ test | Gate 1 và Gate 2 |
