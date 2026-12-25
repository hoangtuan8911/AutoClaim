# ANALYZE: AutoClaim bản web

Đối chiếu spec 1.0, plan, tasks, tests.

| Spec | Task | Test |
|---|---|---|
| F1 | T1, T16 | TW01, TW02 |
| F2, F3, F4 | T2 | TW03–TW08 |
| F5, F9, F10 | T3 | TW09–TW12 |
| F6, F7 | T4 | TW13–TW16 |
| F8, F24 | T5 | TW17–TW19 |
| F11–F15 | T6, T7 | TW20–TW32 |
| F16, F25, BR6, BR7 | T8 | TW33–TW37 |
| F17 | T9 | TW38, TW39 |
| F18 | T10 | TW40–TW52 |
| F19–F23 | T11, T12 | TW53–TW60 |
| F26 | T1 | TW02 |
| R1, R2, R3, R5, R6 | T1, T13 | TW61–TW64 |
| R8 | T9, T12 | TW38, TW59 |

Không có task ngoài spec. Plan dùng trang tĩnh, khớp môi trường Chrome/Edge. R4 và R7 ghi không áp dụng, không có task làm `.pyw` hay reportlab.

Lệch còn lại: anh đổi database từ Supabase sang Firebase như PI Dashboard. Spec A3 cho phép chọn dịch vụ ở bước Plan. Plan đã sửa. Tests không ghi tên Supabase nên giữ nguyên, đã khóa sau khi anh duyệt.

Anh đã tạo project Firebase mới `autoclaim-tkb` và gửi cấu hình app web. Spec F3 và TW66 vẫn giữ. Chưa code phần tài khoản cho đến khi Realtime Database, Authentication Email/Password và rules theo uid đã bật.
