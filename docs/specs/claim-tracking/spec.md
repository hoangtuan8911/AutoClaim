# SPEC: Theo dõi khoản claim
- Phiên bản spec: 1.0
- Ngày: 2026-12-25
- Cấp: M
- Trạng thái: Đã chốt

## 1. Mục tiêu
Thêm tab theo dõi trên bản web AutoClaim. Mỗi lần xuất Job (claim công tác) hoặc OT tạo một khoản. Người dùng xem khoản đã nhận chưa, nhận đủ chưa, lý do và ngày dự kiến nhận khi chưa đủ, và còn cần chờ thu thêm hay không.

## 2. Người dùng & bối cảnh sử dụng
- Ai dùng: người đã đăng nhập AutoClaim web.
- Tần suất: sau mỗi lần xuất, và khi nhận tiền claim hoặc giờ OT được tính lương.
- Môi trường: Chrome hoặc Edge trên Windows, mở bằng link. Dữ liệu theo tài khoản trên Firebase `autoclaim-tkb`.

## 3. Input
| Mã | Input | Nguồn | Định dạng | File mẫu |
|---|---|---|---|---|
| I1 | Lần xuất Job thành công | Tab Claim công tác | các dòng đã xuất, gồm chi phí khác | |
| I2 | Lần xuất OT thành công | Tab OT Claim | các file OT đã tạo: ngày request, Reason, các dòng giờ, break time | |
| I3 | Ngày dự kiến nhận | Nhập khi xuất | `dd/mm/yyyy` | |
| I4 | Đợt nhận Job | Tab Theo dõi | ngày nhận, số tiền nhận | |
| I5 | Đợt nhận OT | Tab Theo dõi | ngày nhận, các dòng OT được đánh dấu đã nhận | |
| I6 | Khi chưa đủ | Tab Theo dõi | lý do chọn sẵn, ngày dự kiến nhận mới, chờ nhận thêm Có/Không | |

## 4. Output
| Mã | Output | Định dạng | Nơi lưu / tên file |
|---|---|---|---|
| O1 | Danh sách khoản theo dõi | Bảng trên tab Theo dõi | Tài khoản trên Firebase |
| O2 | Tổng chờ nhận, quá hạn, đã nhận | Số trên tab, tách tiền Job và giờ OT | Màn hình |
| O3 | Kết luận còn cần chờ thu thêm | Chữ trên từng khoản còn mở | Màn hình |

## 5. Chức năng
| Mã | Chức năng | Mô tả hành vi (kiểm tra được) | Bắt buộc / Nên có |
|---|---|---|---|
| F1 | Tab Theo dõi | Sau đăng nhập có tab **Theo dõi**, cùng chỗ với Claim công tác và OT Claim. Job và OT nằm chung tab này | Bắt buộc |
| F2 | Tạo khoản khi xuất Job | **Xác nhận xuất** thành công tạo 1 khoản Job. Một lần xuất có cả HCM và tỉnh vẫn là 1 khoản. Số phải thu bằng tổng tiền trên các dòng đã xuất: tiền ăn hoặc qua đêm của dòng công ty khác N/A, cộng số tiền chi phí khác. Xuất không thành công thì không tạo khoản | Bắt buộc |
| F3 | Tạo khoản khi xuất OT | Một lần **Xuất PDF** hoặc **Xuất và in** thành công tạo 1 khoản OT. Chi tiết từng file đã tạo: ngày request, description là Reason, số giờ. Số giờ bằng tổng thời lượng các dòng giờ trên file, trừ break time của form đó, không nhỏ hơn 0. File bị bỏ vì không ghi đè thì không vào khoản. Không tạo được file nào thì không tạo khoản | Bắt buộc |
| F4 | Ngày dự kiến nhận lúc xuất | Trước khi tạo khoản, app hỏi ngày dự kiến nhận `dd/mm/yyyy`. Thiếu hoặc sai ngày thì không xuất và không tạo khoản | Bắt buộc |
| F5 | Combobox xem | Combobox có **Tổng chờ nhận**, **Quá hạn**, **Đã nhận**. Đổi mục thì bảng đổi theo | Bắt buộc |
| F6 | Tổng chờ nhận | Hiện các khoản còn phần chưa nhận và còn chờ nhận thêm. Hiện tổng tiền Job còn chờ và tổng giờ OT còn chờ, hai số riêng | Bắt buộc |
| F7 | Quá hạn | Hiện các khoản còn chờ nhận mà hôm nay đã sau ngày dự kiến nhận. Tô nổi các khoản này | Bắt buộc |
| F8 | Đã nhận | Hiện phần đã nhận. Job hiện từng đợt tiền đã nhận. OT hiện từng dòng đã đánh dấu nhận, kèm ngày request, description, số giờ | Bắt buộc |
| F9 | Ghi đợt nhận Job | Một khoản Job ghi được nhiều đợt. Mỗi đợt có ngày nhận và số tiền lớn hơn 0. Tổng đã nhận cộng dồn. Nhận đủ khi tổng đã nhận lớn hơn hoặc bằng số phải thu | Bắt buộc |
| F10 | Ghi đợt nhận OT | Một khoản OT ghi được nhiều đợt. Mỗi đợt chọn một hoặc nhiều dòng chưa nhận. Dòng đã nhận hiện ngày request, description, số giờ ở phần đã nhận. Dòng chưa nhận vẫn hiện ngày request và description | Bắt buộc |
| F11 | Chưa đủ | Nếu sau đợt nhận vẫn còn thiếu: bắt buộc chọn lý do `Công ty chưa duyệt`, `Thiếu chứng từ`, `Chuyển thiếu`, hoặc `Khác`; nhập ngày dự kiến nhận mới; chọn chờ nhận thêm Có hoặc Không | Bắt buộc |
| F12 | Chờ nhận thêm | Chọn Có: phần chưa nhận ở lại **Tổng chờ nhận**, và vào **Quá hạn** nếu đã quá ngày dự kiến. App hiện **Cần chờ thu thêm**. Chọn Không: khoản đóng. Phần đã nhận vẫn nằm ở **Đã nhận**. Phần chưa nhận không vào chờ nhận. Không hiện ghi chú còn thiếu. App hiện **Không cần chờ thu thêm** | Bắt buộc |
| F13 | Nhận đủ | Nhận đủ thì khoản không còn ở chờ nhận. App hiện **Không cần chờ thu thêm**. Không hỏi lý do | Bắt buộc |
| F14 | Sửa ngày dự kiến | Khi ghi đợt chưa đủ, ngày dự kiến nhận được sửa. Ngày mới dùng để xét quá hạn | Bắt buộc |
| F15 | Lưu theo tài khoản | Khoản theo dõi lưu theo tài khoản, không giới hạn 10 lần. Đăng nhập lại vẫn thấy. Tài khoản khác không thấy. Lịch sử claim/OT 10 lần giữ nguyên, không thay tab Theo dõi | Bắt buộc |
| F16 | Bỏ qua lần xuất cũ | Lần xuất trước khi có tính năng này không tự vào theo dõi. Không có nút thêm tay khoản cũ | Bắt buộc |

## 6. Quy tắc nghiệp vụ
- BR1: Job theo dõi bằng tiền. OT theo dõi bằng giờ. Không cộng tiền với giờ.
- BR2: Job nhận một phần: số đã nhận vào **Đã nhận**, số còn lại vào **Chờ nhận** nếu chọn chờ nhận thêm.
- BR3: OT nhận một phần: dòng đã đánh dấu vào **Đã nhận**, dòng chưa đánh dấu vào **Chờ nhận** nếu chọn chờ nhận thêm.
- BR4: Quá hạn chỉ áp dụng cho khoản còn chờ nhận. Hôm nay đúng ngày dự kiến thì chưa quá hạn. Sang ngày hôm sau mới quá hạn.
- BR5: Lý do chỉ chọn trong 4 mục đã chốt. Không nhập lý do tự do, trừ khi chọn `Khác` thì được thêm ghi chú ngắn.
- BR6: Ngày trên tab Theo dõi dùng `dd/mm/yyyy`.
- BR7: Không theo dõi số tiền OT. OT liên quan lương nên chỉ ghi giờ, ngày request và description.
- BR8: Luật xuất claim và OT giữ nguyên. Tab Theo dõi không đổi file Excel/PDF.

## 7. Giao diện
1. Thêm tab **Theo dõi**.
2. Đầu tab: combobox xem, tổng tiền Job chờ nhận, tổng giờ OT chờ nhận.
3. Bảng khoản: loại Job hoặc OT, ngày xuất, phải thu, đã nhận, còn chờ, ngày dự kiến, trạng thái, còn cần chờ thu thêm hay không.
4. Bấm một khoản mở chi tiết từng đợt nhận. Khoản OT hiện từng dòng ngày request, description, số giờ, đã nhận hay chưa.
5. Nút ghi đợt nhận trên khoản còn mở.
6. Khoản quá hạn tô nổi. Tổng chờ nhận lớn hơn 0 tô nổi.
7. Khi xuất Job hoặc OT, hỏi ngày dự kiến nhận trước khi tạo khoản.

## 8. Dữ liệu lưu trữ
- Firebase `autoclaim/tracking/<uid>`: danh sách khoản của tài khoản đó.
- Mỗi khoản Job: loại, ngày xuất, nhãn, số phải thu, ngày dự kiến, các đợt nhận tiền, lý do, chờ nhận thêm, trạng thái mở/đóng/đủ.
- Mỗi khoản OT: loại, ngày xuất, nhãn, ngày dự kiến, các dòng ngày request + description + số giờ + đã nhận hay chưa, các đợt nhận, lý do, chờ nhận thêm, trạng thái.
- Không lưu dữ liệu theo dõi lên GitHub. Không giới hạn 10 khoản.

## 9. Xử lý lỗi & ngoại lệ
| Tình huống | Hành vi của app |
|---|---|
| Ngày dự kiến trống hoặc sai | Không xuất, không tạo khoản. Báo nhập ngày `dd/mm/yyyy` |
| Số tiền đợt nhận trống, 0, hoặc không phải số | Không ghi đợt. Báo lại |
| Đợt OT không chọn dòng nào | Không ghi đợt |
| Chưa đủ mà chưa chọn lý do hoặc chưa có ngày dự kiến mới | Không lưu đợt |
| Mất mạng khi lưu theo dõi | Báo chưa lưu được. Không báo đã lưu |
| Chưa có khoản | Bảng trống, tổng bằng 0 |

## 10. Thao tác nguy hiểm & bảo vệ
| Thao tác | Cách bảo vệ |
|---|---|
| Đóng khoản khi chọn không chờ nhận thêm | Hỏi lại trước khi đóng. Đóng rồi thì phần chưa nhận không quay lại chờ nhận ở bản này |
| Ghi đợt nhận | Hiện số đã nhận và số còn lại trước khi lưu |

## 11. Yêu cầu chuẩn (R1–R8)
| Mã | Áp dụng? | Ghi chú |
|---|---|---|
| R1 Nút Hướng dẫn | Có | Thêm cách dùng tab Theo dõi |
| R2 Logo TaKebong | Có | Giữ logo hiện có |
| R3 Ctrl+Alt+T xem code | Có | Popup source gồm phần theo dõi |
| R4 File .pyw | Không áp dụng | Bản web |
| R5 Màu + tô nổi bật | Có | Quá hạn và tổng chờ nhận tô nổi |
| R6 Popup theo cửa sổ app | Có | Popup ngày dự kiến, ghi đợt, xác nhận đóng nằm trên trang app |
| R7 PDF bằng reportlab | Không áp dụng | Không xuất PDF theo dõi |
| R8 Lịch sử và load lại | Có | Khoản theo dõi lưu theo tài khoản và mở lại được. Không lưu JSON cạnh app |

## 12. Ngoài phạm vi
- Bản desktop.
- Đọc sao kê ngân hàng.
- Tính tiền OT.
- Thêm tay khoản đã xuất trước tính năng này.
- Mở lại khoản đã đóng.
- Đổi luật xuất claim hoặc OT.
- Đưa app lên GitHub trong phần việc này.

## 13. Giả định
- A1: Job là claim công tác.
- A2: Ngày request của OT là ngày trên file OT đã xuất. Description là Reason `Job cho Customer - Work order: WO`.
- A3: Số giờ OT trừ break time, vì giờ lương thường đã trừ giờ nghỉ.
- A4: Hôm nay đúng ngày dự kiến thì chưa quá hạn.
- A5: Chọn `Khác` thì có ô ghi chú, không bắt buộc.
- A6: Rules Firebase hiện khóa theo uid. Thêm nhánh `tracking/<uid>` chỉ chủ tài khoản đọc ghi được. Nếu rules đang liệt kê từng nhánh, anh publish lại rules trước khi dùng tab này.

## 14. Tiêu chí hoàn thành
- Xuất Job thành công thì tab Theo dõi có 1 khoản đúng tổng tiền.
- Xuất OT thành công thì khoản OT liệt kê đúng ngày request, description, số giờ.
- Combobox đổi được 3 cách xem. Nhận một phần chia đúng đã nhận và chờ nhận.
- Chưa đủ thì lưu được lý do và ngày dự kiến. Quá ngày đó thì khoản vào Quá hạn.
- Không chờ nhận thêm thì khoản đóng, không hiện ghi chú còn thiếu.
- Tài khoản khác không thấy khoản theo dõi.

## Lịch sử thay đổi
| Ngày | Phiên bản | Thay đổi | Lý do |
|---|---|---|---|
| 2026-12-25 | 1.0 | Bản nháp đầu | Anh chốt theo dõi từng lần xuất, gộp Job và OT, combobox 3 cách xem, ngày dự kiến, lý do chọn sẵn, OT theo cách A |
| 2026-12-25 | 1.0 | Anh duyệt spec, plan và bộ test | Gate 1 và Gate 2 |
