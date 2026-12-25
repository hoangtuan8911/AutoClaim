# PLAN: Theo dõi khoản claim

## Công nghệ
| Thành phần | Lựa chọn | Lý do |
|---|---|---|
| Giao diện | HTML/CSS/JS sẵn có của `web/` | Thêm tab, không đổi cách mở app |
| Luật theo dõi | `web/js/track-logic.js` hàm thuần | Test Vitest không cần giao diện |
| Lưu trữ | Firebase `autoclaim/tracking/<uid>` | Cùng chỗ setting và lịch sử, theo tài khoản |
| Test | Vitest hiện có | Đã dùng cho luật claim và OT |

## Phương án đã cân nhắc
- Phương án chọn: tab mới, tạo khoản lúc xuất thành công, ghi đợt nhận trên tab.
- Gộp vào popup Lịch sử: không chọn, vì lịch sử chỉ giữ 10 lần và dùng để xuất lại.
- Tính quá hạn theo số ngày chờ: anh đã đổi sang ngày dự kiến cụ thể.

## Cấu trúc file
```
web/index.html
web/css/app.css
web/js/app.js
web/js/store.js
web/js/track-logic.js
tests/web/track.test.js
docs/specs/claim-tracking/
```

## Mô hình dữ liệu
`autoclaim/tracking/<uid>` lưu `{ "_json": "..." }` giống các nhánh khác.

Khoản Job:
```
{
  id, kind: "job", exported_at, label,
  due_amount, expected_date,
  receipts: [{ at, amount }],
  reason, reason_note, wait_more, status
}
```

Khoản OT:
```
{
  id, kind: "ot", exported_at, label, expected_date,
  lines: [{ request_date, description, hours, received }],
  receipts: [{ at, line_indexes: [] }],
  reason, reason_note, wait_more, status
}
```

`status`: `open`, `closed`, `paid`.

## Luồng xử lý chính
1. Xuất Job hoặc OT. Hỏi ngày dự kiến. Sai ngày thì dừng, chưa xuất.
2. Xuất thành công thì tạo khoản và lưu tracking.
3. Tab Theo dõi đọc tracking, tính đã nhận / còn chờ / quá hạn / cần chờ thu thêm.
4. Ghi đợt nhận. Nếu còn thiếu thì bắt lý do, ngày dự kiến mới, chờ nhận thêm.
5. Không chờ nhận thêm thì hỏi xác nhận rồi đóng khoản.

## Đóng gói và chạy
Mở app web như hiện tại. Không thêm bước cài đặt.

## Rủi ro kỹ thuật
| Rủi ro | Giảm thiểu |
|---|---|
| Rules Firebase chưa có nhánh tracking | Spec A6. Nếu lưu bị từ chối, báo chưa lưu và nhờ anh publish rules |
| Tổng tiền claim lệch file Excel | Cộng đúng các ô tiền mà `claim-xlsx.js` đang ghi |
| Giờ OT lệch form | Tính từ các dòng giờ đã xuất, trừ break time của form |
