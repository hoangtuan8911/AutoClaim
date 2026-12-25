# SPEC: AutoClaim bản web
- Phiên bản spec: 1.0
- Ngày: 2026-12-25
- Cấp: L
- Trạng thái: Đã chốt

## 1. Mục tiêu
Chuyển AutoClaim thành app web mở bằng trình duyệt, không chạy `Setup.exe`, `AutoClaim.exe`, hay file Python trên máy người dùng. Có đăng ký và đăng nhập. Setting, template và lịch sử theo từng tài khoản. App vẫn quét thư mục CSA và vẫn xuất Excel/PDF trên máy.

## 2. Người dùng & bối cảnh sử dụng
- Ai dùng: Nick và người được gửi link app. Mỗi người một tài khoản.
- Tần suất: mỗi kỳ claim công tác và mỗi lần phát sinh OT.
- Môi trường: Chrome hoặc Edge trên Windows. Mở bằng link. Không cài app.
- Máy người dùng vẫn có thư mục CSA, Microsoft Excel để mở file xuất, và máy in nếu cần in OT.

## 3. Input
| Mã | Input | Nguồn | Định dạng | File mẫu |
|---|---|---|---|---|
| I1 | Tên đăng nhập, mật khẩu | Form đăng ký / đăng nhập | chữ | |
| I2 | Setting claim và OT | Tài khoản đang đăng nhập | các khóa như bản desktop | `settings.dat` hiện tại chỉ dùng khi nhập vào tài khoản đầu |
| I3 | Template claim | Mặc định trên GitHub, hoặc file tài khoản tải lên | xlsx | `Template_Claim.xlsx` |
| I4 | Template OT | Mặc định trên GitHub, hoặc file tài khoản tải lên | docx | `OT Form.docx` |
| I5 | Thư mục CSA | Người dùng chọn trên máy, trình duyệt xin quyền đọc | thư mục chứa PDF | Thư mục Mettler Toledo hiện tại |
| I6 | Thư mục lưu claim | Người dùng chọn trên máy, trình duyệt xin quyền ghi | thư mục | Thư mục kết quả hiện tại |
| I7 | Thư mục lưu OT | Người dùng chọn trên máy, trình duyệt xin quyền ghi | thư mục | `D:\Documents\Claim\OT` |
| I8 | Ngày claim cuối, phạm vi, tiền | Màn Claim công tác | như bản desktop | |
| I9 | File đính kèm | Chọn từ máy từng lần claim | PDF, jpg, png | |
| I10 | Form OT | Tab OT Claim | như spec OT đã chốt | |

## 4. Output
| Mã | Output | Định dạng | Nơi lưu / tên file |
|---|---|---|---|
| O1 | Phiếu claim | xlsx | Trong thư mục đã chọn: `<tag>/<YYYYMMDD>/Claim_Summary_<tag>_yyyyMMMdd.xlsx`, ví dụ `Claim_Summary_HCM_2026Dec25.xlsx`. Nếu không ghi được thư mục thì bấm Tải trong khối kết quả |
| O2 | Report claim | PDF | Cùng thư mục: `Report_<tag>_yyyyMMMdd.pdf`, ví dụ `Report_HCM_2026Dec25.pdf`. Nếu không ghi được thư mục thì bấm Xem, In hoặc Tải |
| O3 | Form OT đã điền | PDF | Thư mục OT đã chọn, tên `YYYY_MM_DD_OT Form.pdf`. Không ghi được thì tải về máy |
| O4 | Bản in OT | Hộp thoại in của trình duyệt | Chỉ sau khi người dùng đồng ý **Xuất và in** |
| O5 | Setting, template riêng, lịch sử | Dữ liệu tài khoản trên dịch vụ đăng nhập | Không ghi `settings.dat` hay JSON cạnh app |

Tên file và cấu trúc thư mục claim giữ như bản desktop khi ghi được vào thư mục đã chọn.

## 5. Chức năng

### 5.1 Tài khoản và phát hành
| Mã | Chức năng | Mô tả hành vi (kiểm tra được) | Bắt buộc / Nên có |
|---|---|---|---|
| F1 | Mở bằng link | Người dùng mở link app trên Chrome hoặc Edge. Không chạy exe, không chạy file Python trên máy | Bắt buộc |
| F2 | Đăng ký | Form có tên đăng nhập, mật khẩu, nhập lại mật khẩu. Tên đã có thì báo trùng, không tạo tài khoản. Đăng ký xong vào luôn app với tài khoản đó | Bắt buộc |
| F3 | Đăng nhập, đăng xuất | Sai tên hoặc mật khẩu thì báo, không vào app. Đăng xuất thì về màn đăng nhập. Mỗi lần mở trang hoặc refresh thì dừng ở màn đăng nhập, chỉ vào app sau khi bấm Đăng nhập hoặc Đăng ký. Tài khoản A không thấy setting, template riêng, hay lịch sử của tài khoản B | Bắt buộc |
| F4 | Quên mật khẩu | Bản này không khôi phục mật khẩu. Màn đăng nhập ghi rõ điều đó | Bắt buộc |

### 5.2 Setting và template theo tài khoản
| Mã | Chức năng | Mô tả hành vi (kiểm tra được) | Bắt buộc / Nên có |
|---|---|---|---|
| F5 | Setting theo tài khoản | Mọi khóa setting claim và OT của bản desktop lưu theo tài khoản trên dịch vụ đăng nhập. Đăng nhập máy khác vẫn thấy setting đó. Không đưa setting lên GitHub | Bắt buộc |
| F6 | Template mặc định | Repo GitHub chứa `Template_Claim.xlsx` và `OT Form.docx`. Tài khoản chưa có template riêng thì dùng hai file này | Bắt buộc |
| F7 | Template riêng | Trong Cấu hình, người dùng chọn file template claim hoặc OT từ máy. App lưu file đó vào tài khoản. Lần sau đăng nhập vẫn dùng template riêng. Đổi template hỏi trước khi thay | Bắt buộc |
| F8 | Chọn thư mục trên máy | Cấu hình có ô **Đường dẫn CSA** hiện nguyên đường dẫn đầy đủ, sửa được, lưu theo tài khoản trên Firebase (`SOURCE_DIR`). Nếu chưa lưu thì hiện `C:\Users\lai-10\AppData\Roaming\Mettler Toledo\DSM\GeneratedDocuments\ServiceAssignments`. Để trống rồi Lưu thì báo lỗi, không lưu. Cấu hình vẫn có nút chọn thư mục lưu claim và thư mục lưu OT. Mỗi lần **Chạy** hiện lại đường dẫn CSA để xác nhận hoặc sửa, xác nhận thì lưu lại `SOURCE_DIR`, rồi chọn lại thư mục để lấy file mới. Tên thư mục vừa chọn phải khớp đoạn cuối đường dẫn | Bắt buộc |
| F9 | Lần đầu sau đăng nhập | Tài khoản chưa đủ setting bắt buộc thì mở Cấu hình, chưa cho Chạy claim. Các ô bắt buộc giữ như bản desktop: khu vực, template hoặc thông tin cá nhân, tiền, định dạng ngày PDF, setting OT khi dùng tab OT | Bắt buộc |
| F10 | Nhập setting cũ | Màn Cấu hình có **Nhập settings.dat**. Chọn file trên máy thì điền các khóa vào tài khoản đang đăng nhập, chưa lưu cho đến khi bấm Lưu. File sai thì báo, không đổi setting đang có | Nên có |

### 5.3 Claim công tác
Giữ quy tắc bản desktop, trừ chỗ trình duyệt bắt buộc chọn thư mục.
| Mã | Chức năng | Mô tả hành vi (kiểm tra được) | Bắt buộc / Nên có |
|---|---|---|---|
| F11 | Tab Claim công tác | Sau đăng nhập, app có tab **Claim công tác** và **OT Claim**. Mặc định vào Claim công tác | Bắt buộc |
| F12 | Quét CSA | Bấm **Chạy** thì lấy mọi PDF trong thư mục CSA đã chọn, kể cả thư mục con. Bỏ file tên bắt đầu bằng `VT` và file có `coverpage` trong tên. Trước khi đọc nội dung, bỏ file có ngày sửa trên máy không sau mốc ngày: phạm vi 1 dùng ngày claim cuối HCM/HN, phạm vi 2 dùng ngày tỉnh, phạm vi 3 dùng ngày sớm hơn giữa hai mốc. Cùng ngày với mốc thì bỏ. Chỉ đọc file sau mốc. File bỏ vì ngày cũ không hiện popup Report bị loại. Trạng thái đếm các file thật sự đọc. Chỉ lấy report Mettler Toledo. Luật ngày claim cuối, nội thành / tỉnh, trùng ngày, bỏ PDF lỗi giữ như bản desktop | Bắt buộc |
| F13 | Xem trước claim | **Chạy** chỉ xem trước, chưa ghi file. Hai cột nội thành và ngoại thành. Tích Qua đêm, sửa tiền từng dòng, bỏ dòng bằng nút −. **Lấy ngày** điền ngày claim cuối từ thư mục kết quả nếu còn quyền đọc thư mục đó | Bắt buộc |
| F14 | Chi phí khác | Popup nhiều dòng. Mỗi dòng có Ngày, Nội dung, Loại, Số hóa đơn, Không có hóa đơn, Số tiền, Nhóm, nút xóa. Loại chỉ chọn cột tiền. Nội dung là chữ ghi vào Excel và xem trước. Nội dung trống thì báo lỗi. Thêm dòng trong cùng popup. Xác nhận lưu tất cả dòng một lần. Dòng trống hoàn toàn thì bỏ qua. Mở lại hiện các dòng đã lưu để sửa hoặc xóa. Mặc định nhóm TINH | Bắt buộc |
| F15 | Đính kèm | Chọn PDF, jpg, png từ máy, gán vùng, xác nhận thì nối vào cuối Report PDF của đúng vùng khi xuất | Bắt buộc |
| F16 | Xuất claim | **Xác nhận xuất** ghi Excel và PDF. Giữ logo trên mẫu Excel. Nếu ngày claim cuối sớm hơn thư mục kết quả đã có trong thư mục lưu, hỏi trước khi xóa thư mục mới hơn. Không còn quyền ghi thư mục thì chuyển sang tải file về máy và báo rõ | Bắt buộc |
| F17 | Lịch sử claim | Mỗi lần xuất thành công ghi lịch sử tài khoản, giữ 10 lần gần nhất. **Lịch sử** mở lại bảng, sửa, xuất tiếp. Không quét PDF lại | Bắt buộc |

### 5.4 OT Claim trên web
Giữ F3–F9, F12–F17 của spec OT đã chốt: nhận loại ngày, cắt giờ `07:15`–`18:15`, popup phần bị cắt, ca qua đêm, ca dài hơn 1 đêm, Reason, điền form, xem trước, thêm ngày OT, trong ngày / số ngày, giờ bước 15 phút, xuất một form.
| Mã | Chức năng | Mô tả hành vi (kiểm tra được) | Bắt buộc / Nên có |
|---|---|---|---|
| F18 | OT trên web | Tab OT Claim chạy trên trình duyệt. Luật giờ, Reason, nhiều form, xem trước giữ như spec OT 1.4 | Bắt buộc |
| F19 | Điền và xuất PDF OT | Điền `OT Form.docx` của tài khoản, xuất PDF. Không gọi Microsoft Word trên máy. Nội dung các ô mục 6.2 spec OT phải đúng. Logo, header, footer giữ được thì giữ. Không tạo PDF trắng hoặc thiếu chữ đã nhập. Thiếu mẫu hoặc form sai cấu trúc thì báo, không tạo file | Bắt buộc |
| F20 | Lưu PDF OT | Ưu tiên ghi vào thư mục OT đã chọn. File trùng tên thì hỏi ghi đè. Không ghi được thư mục thì tải PDF về máy và báo rõ | Bắt buộc |
| F21 | In OT | **Xuất PDF** chỉ lưu hoặc tải file. **Xuất và in** hỏi một lần. Đồng ý thì xuất xong mở hộp thoại in của trình duyệt cho các PDF vừa tạo. Hủy thì không tạo file và không in | Bắt buộc |
| F22 | Lịch sử OT | Mỗi lần xuất thành công ghi lịch sử tài khoản, giữ 10 lần gần nhất. Mở lại vào form như bản desktop | Bắt buộc |
| F23 | Báo đã lưu | Sau khi xuất, báo số file và nơi đã lưu hoặc đã tải về | Bắt buộc |

### 5.5 Việc trình duyệt không làm giống bản desktop
| Mã | Việc | Hành vi bản web |
|---|---|---|
| F24 | Không tự nhớ đường dẫn ổ đĩa | Mỗi máy, lần đầu hoặc khi mất quyền, người dùng bấm chọn lại thư mục CSA và thư mục lưu |
| F25 | Không mở Explorer | Sau khi xuất vào thư mục, app báo tên thư mục. Người dùng tự mở bằng File Explorer. Khi đã chuyển sang tải file, app báo file nằm trong thư mục Tải xuống của trình duyệt |
| F26 | Trình duyệt khác | Firefox, Safari, hoặc Chrome/Edge quá cũ: hiện thông báo cần Chrome hoặc Edge bản mới, không chạy nửa chừng |

## 6. Quy tắc nghiệp vụ
- BR1: Luật claim công tác giữ như bản desktop đang chạy: khu vực HCM/HN, phạm vi 1/2/3, ngày claim cuối, tiền ăn khi công ty khác N/A, qua đêm, TINH, trùng ngày ưu tiên CSA tỉnh, bỏ PDF không phải Mettler Toledo.
- BR2: Luật OT giữ như spec `docs/specs/ot-claim/spec.md` bản 1.4, gồm ngày lễ mặc định 2026 và ngày làm bù.
- BR3: Tên đăng nhập không phân biệt hoa thường khi kiểm tra trùng. Mật khẩu tối thiểu 8 ký tự.
- BR4: Mật khẩu không lưu chữ thường trên GitHub hay trong trình duyệt dạng đọc được.
- BR5: Setting, số tài khoản ngân hàng, template riêng, lịch sử không commit lên GitHub.
- BR6: Xuất file: thử ghi vào thư mục đã chọn trước. Chỉ khi trình duyệt từ chối hoặc mất quyền mới tải file về máy.
- BR7: Khi đã chuyển sang tải file, claim tải từng file Excel/PDF với đúng tên file. Không tạo được cấu trúc thư mục `<tag>/<YYYYMMDD>/` trên máy trong lần tải đó.
- BR8: Hai tài khoản không dùng chung setting. Đổi template của A không đổi template của B. Template mặc định trên GitHub chỉ dùng khi tài khoản chưa có bản riêng.

## 7. Giao diện
1. Màn đầu: logo TaKebong, **Đăng nhập**, **Đăng ký**.
2. Sau đăng nhập: thanh trên có tên tài khoản, **Hướng dẫn**, **Cấu hình**, **Đăng xuất**.
3. Hai tab như bản desktop: Claim công tác, OT Claim.
4. Cấu hình: các ô hiện tại, thêm nút chọn thư mục CSA / lưu claim / lưu OT, nút chọn template, nút nhập `settings.dat`.
5. Popup và thông báo nằm trên trang app, không mở cửa sổ desktop.
6. Giao diện có màu. Ô sai, dòng bỏ, giá trị vượt ngưỡng tô nổi như bản desktop.

## 8. Dữ liệu lưu trữ
- Trên GitHub: source app web, template mặc định, hướng dẫn, logo. Không có setting cá nhân, không có mật khẩu, không có file claim đã xuất.
- Trên dịch vụ đăng nhập: tài khoản, setting, template riêng, lịch sử claim, lịch sử OT.
- Trên máy: thư mục CSA gốc, template người dùng tự giữ nếu muốn, file Excel/PDF đã xuất hoặc đã tải về.
- Trình duyệt nhớ quyền thư mục trong lúc dùng. Mở lại trang hoặc refresh thì không giữ phiên đăng nhập. Không dùng `settings.dat` làm chỗ lưu chính.

## 9. Xử lý lỗi & ngoại lệ
| Tình huống | Hành vi của app |
|---|---|
| Mở bằng trình duyệt không hỗ trợ chọn thư mục | Báo cần Chrome hoặc Edge. Không vào phần quét |
| Chưa chọn thư mục CSA hoặc mất quyền đọc | Không quét. Tô ô thư mục, yêu cầu chọn lại |
| Thư mục CSA không có PDF hợp lệ | Xem trước trống, log nói không có dữ liệu mới |
| Chưa chọn thư mục lưu, hoặc mất quyền ghi | Xuất bằng cách tải file về máy, báo rõ |
| PDF CSA lỗi, không phải Mettler, ngày cũ, trùng ngày | Bỏ qua và hiện lý do như bản desktop |
| Thiếu setting bắt buộc | Không chạy claim. Mở Cấu hình |
| Template claim thiếu sheet `MTVN-Period expenses` | Không lưu template đó. Báo sai mẫu |
| Template OT thiếu `General Information` hoặc `Break time` | Không xuất OT. Báo cần đúng `OT Form.docx` |
| Không điền hoặc không tạo được PDF OT | Báo lỗi. Không tải file hỏng |
| Tên đăng nhập trùng | Không tạo tài khoản |
| Sai mật khẩu | Không vào app |
| Mất mạng khi lưu setting hoặc lịch sử | Báo chưa lưu được. Không báo đã lưu |
| File xuất trùng tên trong thư mục đã chọn | Hỏi ghi đè. Từ chối thì giữ file cũ |

## 10. Thao tác nguy hiểm & bảo vệ
| Thao tác | Cách bảo vệ |
|---|---|
| Xóa thư mục kết quả mới hơn ngày claim cuối | Hỏi trước, như bản desktop. Chỉ làm khi còn quyền ghi thư mục lưu |
| Ghi đè file xuất hoặc PDF OT | Hỏi trước |
| Đổi template của tài khoản | Hỏi trước |
| In OT | **Xuất và in** hỏi một lần. Hủy thì không tạo file và không in |
| Đăng xuất khi chưa lưu cấu hình | Hỏi nếu Cấu hình đang sửa chưa lưu |

## 11. Yêu cầu chuẩn (R1–R8)
| Mã | Áp dụng? | Ghi chú |
|---|---|---|
| R1 Nút Hướng dẫn | Có | Popup hướng dẫn bản web: đăng nhập, chọn thư mục, claim, OT, nơi lưu file |
| R2 Logo TaKebong | Có | Logo trên trang và favicon. Dùng file logo hiện có. Thiếu file thì hỏi anh, không thay icon khác |
| R3 Ctrl+Alt+T xem code | Có | Popup trên trang hiện source app web. Không điều hướng sang file trên máy |
| R4 File .pyw | Không áp dụng | Bản này mở bằng link, không chạy `.pyw` |
| R5 Màu + tô nổi bật | Có | Giữ cách tô của bản desktop |
| R6 Popup theo cửa sổ app | Có | Popup nằm giữa trang app đang mở |
| R7 PDF bằng reportlab | Không áp dụng | Claim ghép PDF từ file CSA. OT xuất PDF từ mẫu Word trên trình duyệt, không dùng reportlab và không gọi Word |
| R8 Lịch sử và load lại | Có | Lịch sử theo tài khoản trên dịch vụ đăng nhập, giữ 10 lần. Không lưu JSON cạnh app |

## 12. Ngoài phạm vi
- Giữ bản desktop, bộ cài `.exe`, hay chạy `.pyw` làm cách dùng chính.
- Tự quét ổ đĩa khi người dùng chưa chọn thư mục.
- Mở File Explorer từ trình duyệt.
- Gọi Microsoft Word trên máy người dùng.
- Đưa setting, mật khẩu, số tài khoản ngân hàng lên GitHub.
- Quên mật khẩu, gửi email kích hoạt, phân quyền admin.
- Tính tiền OT.
- Đổi luật claim hoặc luật giờ OT đã chốt, trừ các điểm trình duyệt bắt buộc đổi ở F24–F26.

## 13. Giả định
- A1: Người dùng mở app bằng Chrome hoặc Edge trên Windows.
- A2: Link app đặt trên GitHub Pages. Source nằm trên GitHub.
- A3: Đăng ký, đăng nhập, setting, template riêng, lịch sử lưu trên một dịch vụ ngoài GitHub. Chọn dịch vụ cụ thể ở bước Plan.
- A4: Ai có link cũng đăng ký được. Không có mã mời.
- A5: Repo GitHub để public nếu GitHub Pages cần repo public. Trong repo không có dữ liệu cá nhân.
- A6: Tên repo đề xuất `AutoClaim`. Tạo repo khi anh đã có tài khoản GitHub và máy đã có Git.
- A7: PDF OT trên web phải đúng chữ đã nhập. Không cam kết từng điểm ảnh trùng bản Word desktop, vì bản web không gọi Word.
- A8: In OT dùng hộp thoại in của trình duyệt, không gửi im lặng ra máy in mặc định như bản Word.
- A9: Thư mục CSA và thư mục lưu không đi theo tài khoản sang máy khác. Sang máy khác phải chọn lại thư mục. Setting và template riêng thì đi theo tài khoản.
- A10: Bản desktop trong thư mục hiện tại giữ nguyên, không xóa. Bản dùng mới là bản web.
- A11: Logo lấy từ `docs/guide/shots/logo.png` hoặc file logo anh gửi. `IMG_6718.png` chưa có trong thư mục này.

## 14. Tiêu chí hoàn thành
- Mở link trên Chrome hoặc Edge, đăng ký, đăng nhập, không chạy exe hay Python trên máy.
- Hai tài khoản thấy setting và lịch sử riêng.
- Chọn thư mục CSA, bấm Chạy, xem trước ra cùng luật với bản desktop trên cùng bộ PDF mẫu.
- Xuất claim: nếu đã chọn thư mục và trình duyệt cho ghi, file nằm đúng `<tag>/<YYYYMMDD>/`. Nếu không ghi được, file được tải về máy.
- Tab OT xuất PDF đúng nội dung đã nhập, lưu thư mục hoặc tải về theo BR6.
- Setting không xuất hiện trong repo GitHub.
- Hướng dẫn, logo, Ctrl+Alt+T chạy trên trang app.

## Lịch sử thay đổi
| Ngày | Phiên bản | Thay đổi | Lý do |
|---|---|---|---|
| 2026-12-25 | 1.0 | Bản nháp đầu | Anh chốt bản web, đăng nhập, chọn thư mục CSA, xuất thư mục hoặc tải về, OT trên web, setting theo tài khoản |
| 2026-12-25 | 1.1 | Cấu hình hiện lại đường dẫn CSA đầy đủ, lưu `SOURCE_DIR` theo tài khoản trên Firebase | Anh chốt cách A, lưu Firebase |
| 2026-12-25 | 1.2 | Hiện trạng thái đang chạy và khối kết quả Xem / In / Tải | Anh duyệt F27–F30 |
| 2026-12-25 | 1.3 | Chạy chỉ đọc PDF có ngày sửa sau mốc ngày claim cuối | Anh duyệt, tránh đọc hết report cũ |
| 2026-12-25 | 1.4 | Chi phí khác có Nội dung, nhiều dòng, mở lại sửa được | Anh duyệt F14 |
| 2026-12-25 | 1.5 | Mở lại trang hoặc refresh thì dừng ở màn đăng nhập | Anh chốt, không tự vào app từ phiên cũ |
| 2026-12-25 | 1.0 | Anh duyệt spec | Gate 1 |
| 2026-12-25 | 1.0 | Anh duyệt plan và bộ test. Repo tên AutoClaim. Database kết nối như PI Dashboard | Gate 2. Chi tiết Firebase ghi ở plan |
| 2026-12-25 | 1.0 | Anh chọn giữ project Firebase cũ `tkb-todo-app`, tên hiển thị AutoClaim | Mã project không đổi được. Dữ liệu AutoClaim để nhánh riêng, không đụng TKB_TODO và ISSUE_Follow |
| 2026-12-25 | 1.0 | Anh tạo project Firebase mới `autoclaim-tkb` và gửi cấu hình app web | Tách khỏi TKB_TODO. Còn thiếu Realtime Database, Authentication và rules |
