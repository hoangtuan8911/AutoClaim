# TESTS: AutoClaim bản web
🔒 Trạng thái: ĐÃ KHOÁ (2026-12-25)

Luật claim đối chiếu bản desktop. Luật OT đối chiếu spec OT 1.4 và `docs/specs/ot-claim/tests.md`.
Trình duyệt nghiệm thu: Chrome hoặc Edge trên Windows.
PDF CSA thật lấy từ thư mục CSA trên máy anh khi chạy test thủ công. Project hiện chưa có sẵn bộ PDF CSA mẫu.

| Mã | Chức năng | Loại | Điều kiện / Input | Thao tác | Kết quả mong đợi | Tự động? |
|---|---|---|---|---|---|---|
| TW01 | F1 | Bình thường | Link app, Chrome | Mở link | Hiện màn đăng nhập. Không cần chạy exe hay file Python | Thủ công |
| TW02 | F26 | Lỗi | Trình duyệt không có `showDirectoryPicker` | Mở app | Báo cần Chrome hoặc Edge. Không vào phần quét | Thủ công |
| TW03 | F2 | Bình thường | Tên mới, mật khẩu 8 ký tự trở lên, nhập lại khớp | Đăng ký | Tạo tài khoản, vào app | Thủ công |
| TW04 | F2 | Lỗi | Tên đã có, khác hoa thường | Đăng ký | Báo trùng. Không tạo tài khoản | Có |
| TW05 | F2 | Biên | Mật khẩu 7 ký tự | Đăng ký | Không tạo tài khoản. Báo tối thiểu 8 ký tự | Có |
| TW06 | F2 | Lỗi | Hai ô mật khẩu khác nhau | Đăng ký | Không tạo tài khoản | Có |
| TW07 | F3 | Bình thường | Tài khoản đúng | Đăng nhập, rồi Đăng xuất | Vào app, rồi về màn đăng nhập | Thủ công |
| TW07b | F3 | Bình thường | Đã đăng nhập | Refresh trang | Dừng ở màn đăng nhập. Không vào app khi chưa bấm Đăng nhập | Thủ công |
| TW08 | F3, F4 | Lỗi | Sai mật khẩu. Bấm quên mật khẩu nếu có dòng chữ | Đăng nhập | Không vào app. Màn hình nói bản này không khôi phục mật khẩu | Thủ công |
| TW09 | F5, BR8 | Bình thường | User A lưu khu vực HCM. User B chưa có setting | Đăng nhập B, rồi lại A | B không thấy HCM của A. A vẫn thấy HCM | Thủ công |
| TW10 | F5 | Bình thường | Đổi tiền ăn, Lưu, đăng nhập máy hoặc trình duyệt khác cùng tài khoản | Mở Cấu hình | Tiền ăn mới còn đó | Thủ công |
| TW11 | F9 | Bình thường | Tài khoản mới chưa setting | Sau đăng nhập | Mở Cấu hình. Chưa cho Chạy claim | Thủ công |
| TW12 | F10 | Bình thường | File `settings.dat` mẫu, chưa bấm Lưu | Nhập settings.dat | Các ô được điền. Tải lại trang khi chưa Lưu thì setting cũ không đổi | Thủ công |
| TW13 | F6 | Bình thường | Tài khoản chưa có template riêng | Mở Cấu hình | Đang dùng `Template_Claim.xlsx` và `OT Form.docx` mặc định | Thủ công |
| TW14 | F7 | Bình thường | Chọn xlsx có sheet `MTVN-Period expenses`, Lưu, đăng nhập lại | Cấu hình | Vẫn dùng template riêng của tài khoản đó | Thủ công |
| TW15 | F7 | Lỗi | File xlsx không có sheet claim | Chọn template | Báo sai mẫu. Template đang dùng không đổi | Có |
| TW16 | F7, BR8 | Bình thường | A đổi template OT. B đăng nhập | Tab OT của B | B vẫn mẫu mặc định hoặc mẫu riêng của B | Thủ công |
| TW17 | F8 | Bình thường | Chrome, chọn thư mục CSA | Bấm chọn thư mục | App hiện tên thư mục đã chọn. Chưa quét cho đến khi bấm Chạy | Thủ công |
| TW18 | F24 | Bình thường | Đã chọn thư mục, đóng hết tab app, mở lại | Vào Claim | Nếu trình duyệt còn quyền thì dùng lại. Mất quyền thì yêu cầu chọn lại, không tự đọc ổ đĩa | Thủ công |
| TW19 | F8 | Lỗi | Chưa chọn thư mục CSA | Bấm Chạy | Không quét. Ô thư mục được báo | Thủ công |
| TW20 | F12 | Bình thường | Tên `VT123.pdf` và `abc_coverpage.pdf` | Lọc file | Cả hai bị bỏ | Có |
| TW21 | F12 | Bình thường | Chữ PDF có `METTLER TOLEDO`, Service Date đúng format, State `Ho Chi Minh City`, khu vực HCM | Đọc PDF | Là nội thành HCM. Ngày hiện `dd/mm/yyyy` | Có |
| TW22 | F12 | Bình thường | Cùng PDF TW21, State không phải HCM | Đọc PDF | Vào nhóm tỉnh | Có |
| TW23 | F12 | Lỗi | PDF không có `METTLER TOLEDO` | Đọc PDF | Bỏ qua, lý do không phải CSA | Có |
| TW24 | F12 | Lỗi | Service Date sai format đang chọn | Đọc PDF | Bỏ qua, lý do sai format | Có |
| TW25 | F12 | Biên | Ngày claim cuối 08/12/2026. PDF tạo ngày 08/12/2026 | Lọc theo ngày claim cuối | Bỏ, vì chỉ lấy PDF tạo sau ngày đó | Có |
| TW26 | F12 | Bình thường | Hai CSA cùng ngày, một nội thành một tỉnh | Gom dòng | Giữ CSA tỉnh, bỏ bản kia, có lý do trùng ngày | Có |
| TW27 | F12 | Bình thường | Thư mục CSA thật trên máy anh, cùng setting với bản desktop | Chạy trên web và trên bản desktop | Cùng tập ngày được lấy và cùng tập bị bỏ | Thủ công |
| TW28 | F13 | Bình thường | Đã quét có dòng | Xem trước | Hai cột nội thành và ngoại thành. Chưa có file xuất mới | Thủ công |
| TW29 | F13 | Bình thường | Một dòng xem trước | Tích Qua đêm, sửa tiền, bấm − | Dòng đổi tiền hoặc biến mất khỏi danh sách xuất | Thủ công |
| TW30 | F13 | Bình thường | Thư mục lưu còn quyền, đã có thư mục kết quả cũ | Bấm Lấy ngày | Điền ngày claim cuối từ thư mục đó | Thủ công |
| TW31 | F14 | Bình thường | Thêm một dòng chi phí khác nhóm TINH, xác nhận | Xem trước | Dòng nằm cuối cột tỉnh | Thủ công |
| TW32 | F15 | Bình thường | Đính kèm 1 file jpg cho vùng HCM | Xác nhận xuất | Report PDF HCM có thêm trang ảnh ở cuối | Thủ công |
| TW33 | F16 | Bình thường | Đã chọn thư mục lưu, trình duyệt cho ghi, có dòng HCM | Xác nhận xuất | Có `<thư mục>/HCM/<YYYYMMDD>/Claim_Summary_HCM.xlsx` và `Report_HCM.pdf`. Logo mẫu Excel còn | Thủ công |
| TW34 | F16 | Bình thường | Ngày claim cuối sớm hơn thư mục kết quả đã có | Xác nhận xuất, chọn không xóa | Không xóa thư mục. Không xuất nhóm đó | Thủ công |
| TW35 | BR6, BR7 | Bình thường | Không chọn thư mục lưu, hoặc giả lập mất quyền ghi | Xác nhận xuất | Trình duyệt tải `Claim_Summary_<tag>.xlsx` và `Report_<tag>.pdf`. Có báo đã chuyển sang tải file | Thủ công |
| TW36 | BR6 | Bình thường | Hàm chọn cách lưu | Gọi với quyền ghi còn, rồi với quyền ghi mất | Lần 1 trả về ghi thư mục. Lần 2 trả về tải file | Có |
| TW37 | F25 | Bình thường | Xuất xong vào thư mục | Xem thông báo | Có tên thư mục. App không mở Explorer | Thủ công |
| TW38 | F17 | Bình thường | Xuất claim thành công 11 lần | Mở Lịch sử | Còn 10 lần mới nhất | Có |
| TW39 | F17 | Bình thường | Một mục lịch sử | Mở lại | Form hiện lại số liệu đã lưu. Không quét PDF lại | Thủ công |
| TW40 | F18 | Bình thường | Thứ Tư 03/12/2026, 06:00–20:00 | Tính OT | 2 dòng: 06:00–07:15 và 18:15–20:00. Phần bỏ 07:15–18:15 | Có |
| TW41 | F18 | Lỗi nghiệp vụ | Thứ Tư 09:00–17:00 | Tính OT | Không còn dòng. Không có tên file | Có |
| TW42 | F18 | Biên | Thứ Tư 07:15–18:15 | Tính OT | Không còn dòng | Có |
| TW43 | F18 | Bình thường | Thứ Bảy 31/10/2026, 08:00–17:00 | Tính OT | 1 dòng 08:00–17:00 | Có |
| TW44 | F18 | Bình thường | 01/01/2026, 08:00–17:00 | Tính OT | 1 dòng nguyên ca | Có |
| TW45 | F18 | Bình thường | Job `Lắp đặt máy X-ray`, Customer `Nhà máy bia Dung Quất`, WO `370383434` | Ghép Reason | `Lắp đặt máy X-ray cho Nhà máy bia Dung Quất - Work order: 370383434` | Có |
| TW46 | F18 | Bình thường | Thứ Sáu 18:15 04/12/2026 đến thứ Bảy 10:00 05/12/2026, Giữ 1 file | Tính OT | 1 file, 1 dòng 18:15 04/12 → 10:00 05/12 | Có |
| TW47 | F18 | Bình thường | 01/12/2026 20:00 đến 03/12/2026 20:00 | Tính OT | 3 file, mỗi ngày một file | Có |
| TW48 | F18 | Lỗi | Ca tính ra 5 dòng giờ | Xuất | Không tạo PDF. Báo form chỉ chứa 4 dòng | Có |
| TW49 | F18 | Lỗi | Hai form cùng ra tên PDF một ngày | Xuất | Không tạo file nào. Báo ngày trùng | Có |
| TW50 | F18 | Lỗi | Giờ `07:10` | Kiểm tra | Không xuất. Báo bước 15 phút | Có |
| TW51 | F18 | Bình thường | Bắt đầu 03/12/2026, số ngày 3 | Tính ngày kết thúc | 05/12/2026 | Có |
| TW52 | F18 | Bình thường | Ca TW40 | Xem trước | Hiện khoảng bị bỏ và hai dòng giữ. Đổi break time thì xem trước đổi | Thủ công |
| TW53 | F19 | Bình thường | Một ngày cuối tuần, break `01:00`, đủ 3 ô nội dung, mẫu mặc định | Điền docx | Đúng các ô spec OT mục 6.2. Chữ ký trống. Hai câu Please... không còn. File mẫu gốc không đổi | Có |
| TW54 | F19 | Bình thường | Docx đã điền TW53 | Chuyển PDF | PDF mở được, đọc thấy Reason, giờ, break time đã nhập. Không phải file 0 byte | Thủ công |
| TW55 | F19 | Lỗi | Tài khoản không còn mẫu OT, và mẫu mặc định cũng bị giả lập thiếu | Xuất PDF | Báo thiếu mẫu. Không tạo PDF | Thủ công |
| TW56 | F20 | Bình thường | Đã chọn thư mục OT, cho ghi | Xuất PDF | File `YYYY_MM_DD_OT Form.pdf` nằm trong thư mục đó | Thủ công |
| TW57 | F20, BR6 | Bình thường | Không ghi được thư mục OT | Xuất PDF | Trình duyệt tải PDF về máy. Có báo | Thủ công |
| TW58 | F20 | Lỗi | PDF cùng tên đã có, chọn không ghi đè | Xuất PDF | File cũ giữ nguyên | Thủ công |
| TW59 | F22 | Bình thường | Xuất OT thành công 11 lần | Mở Lịch sử OT | Còn 10 lần mới nhất. Mở lại vào form | Có |
| TW60 | F21 | Bình thường | Một form hợp lệ | Xuất và in, đồng ý | Có PDF. Hiện hộp thoại in của trình duyệt. Hủy ở câu hỏi thì không có PDF mới | Thủ công |
| TW61 | R1 | Bình thường | Đã đăng nhập | Bấm Hướng dẫn | Popup có đăng nhập, chọn thư mục, claim, OT, nơi lưu file | Thủ công |
| TW62 | R2 | Bình thường | Mở app | Xem trang và tab trình duyệt | Có logo TaKebong. Favicon dùng icon app | Thủ công |
| TW63 | R3 | Bình thường | App đang mở | Ctrl+Alt+T | Popup trên trang hiện source web. Không mở file trên máy | Thủ công |
| TW64 | R5, R6 | Bình thường | Ô setting sai, popup báo lỗi | Lưu / hiện popup | Ô sai tô đỏ. Popup nằm trên trang app | Thủ công |
| TW65 | BR5 | Bình thường | Repo sắp đưa lên GitHub | Soát file | Không có `settings.dat`, `claim_history.json`, `ot_history.json`, file claim đã xuất, khóa `service_role` | Thủ công |
| TW66 | F3 | Lỗi | Đã đăng nhập A, biết đường dẫn dữ liệu | Đọc setting user khác bằng phiên A | Bị từ chối. Không thấy số tài khoản ngân hàng của user khác | Thủ công |
