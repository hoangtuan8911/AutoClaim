# SPEC: Tab OT Claim
- Phiên bản spec: 1.3
- Ngày: 2026-12-17
- Cấp: M
- Trạng thái: Đã chốt

## 1. Mục tiêu
Thêm tab OT Claim vào AutoClaim. Tab này điền form Word `OT Form.docx`, xuất PDF đúng form, rồi hỏi trước khi in. Claim công tác hiện tại giữ nguyên hành vi.

## 2. Người dùng & bối cảnh sử dụng
- Ai dùng: Nick, trên máy Windows đang có AutoClaim và Microsoft Word.
- Tần suất: mỗi lần phát sinh OT.
- Môi trường: app desktop hiện tại (`AutoClaim.pyw`).

## 3. Input
| Mã | Input | Nguồn | Định dạng | File mẫu |
|---|---|---|---|---|
| I1 | Mẫu form | File gốc, không ghi đè | docx | `D:\Documents\Claim\OT\OT Form.docx` |
| I2 | Người làm, chức danh, phòng, quản lý | Cấu hình | chữ | Mặc định: Lại Hoàng Tuấn / Service PI/T&L Leader / Service PI/T&L / Peter Lam |
| I3 | Bắt đầu, kết thúc | Nhập trên tab | ngày `dd/mm/yyyy`, giờ `HH:MM` | |
| I4 | Job description, Customer name, WO | Nhập trên tab | chữ, cả ba bắt buộc | Ví dụ ở BR2 |
| I5 | Break time | Nhập trên tab | `HH:MM`, mặc định `01:00` | |
| I6 | Ngày lễ | Danh sách trong Cấu hình, ô Ngày lễ trên tab | `dd/mm/yyyy` | Mục 6.4 |
| I7 | Ngày làm bù | Danh sách trong Cấu hình | `dd/mm/yyyy` | Mục 6.4 |
| I8 | Khung không tính OT | Cấu hình | `HH:MM`–`HH:MM` | Mặc định `07:15`–`18:15` |

## 4. Output
| Mã | Output | Định dạng | Nơi lưu / tên file |
|---|---|---|---|
| O1 | Form OT đã điền | PDF | Thư mục mặc định `D:\Documents\Claim\OT`. Tên `YYYY_MM_DD_OT Form.pdf` theo ngày của file đó |
| O2 | Bản in | Máy in mặc định | Chỉ in sau khi anh chọn **In** |

File Word tạm dùng để điền rồi chuyển PDF. App xóa file tạm sau khi xong. Không lưu docx cạnh PDF. Không ghi đè `OT Form.docx`.

## 5. Chức năng
| Mã | Chức năng | Mô tả hành vi (kiểm tra được) | Bắt buộc / Nên có |
|---|---|---|---|
| F1 | Tab OT Claim | Cửa sổ có 2 tab: **Claim công tác** (màn hiện tại) và **OT Claim**. Mở app vẫn vào Claim công tác | Bắt buộc |
| F2 | Cấu hình OT | Cấu hình lưu người làm, chức danh, phòng, quản lý, thư mục PDF, đường dẫn mẫu, khung giờ, danh sách ngày lễ, danh sách ngày làm bù | Bắt buộc |
| F3 | Nhận loại ngày | Với từng ngày dương lịch: ngày lễ (trong danh sách hoặc ô Ngày lễ đang bật) và thứ Bảy/Chủ nhật không nằm trong ngày làm bù là ngày OT cả ngày. Ngày còn lại là ngày công sở | Bắt buộc |
| F4 | Cắt giờ trong tuần | Trên ngày công sở, mọi phút nằm trong khung `07:15`–`18:15` bị bỏ. Phút trước `07:15` thành một dòng buổi sáng. Phút từ `18:15` trở đi thành một dòng buổi chiều. Hai đầu mốc `07:15` và `18:15` thuộc khung bị bỏ | Bắt buộc |
| F5 | Popup phần bị cắt | Nếu có phút bị bỏ, popup liệt kê khoảng bị bỏ và khoảng được giữ. Nếu không còn phút nào, popup báo không có OT và không tạo file | Bắt buộc |
| F6 | Ca sang ngày hôm sau | Nếu giờ kết thúc rơi đúng ngày hôm sau, popup hỏi **Tách 2 file** hoặc **Giữ 1 file**. Tách: cắt ở `00:00`, mỗi ngày một file. Giữ: một file, các đoạn OT liền nhau được nối thành một dòng | Bắt buộc |
| F7 | Ca dài hơn 1 đêm | Nếu ngày kết thúc cách ngày bắt đầu từ 2 ngày trở lên, app tách mỗi ngày một file và nói rõ trong popup. Không gộp thành một file | Bắt buộc |
| F8 | Reason | `Job description + " cho " + Customer name + " - Work order: " + WO` | Bắt buộc |
| F9 | Điền form | Điền các ô ở mục 6.2. Estimated và Actual cùng các dòng giờ. Break time chỉ ở Actual. Dòng giờ thừa để trống. Chữ ký và ngày duyệt để trống. Chữ điền màu đen. Logo, header, footer giữ nguyên | Bắt buộc |
| F10 | Xuất PDF | Mỗi ngày một PDF. Tên theo ngày của file. Mọi ca đang có trên tab được xuất trong một lần. File đã có thì hỏi trước khi ghi đè. Thiếu Word, thiếu mẫu, hoặc form không đúng cấu trúc thì báo lỗi, không tạo PDF hỏng | Bắt buộc |
| F11 | In | Nút **Xuất và in** hỏi một lần «Xuất và in N file?». Đồng ý thì xuất hết PDF của các ca rồi in hết các file vừa lưu. Hủy thì không tạo file và không in. Nút **Xuất PDF** chỉ lưu file, không in | Bắt buộc |
| F12 | Xem trước | Trước khi ghi file, hiện mọi ca: các dòng sẽ ghi, giờ bị bỏ, tên file, ô Ngày lễ và Break time. Đổi ô Ngày lễ hoặc Break time thì tính lại | Bắt buộc |
| F13 | Thêm ngày OT | Nút **Thêm ngày OT** thêm một form nữa, tiêu đề **Form 1**, **Form 2**, … Ca liền ngày vẫn nhập một khoảng từ–đến trên một form. Vài ngày rời nhau thì mỗi cụm một form. Form mới để trống job, customer và WO. Nút **Copy từ form trước** chép ba ô đó từ form ngay phía trên. Form 1 không bấm được nút này. Mỗi form có nút **Xóa**; khi chỉ còn một form thì không xóa được | Bắt buộc |
| F15 | Trong ngày hoặc số ngày | Mỗi form có **Trong ngày** hoặc **Số ngày**. Trong ngày: ngày kết thúc bằng ngày bắt đầu. Số ngày từ 2 trở đi: ngày kết thúc = ngày bắt đầu cộng số ngày, trừ 1. Sửa tay ngày kết thúc thì lựa chọn và số ngày đổi theo cho khớp | Bắt buộc |
| F16 | Báo đã lưu PDF | Sau khi xuất PDF xong, popup nêu số file và đường dẫn đã lưu | Bắt buộc |
| F14 | Giờ bước 15 phút | Giờ bắt đầu và giờ kết thúc gõ tay hoặc chọn trong danh sách `00:00` … `23:45`, bước 15 phút. Bấm giờ bắt đầu thì danh sách mở quanh `07:30`. Bấm giờ kết thúc thì mở quanh `17:30`. Break time là `00:00` … `03:00`, mặc định `01:00` | Bắt buộc |
| F17 | Xuất một form | Mỗi form có nút **Xuất PDF**. Chỉ xuất các file của form đó. Form khác còn trống hoặc sai thì không chặn form này | Bắt buộc |

## 6. Quy tắc nghiệp vụ

### 6.1 Khung giờ
- Giờ làm việc gốc là `08:15`–`17:15`, nới thêm 1 giờ mỗi đầu.
- OT trong tuần phải nằm ngoài `07:15`–`18:15`. Hai mốc này thuộc phía bị bỏ.
- Ví dụ thứ Tư `06:00`–`20:00` ra 2 dòng: `06:00`–`07:15` và `18:15`–`20:00`. Popup nói đã bỏ `07:15`–`18:15`.
- Ví dụ thứ Tư `09:00`–`17:00`: không còn OT, không tạo file.
- Thứ Bảy, Chủ nhật và ngày lễ: giữ nguyên giờ đã nhập, kể cả `08:00`–`17:00`.
- Form có tối đa 4 dòng giờ. Vượt 4 dòng thì không xuất và báo form không đủ chỗ.

### 6.2 Các ô ghi vào form
| Ô | Giá trị |
|---|---|
| Request by, Position, Department, Request to | Lấy từ Cấu hình |
| Request date | Ngày của file đó. File gộp qua đêm lấy ngày bắt đầu |
| Reason for request | Theo F8 |
| Estimated / Actual From và To | Ngày sớm nhất và ngày muộn nhất trên file đó |
| Dòng Date / Time | Cùng các đoạn OT, ở cả Estimated và Actual. Ngày `dd/mm/yyyy`, giờ `HH:MM` |
| Break time | Giá trị anh nhập, chỉ phần Actual. Mặc định `01:00`. Hai file tách ra dùng chung một break time |
| Approved by, Pre-approval date, Post-approval date | Để trống |
| Hai câu hướng dẫn dưới Remarks | Xóa khi xuất. Giữ tiêu đề Remarks |

### 6.3 Ca qua đêm
- Kết thúc đúng ngày hôm sau: hỏi một lần. **Hủy** thì quay lại, chưa ghi file.
- **Tách 2 file:** đoạn trước nửa đêm kết thúc `00:00` ngày hôm sau. Đoạn sau bắt đầu `00:00` ngày hôm sau. Mỗi ngày tự cắt theo F3–F4. Ngày không còn OT thì không có file, và xem trước ghi rõ ngày đó bị bỏ.
- **Giữ 1 file:** không cắt ở nửa đêm. Đoạn tối ngày công sở nối tiếp đoạn đầu ngày OT cả ngày thành một dòng.
- Ví dụ thứ Sáu `18:15` đến thứ Bảy `10:00`, giữ 1 file: một dòng `18:15` thứ Sáu → `10:00` thứ Bảy.

### 6.4 Ngày lễ và ngày làm bù
App nhận ngày lễ bằng danh sách đã lưu. App không tải lịch từ internet.

Mỗi lần đổi ngày bắt đầu hoặc ngày kết thúc, ô Ngày lễ đặt lại theo danh sách. Sau đó anh bật hoặc tắt cho lần claim này. Tắt trên một ngày có trong danh sách thì ngày đó tính như ngày công sở. Bật trên một ngày thường thì ngày đó là OT cả ngày.

Ngày làm bù là thứ Bảy hoặc Chủ nhật nhưng vẫn cắt khung `07:15`–`18:15`. Ô Ngày lễ bật lên thì ngày làm bù vẫn là OT cả ngày.

Danh sách mặc định năm 2026, lấy theo Bộ luật Lao động và thông báo Bộ Nội vụ. Anh sửa trong Cấu hình nếu MTVN nghỉ khác.

Ngày lễ mặc định:

| Ngày | Lý do |
|---|---|
| 01/01/2026 | Tết Dương lịch |
| 16/02/2026 – 20/02/2026 | 5 ngày trong tuần nằm trong kỳ nghỉ Tết 14–22/02/2026 |
| 27/04/2026 | Nghỉ bù Giỗ Tổ. Ngày chính 26/04/2026 là Chủ nhật |
| 30/04/2026 | Ngày Chiến thắng |
| 01/05/2026 | Quốc tế Lao động |
| 01/09/2026, 02/09/2026 | Quốc khánh, gồm ngày liền kề |

Không đưa sẵn 31/08/2026 và 22/08/2026. Đó là lịch hoán đổi của khu vực nhà nước. Anh thêm 31/08/2026 vào ngày lễ, hoặc thêm 22/08/2026 vào ngày làm bù, nếu MTVN áp dụng.

Năm sau anh thêm ngày mới trong Cấu hình. App không tự tính âm lịch.

### 6.5 Reason
`Lắp đặt máy X-ray` + `Nhà máy bia Dung Quất` + `370383434` thành:

`Lắp đặt máy X-ray cho Nhà máy bia Dung Quất - Work order: 370383434`

Ba ô đều bắt buộc. App cắt khoảng trắng hai đầu, giữ nguyên chữ ở giữa.

## 7. Giao diện
Tab **OT Claim**, từ trên xuống:

1. Dòng thông tin lấy từ Cấu hình: người làm, chức danh, phòng, quản lý. Nút **Cấu hình** mở cửa sổ cấu hình sẵn có, thêm khối OT.
2. Một hoặc nhiều form ca. Mỗi form có ngày bắt đầu, giờ bắt đầu, ngày kết thúc, giờ kết thúc, job description, customer name, WO, break time và ô Ngày lễ.
3. Nút **Thêm ngày OT** nằm dưới form cuối. Mỗi form có **Trong ngày** / **Số ngày**, nút **Xóa** và nút **Copy từ form trước**.
4. Nút **Xem trước**, **Xuất PDF** và **Xuất và in**.
5. Vùng xem trước: từng file của mọi form, các dòng giờ, giờ bị bỏ, tên PDF, ô Ngày lễ của ngày đó, break time của form đó.

Đổi Ngày lễ hoặc Break time ở vùng xem trước thì bảng tính lại. **Xuất PDF** và **Xuất và in** luôn dựng xem trước trước khi ghi. Popup căn theo cửa sổ app. Giờ cắt của nhiều form gộp một popup. Ca qua đêm vẫn hỏi tách hoặc giữ trên đúng form đó.

## 8. Dữ liệu lưu trữ
Thêm vào `settings.dat`, không đổi các khóa claim công tác:

- `OT_REQUEST_BY`, `OT_POSITION`, `OT_DEPARTMENT`, `OT_MANAGER`
- `OT_OUTPUT_DIR`, `OT_TEMPLATE`
- `OT_WINDOW_START`, `OT_WINDOW_END`
- `OT_HOLIDAYS` (các ngày cách nhau bởi dấu chấm phẩy)
- `OT_MAKEUP_WORK` (cùng kiểu)

Mặc định thư mục PDF: `D:\Documents\Claim\OT`. Mặc định mẫu: file `OT Form.docx` nằm cạnh app, cùng thư mục với `Template_Claim.xlsx`. Bộ cài copy mẫu này vào thư mục cài và chỉ copy khi máy chưa có file đó. Trong Cấu hình, **Chọn file...** rồi **Lưu** hỏi trước khi ghi đè `OT Form.docx` đang dùng. App điền từ file trong thư mục cài. File `D:\Documents\Claim\OT\OT Form.docx` là bản gốc để đưa vào project, app không sửa file đó.

## 9. Xử lý lỗi & ngoại lệ
| Tình huống | Hành vi của app |
|---|---|
| Thiếu job, customer hoặc WO | Không xuất. Chỉ ô nào thiếu |
| Giờ hoặc ngày sai, hoặc kết thúc không sau bắt đầu | Không xuất. Báo ô sai |
| Break time sai định dạng | Không xuất. Báo ô Break time |
| Cả khoảng giờ nằm trong khung ngày công sở | Popup, không tạo file của form đó. Form khác còn OT thì vẫn xuất |
| Hai form ra cùng một tên PDF | Không xuất file nào. Báo ngày bị trùng |
| Hơn 4 dòng giờ | Không xuất. Báo form chỉ chứa 4 dòng |
| Mẫu không tồn tại hoặc không có bảng General Information / Break time | Không xuất. Báo cần đúng `OT Form.docx` |
| Máy không có Microsoft Word, hoặc Word không chuyển được PDF | Không lưu PDF hỏng. Báo cần Word |
| PDF cùng tên đã có | Hỏi ghi đè. Từ chối thì giữ file cũ |
| Không có máy in, hoặc in lỗi | PDF đã lưu vẫn còn. Báo lỗi in |
| Tab Claim công tác | Các bước claim, cấu hình cũ và file kết quả cũ chạy như trước |

## 10. Thao tác nguy hiểm & bảo vệ
| Thao tác | Cách bảo vệ |
|---|---|
| Ghi đè PDF | Hỏi trước |
| In | **Xuất và in** hỏi một lần trước khi ghi. Hủy thì không có PDF mới và không in |
| Ghi đè mẫu OT trong thư mục cài | Hỏi trước, cùng kiểu với `Template_Claim.xlsx` |
| File mẫu | Chỉ đọc khi điền. Điền trên bản sao tạm |

## 11. Yêu cầu chuẩn (R1–R7)
| Mã | Áp dụng? | Ghi chú |
|---|---|---|
| R1 Nút Hướng dẫn | Có | Thêm mục cách dùng tab OT |
| R2 Logo TaKebong | Có | Dùng cửa sổ hiện tại |
| R3 Ctrl+Alt+T xem code | Có | Thêm file logic OT vào popup mã nguồn |
| R4 File .pyw | Có | Vẫn chạy `AutoClaim.pyw` |
| R5 Màu + tô nổi bật | Có | Ô sai và dòng giờ bị bỏ hiện màu cảnh báo |
| R6 Popup theo cửa sổ app | Có | Popup cắt giờ, tách file, ghi đè, in |
| R7 PDF bằng reportlab | Không áp dụng cho OT | PDF OT phải đúng form Word nên chuyển bằng Microsoft Word. Claim công tác không xuất PDF bằng reportlab hôm nay, nên không đổi |

## 12. Ngoài phạm vi
- Tính tiền OT, hệ số 150% / 200% / 300%.
- Gửi mail, chữ ký điện tử, điền chữ ký quản lý.
- Tải lịch lễ trên mạng, tự tính Tết các năm sau.
- Lưu bản docx đã điền.
- Nhiều job trong một file. Mỗi form vẫn một Reason.
- Gộp hai ngày rời nhau vào một file.
- Đổi quy tắc hoặc giao diện claim công tác.

## 13. Giả định
- A1: Ca dài hơn một đêm thì tách mỗi ngày một file, vì form chỉ an toàn trong 4 dòng giờ.
- A2: Hai file tách từ một ca dùng chung break time anh đã nhập.
- A3: Request date của file gộp qua đêm là ngày bắt đầu.
- A4: Xóa hai câu hướng dẫn mẫu dưới Remarks khi xuất.
- A5: 16–20/02/2026 là 5 ngày Tết mặc định. MTVN chọn kỳ Tết khác thì anh sửa danh sách.
- A6: 31/08/2026 và 22/08/2026 không có trong danh sách mặc định.
- A7: Form mới để trống job, customer, WO và ngày giờ. Break time của form mới là `01:00`. Nút copy chỉ chép ba ô Reason.
- A8: Lần này chưa build lại `AutoClaim_Setup.exe`. Mẫu OT có trong thư mục source và trong `build.bat` / `installer.iss` để lần build sau mang theo.

## 14. Tiêu chí hoàn thành
- Bộ test trong `tests.md` đạt.
- Claim công tác vẫn chạy một lượt xem trước như trước khi có tab.
- File PDF mở ra đúng chữ đã nhập, đúng logo form.
- Bấm **Xuất và in** với hai form ngày rời thì ra đúng hai PDF rồi gửi cả hai tới máy in sau một câu hỏi.

## Lịch sử thay đổi
| Ngày | Phiên bản | Thay đổi | Lý do |
|---|---|---|---|
| 2026-12-17 | 1.0 | Bản nháp đầu | Chốt câu trả lời của Nick |
| 2026-12-17 | 1.0 | Anh duyệt spec và bộ test | Gate 1 và Gate 2 |
| 2026-12-17 | 1.1 | Thêm ca, giờ bước 15 phút, mẫu cạnh app, xuất rồi in | Nick muốn claim vài ngày rời trong một lần |
| 2026-12-17 | 1.1 | Anh duyệt spec 1.1 | Gate 1 và Gate 2 |
| 2026-12-17 | 1.2 | Trong ngày / số ngày, Form X, Reason trống kèm nút copy, popup sau khi lưu PDF | Nick duyệt và bổ sung |
| 2026-12-17 | 1.3 | Giờ gõ tay, danh sách mở quanh 07:30 và 17:30, xuất PDF từng form, tab in đậm có nền | Nick yêu cầu và build bộ cài |
| 2026-12-17 | 1.4 | Lịch sử JSON 10 lần xuất gần nhất, mở lại vào form | Nick muốn sửa lại cho nhanh |
