# TESTS: Theo dõi khoản claim
🔒 Trạng thái: ĐÃ KHOÁ (2026-12-25)

| Mã | Chức năng | Loại | Điều kiện / Input | Thao tác | Kết quả mong đợi | Tự động? |
|---|---|---|---|---|---|---|
| TT01 | F2 | Bình thường | 2 dòng tiền ăn 200.000, 1 dòng N/A, 1 chi phí khác 50.000 | Tính phải thu Job | 450.000 | Có |
| TT02 | F2 | Biên | Chỉ dòng N/A, không chi phí khác | Tính phải thu Job | 0 | Có |
| TT03 | F3 | Bình thường | Dòng 18:15–20:00, break 01:00 | Tính giờ OT | 0.75 giờ | Có |
| TT04 | F3 | Biên | Tổng dòng giờ ngắn hơn break time | Tính giờ OT | 0 giờ | Có |
| TT05 | F9, BR2 | Bình thường | Phải thu 450.000, nhận 200.000, chờ nhận thêm Có | Ghi đợt | Đã nhận 200.000. Chờ nhận 250.000. Cần chờ thu thêm | Có |
| TT06 | F9, F13 | Bình thường | Phải thu 450.000, nhận 450.000 | Ghi đợt | Đủ. Không cần chờ thu thêm. Không còn chờ nhận | Có |
| TT07 | F9 | Biên | Phải thu 450.000, nhận 500.000 | Ghi đợt | Coi là đủ. Không cần chờ thu thêm | Có |
| TT08 | F12 | Bình thường | Còn thiếu, chờ nhận thêm Không | Đóng khoản | Phần đã nhận còn ở Đã nhận. Phần thiếu không vào chờ nhận. Không có chữ còn thiếu | Có |
| TT09 | F10, BR3 | Bình thường | OT 2 dòng, nhận 1 dòng, chờ nhận thêm Có | Ghi đợt | Dòng đã nhận vào Đã nhận. Dòng kia còn chờ, vẫn hiện ngày request và description | Có |
| TT10 | F11 | Lỗi | Chưa đủ, chưa chọn lý do | Lưu đợt | Không lưu | Có |
| TT11 | F11 | Bình thường | Chưa đủ, lý do `Chuyển thiếu`, ngày mới | Lưu đợt | Lưu lý do và ngày dự kiến mới | Có |
| TT12 | F7, BR4 | Biên | Ngày dự kiến 25/12/2026, hôm nay 25/12/2026, còn chờ | Xét quá hạn | Chưa quá hạn | Có |
| TT13 | F7, BR4 | Bình thường | Ngày dự kiến 25/12/2026, hôm nay 26/12/2026, còn chờ | Xét quá hạn | Quá hạn | Có |
| TT14 | F7 | Bình thường | Đã đủ hoặc đã đóng, ngày dự kiến đã qua | Xét quá hạn | Không vào Quá hạn | Có |
| TT15 | F6, BR1 | Bình thường | 1 khoản Job chờ 250.000, 1 khoản OT chờ 1.5 giờ | Tính tổng | Tiền 250.000. Giờ 1.5. Không cộng chung | Có |
| TT16 | F4 | Lỗi | Ngày dự kiến `32/12/2026` | Xuất | Không tạo khoản | Có |
| TT17 | F15 | Bình thường | Tài khoản A có khoản | Đăng nhập lại A | Thấy khoản cũ | Thủ công |
| TT18 | F15 | Lỗi | Tài khoản B | Đăng nhập B | Không thấy khoản của A | Thủ công |
| TT19 | F2, F4 | Bình thường | Xuất Job thành công, ngày dự kiến hợp lệ | Xác nhận xuất | Có 1 khoản Job đúng tổng tiền | Thủ công |
| TT20 | F2 | Bình thường | Một lần xuất có HCM và tỉnh | Xác nhận xuất | Chỉ 1 khoản, tổng cộng hai vùng | Thủ công |
| TT21 | F3 | Bình thường | Xuất OT 2 file thành công | Xuất PDF | 1 khoản OT, 2 dòng ngày request, description, số giờ | Thủ công |
| TT22 | F16 | Bình thường | Lịch sử có lần xuất cũ | Mở Theo dõi | Khoản cũ không tự hiện | Thủ công |
| TT23 | F1, F5 | Bình thường | Đã đăng nhập | Mở tab Theo dõi, đổi combobox | Có 3 mục xem. Bảng đổi theo mục | Thủ công |
| TT24 | F8 | Bình thường | Job đã nhận một phần | Chọn Đã nhận | Thấy đợt tiền đã nhận | Thủ công |
| TT25 | F9 | Bình thường | Khoản Job còn mở | Ghi 2 đợt | Chi tiết hiện 2 đợt | Thủ công |
| TT26 | F10 | Bình thường | Khoản OT còn dòng chưa nhận | Ghi đợt, chọn 1 dòng | Dòng đó thành đã nhận | Thủ công |
| TT27 | F11 | Lỗi | Chưa đủ, bỏ trống ngày dự kiến mới | Lưu | Không lưu đợt | Thủ công |
| TT28 | F12 | Bình thường | Chọn không chờ nhận thêm | Xác nhận đóng | Khoản đóng. Hỏi lại trước khi đóng | Thủ công |
| TT29 | F14 | Bình thường | Đợt chưa đủ, đổi ngày dự kiến | Lưu | Ngày mới hiện trên khoản | Thủ công |
| TT30 | F6 | Biên | Không có khoản | Mở Tổng chờ nhận | Bảng trống, tổng 0 | Thủ công |
| TT31 | Mục 9 | Lỗi | Đợt Job số tiền 0 | Lưu | Không ghi đợt | Thủ công |
| TT32 | F15 | Lỗi | Giả lập mất mạng khi lưu | Ghi đợt | Báo chưa lưu được | Thủ công |
| TT33 | R1 | Bình thường | Đã đăng nhập | Bấm Hướng dẫn | Có cách dùng tab Theo dõi | Thủ công |
| TT34 | R5 | Bình thường | Có khoản quá hạn | Mở Quá hạn | Khoản được tô nổi | Thủ công |
| TT35 | R3 | Bình thường | App đang mở | Ctrl+Alt+T | Popup source có phần theo dõi | Thủ công |
