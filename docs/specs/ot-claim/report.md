# BÁO CÁO HOÀN THÀNH: Tab OT Claim v1.0

## Đối chiếu spec

| Mã | Yêu cầu | Đã làm | Test | Ghi chú |
|---|---|---|---|---|
| F1 | Hai tab, mở vào Claim công tác | ✅ | TC26 thủ công | Smoke không cửa sổ: tab đầu là Claim công tác |
| F2 | Cấu hình OT | ✅ | TC15, TC16 thủ công | Khóa có trong code. `settings.dat` chưa đổi vì chưa bấm Lưu |
| F3 | Ngày lễ / cuối tuần / ngày làm bù | ✅ | TC05–TC10 ✅ | |
| F4 | Cắt khung 07:15–18:15 | ✅ | TC01–TC04, TC28 ✅ | |
| F5 | Popup phần bị cắt | ✅ | TC17 thủ công | Logic đã có. Chưa bấm popup trên app |
| F6 | Hỏi tách hoặc giữ khi sang ngày hôm sau | ✅ | TC11 ✅, TC18 thủ công | |
| F7 | Ca từ 2 đêm trở lên thì mỗi ngày một file | ✅ | TC13 ✅ | |
| F8 | Reason đủ 3 ô | ✅ | TC14 ✅, TC29 thủ công | |
| F9 | Điền form, chữ đen, giữ logo, không đụng file gốc | ✅ | TC19, TC20 ✅ | Điền bằng Word |
| F10 | Một PDF mỗi ngày, hỏi ghi đè | ✅ | Xuất tạm ✅, TC21–TC23 thủ công | PDF thử nằm ở thư mục tạm, không ghi vào thư mục OT |
| F11 | Hỏi trước khi in | ✅ | TC24, TC25 thủ công | Chưa gửi lệnh in |
| F12 | Xem trước, sửa break và Ngày lễ thì tính lại | ✅ | TC17 thủ công | |
| R1 | Hướng dẫn có mục OT | ✅ | TC27 thủ công | |
| R3 | Ctrl+Alt+T gồm `ot_claim.py` | ✅ | TC27 thủ công | |
| R7 | PDF bằng reportlab | Không áp dụng | | PDF OT do Word xuất để giữ nguyên form |

## File đã tạo / sửa

- `ot_claim.py` — luật giờ và điền form
- `AutoClaim.pyw` — tab OT Claim, cấu hình, hướng dẫn, xem mã nguồn
- `autoclaim_core.py` — khóa OT trong settings
- `build.bat` — hidden import cho lần build sau
- `tests/test_ot_claim.py`
- `docs/specs/ot-claim/` — spec, plan, tasks, tests, report này

Đã xóa script dò lỗi tạm trong `tests\` (`_xml_diff.py`, `_word_open.py`, `_word_fill.py`).

## Đã kiểm chứng

- `py -3 -m pytest tests/test_ot_claim.py`: 17 passed (TC01–TC14, TC19, TC20, TC28).
- Xuất một PDF cuối tuần 31/10/2026 vào thư mục tạm: file `2026_10_31_OT Form.pdf`, 135585 byte, không còn docx cạnh PDF. Word automation tắt sau khi xuất. File Word anh đang mở (`2026_11_01_OT Form.docx`) không bị đóng.
- Mẫu `OT Form.docx` không bị ghi đè (TC19 so sánh byte).

## Chưa kiểm chứng được

- Chưa bấm trên cửa sổ app: thêm/xóa ngày lễ rồi mở lại, popup xem trước, sửa break 01:00 thành 00:30, Hủy khi ca qua đêm, ghi đè PDF, thiếu mẫu, thiếu Word, In / Không in, tab Claim công tác sau khi có tab mới, nút Hướng dẫn và Ctrl+Alt+T.
- Chưa xuất PDF vào `D:\Documents\Claim\OT`.
- Chưa build lại `AutoClaim_Setup.exe`. Bản cài hiện tại chưa có tab này. Lần build sau dùng `build.bat` đã sửa.
- pytest in `Windows fatal exception` 0x800706be / 0x800706ba lúc thả đối tượng Word sau khi Quit. Bộ test vẫn đạt, tiến trình xuất PDF riêng thoát mã 0. Chưa mở app và bấm Xuất PDF để xem cửa sổ Tk có còn sống không.

## Quyết định nhỏ em đã tự đưa ra

- Sửa XML của docx bằng ElementTree thì Word báo file hỏng. App copy mẫu rồi điền ô bằng Word.
- PDF xuất trong cùng phiên Word, `OpenAfterExport=False`. Không lưu docx đã điền cạnh PDF.
- File tạm tạo bằng `mkstemp` được đóng handle trước khi Word mở, rồi xóa sau khi xuất.
- Danh sách ngày lễ mặc định giữ như spec đã chốt. `31/08/2026` và `22/08/2026` không nằm trong mặc định.

## Hướng dẫn chạy

1. Mở `D:\TEMP\AUTOCLAIM\AutoClaim.pyw` (cần Python và Microsoft Word).
2. Vào tab **OT Claim**. Người làm lấy từ Cấu hình.
3. Nhập ngày giờ, job, customer, WO. Break time mặc định `01:00`.
4. **Xem trước**, rồi **Xuất PDF**. File nằm ở thư mục trong Cấu hình, mặc định `D:\Documents\Claim\OT`, tên `YYYY_MM_DD_OT Form.pdf`.
5. App hỏi **In** hoặc **Không in**. Chỉ bấm In khi muốn in.

## Spec 1.1 (2026-12-17)

- Mẫu điền là `OT Form.docx` cạnh app. File đã copy vào `D:\TEMP\AUTOCLAIM`. `build.bat` và `installer.iss` sẽ mang theo ở lần build sau, và không ghi đè nếu máy đã có file.
- Nút **Thêm ngày OT**. Tiêu đề **Form 1**, **Form 2**. Form mới để trống Reason, có nút **Copy từ form trước**. **Trong ngày** hoặc **Số ngày** tự điền ngày kết thúc; sửa tay ngày kết thúc vẫn được. Sau khi lưu PDF có popup. Giờ chọn bước 15 phút.
- **Xuất PDF** chỉ lưu. **Xuất và in** hỏi «Xuất và in N file?» rồi in. Hai form cùng một ngày thì không tạo file nào.
- Test tự động thêm TC30–TC33, cộng với bộ cũ: phần logic 19 passed, TC19–TC20 passed. Đã mở app không cửa sổ: thêm ca copy chữ, xem trước ra 2 PDF, ngày trùng thì chặn.

## Đề xuất cho phiên bản sau (chưa làm)

- Build lại bộ cài sau khi anh nghiệm thu tab trên file `.pyw`.
- Cập nhật ảnh trong hướng dẫn.
- Làm im cảnh báo COM mà pytest in ra khi Word đã Quit.
