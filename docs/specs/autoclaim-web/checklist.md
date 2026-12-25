# CHECKLIST: AutoClaim bản web

Soát spec 1.0 đã chốt, ngày 2026-12-25.

- [x] Mọi chức năng đều có input, output và hành vi rõ ràng
- [x] Mọi chức năng đều kiểm tra được
- [x] Không có hai yêu cầu mâu thuẫn nhau trong spec. F16/F20/BR6 đã thống nhất: ghi thư mục trước, không được thì tải về
- [x] Đã xử lý lỗi chính: sai trình duyệt, mất quyền thư mục, thiếu setting, sai template, trùng tên đăng nhập, mất mạng
- [x] Đã xác định thao tác nguy hiểm và cách bảo vệ
- [x] File mẫu template: `Template_Claim.xlsx`, `OT Form.docx` có trong thư mục project
- [ ] File PDF CSA mẫu chưa có trong project. Luật đọc PDF sẽ đối chiếu thư mục CSA thật trên máy anh khi nghiệm thu
- [x] Phạm vi rõ, có mục Ngoài phạm vi
- [x] R1–R8 đã ghi áp dụng hoặc không áp dụng
- [x] Tiêu chí hoàn thành đo được

Còn mở, không chặn viết plan/test, nhưng chặn lúc đưa app lên mạng:
- Tài khoản GitHub và Supabase của anh
- Chỗ mở app: GitHub Pages theo spec, hoặc đổi host vì điều khoản mật khẩu
- Logo gốc `IMG_6718.png` nếu anh muốn đúng file đó
