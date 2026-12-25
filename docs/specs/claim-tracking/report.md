# BÁO CÁO HOÀN THÀNH: Theo dõi khoản claim v1.0

## Đối chiếu spec
| Mã | Yêu cầu | Đã làm | Test | Ghi chú |
|---|---|---|---|---|
| F1 | Tab Theo dõi | ✅ | Thủ công ✅ | Tab hiện sau đăng nhập |
| F2 | Tạo khoản khi xuất Job | ✅ | TT01–TT02 ✅ | Chưa xuất claim thật trên trình duyệt |
| F3 | Tạo khoản khi xuất OT | ✅ | TT03–TT04 ✅ | Chưa xuất PDF OT thật trong lần này |
| F4 | Ngày dự kiến lúc xuất | ✅ | TT16 ✅, thủ công ✅ | Ngày sai bị chặn, chưa xuất |
| F5 | Combobox 3 cách xem | ✅ | Thủ công ✅ | Đổi được Tổng chờ nhận, Quá hạn, Đã nhận |
| F6–F14 | Tổng, quá hạn, đợt nhận, đóng khoản | ✅ | TT05–TT15 ✅ | Ghi đợt trên trình duyệt chưa chạy được vì Firebase chưa cho ghi nhánh tracking |
| F15 | Lưu theo tài khoản | ✅ code | TT17–TT18 chưa đạt trên máy thật | Đọc `autoclaim/tracking/<uid>` bị Permission denied |
| F16 | Bỏ qua lần xuất cũ | ✅ | Chưa có lần xuất mới để đối chiếu lịch sử cũ | |
| R1 | Hướng dẫn | ✅ | Thủ công ✅ | Có dòng tab Theo dõi |
| R3 | Ctrl+Alt+T | ✅ | Thủ công ✅ | Source có `track-logic.js` |
| R5 | Tô quá hạn | ✅ | TT34 chưa có khoản thật | CSS đã có |

## File đã tạo / sửa
- `web/js/track-logic.js`
- `web/js/app.js`, `web/js/store.js`
- `web/index.html`, `web/css/app.css`
- `tests/web/track.test.js`
- `docs/specs/claim-tracking/*`

## Chưa kiểm chứng được
- Lưu và đọc khoản theo dõi trên Firebase. Rules hiện chưa mở `autoclaim/tracking/<uid>`.
- Xuất Job/OT thật rồi ghi đợt nhận trên trình duyệt, vì chưa lưu được khoản.
- Hai tài khoản không thấy khoản của nhau, cùng lý do trên.

## Việc anh cần làm trên Firebase
Trong Realtime Database → Rules, thêm nhánh sau vào `autoclaim`, ngang hàng `claim_history`:

```json
"tracking": {
  "$uid": {
    ".read": "auth != null && auth.uid === $uid",
    ".write": "auth != null && auth.uid === $uid"
  }
}
```

Publish rules, rồi đăng nhập lại và xuất thử một khoản.

## Quyết định nhỏ em đã tự đưa ra
- Nếu chưa đọc được nhánh tracking, app vẫn vào được. Tab Theo dõi báo cần mở quyền Firebase.
- Nhãn khoản Job lấy từ lịch sử claim vừa ghi. Nhãn OT lấy từ lịch sử OT vừa ghi.

## Hướng dẫn chạy
1. Mở `http://127.0.0.1:8765/` bằng Chrome hoặc Edge.
2. Đăng nhập, xuất Job hoặc OT, nhập ngày dự kiến nhận.
3. Mở tab Theo dõi, chọn cách xem, bấm khoản để ghi đợt nhận.

## Đề xuất cho phiên bản sau
- Mở lại khoản đã đóng.
- Thêm tay khoản đã xuất trước tính năng này.
