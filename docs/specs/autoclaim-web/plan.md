# PLAN: AutoClaim bản web

## Công nghệ
| Thành phần | Lựa chọn | Lý do |
|---|---|---|
| Giao diện | HTML, CSS, JavaScript thuần | GitHub Pages chỉ phục vụ file tĩnh. Không cần exe hay Python trên máy người dùng |
| Đọc PDF CSA | `pdf.js` | Chạy trên trình duyệt, thay `pdfplumber` |
| Ghép PDF claim | `pdf-lib` | Ghép CSA và đính kèm jpg/png/pdf |
| Đọc/ghi Excel | `JSZip` sửa XML trong xlsx | Giữ logo WMF như bản desktop. Thư viện Excel thường làm rơi ảnh |
| Điền OT | `JSZip` sửa `word/document.xml` | Giữ cách điền của `ot_claim.py` |
| DOCX sang PDF | `libreoffice-wasm` | Bản web không gọi Word. Thư viện này chạy LibreOffice trong trình duyệt, không cần header đặc biệt mà GitHub Pages không gắn được. Lần đầu tải khoảng 80 MB, các lần sau dùng bản đã lưu |
| Thư mục trên máy | File System Access API | Chrome/Edge chọn thư mục, đọc CSA, ghi file xuất |
| Tài khoản và dữ liệu | Firebase Realtime Database project `autoclaim-tkb` | Anh đã tạo project mới. Không dùng `tkb-todo-app` và không dùng PI Dashboard `teamperformance-a5879` |
| Tên đăng nhập | Màn hình vẫn tên đăng nhập + mật khẩu | Người dùng không nhập email. Bên trong dùng Firebase Auth của project `autoclaim-tkb`. Không copy rules mở của PI Dashboard |
| Test logic | Vitest | Luật claim, luật OT, đổi cách lưu file là hàm thuần |
| Chỗ mở app | GitHub Pages, theo spec A2 | Source trên GitHub. Xem rủi ro bên dưới |

## Phương án đã cân nhắc
- Phương án chọn: trang tĩnh trên GitHub Pages + Firebase Realtime Database, cùng kiểu PI Dashboard, cộng chọn thư mục trên Chrome/Edge.
- Supabase: plan trước chọn Supabase. Anh đổi sang kết nối như PI Dashboard, nên bỏ Supabase.
- `jubarte-pdf`: nhẹ hơn LibreOffice WASM. Không chọn trước vì form OT có logo, header, footer; cần bộ chuyển gần Word hơn. Nếu LibreOffice WASM không chạy trên máy anh, dừng lại hỏi, không tự đổi.
- Giữ bản desktop: trái spec F1.

## Cấu trúc file
```
D:\TEMP\AUTOCLAIM\
  AutoClaim.pyw, autoclaim_core.py, ot_claim.py   bản desktop giữ nguyên
  Template_Claim.xlsx, OT Form.docx              mẫu mặc định
  web\
    index.html
    css\app.css
    js\app.js, auth.js, store.js, folders.js
    js\claim-logic.js, claim-pdf.js, claim-xlsx.js
    js\ot-logic.js, ot-docx.js, ot-pdf.js
    js\history.js, help.js, source-view.js
    assets\logo.png, tkb.ico
    templates\Template_Claim.xlsx, OT Form.docx
  tests\web\                                     test Vitest
  docs\specs\autoclaim-web\
```

Bản desktop không xóa. GitHub Pages publish app web. Repo đề xuất: `hoangtuan8911/AutoClaim`, cùng tài khoản GitHub với PI Dashboard. Không đưa `settings.dat`, lịch sử JSON, file claim đã xuất lên repo.

## Mô hình dữ liệu
Firebase project `autoclaim-tkb`. App web đã đăng ký. `databaseURL` lấy sau khi tạo Realtime Database, dự kiến dạng:
`https://autoclaim-tkb-default-rtdb.asia-southeast1.firebasedatabase.app`

Nhánh dữ liệu:

- `autoclaim/users/<uid>`: tên đăng nhập, tên hiển thị. Không lưu mật khẩu
- `autoclaim/logins/<login>`: uid tương ứng, để kiểm tra tên trùng không phân biệt hoa thường
- `autoclaim/settings/<uid>`: JSON các khóa như `settings.dat`
- `autoclaim/templates/<uid>/claim` và `.../ot`: file template riêng, dạng base64. Không có thì dùng mẫu trong repo
- `autoclaim/claim_history/<uid>`: tối đa 10 bản ghi
- `autoclaim/ot_history/<uid>`: tối đa 10 bản ghi

Mỗi mục lưu `{ "_json": "..." }` giống cách PI Dashboard đóng gói JSON.

Trình duyệt, IndexedDB hoặc localStorage:
- handle thư mục CSA, thư mục lưu claim, thư mục lưu OT của máy đang dùng
- phiên đăng nhập, không lưu mật khẩu chữ thường

Project mới chỉ chứa dữ liệu AutoClaim. Rules khóa theo uid: mỗi tài khoản chỉ đọc/ghi setting, template và lịch sử của chính mình. Không mở rules toàn database.

## Luồng xử lý chính
1. Mở link. Nếu không phải Chrome/Edge có `showDirectoryPicker`, hiện F26.
2. Đăng ký hoặc đăng nhập bằng tên + mật khẩu. App đổi tên đăng nhập thành email nội bộ của Firebase Auth, rồi tải setting, template, lịch sử theo uid.
3. Thiếu setting bắt buộc thì mở Cấu hình.
4. Claim: chọn thư mục CSA nếu chưa có quyền → Chạy → đọc PDF bằng `pdf.js` → luật cũ → xem trước → Xác nhận xuất.
5. Xuất claim: nếu còn quyền ghi thư mục lưu, tạo `<tag>/<YYYYMMDD>/` và ghi file. Mất quyền thì tải từng file về máy.
6. OT: tính giờ bằng luật cũ → điền docx → LibreOffice WASM ra PDF → lưu thư mục OT hoặc tải về → in bằng hộp thoại trình duyệt nếu chọn Xuất và in.
7. Lưu setting, template riêng, lịch sử lên nhánh `autoclaim/` của Firebase.

## Đóng gói và chạy
- Người dùng chỉ mở link. Không cài AutoClaim.
- Anh cần: Git trên máy để đẩy source. Tài khoản GitHub đã có: `hoangtuan8911`. Repo mới tên `AutoClaim`. Link dự kiến `https://hoangtuan8911.github.io/AutoClaim/`. Máy hiện chưa có Git trong PATH.
- Máy làm việc của em dùng Node để chạy test. Người dùng cuối không cần Node.
- Lần đầu xuất OT, trình duyệt tải bộ chuyển PDF. Cần mạng.

## Rủi ro kỹ thuật
| Rủi ro | Giảm thiểu |
|---|---|
| Điều khoản GitHub Pages: không dùng cho giao dịch nhạy cảm như gửi mật khẩu, và không nhằm làm nơi chạy phần mềm dịch vụ | Spec đang chọn GitHub Pages. Nếu anh muốn tránh rủi ro này, đổi chỗ mở app sang Cloudflare Pages, source vẫn trên GitHub. Việc này đổi giả định A2, phải chốt lại spec trước khi làm |
| GitHub Free chỉ bật Pages cho repo public | Repo public. Không chứa dữ liệu cá nhân |
| Trang public lộ source và mẫu form công ty | Chấp nhận theo spec A5. Không đưa setting lên repo |
| Mất mạng thì không đăng nhập, không lưu setting | Báo chưa lưu được. Không ghi setting giả lên GitHub |
| Project mới chưa tạo Realtime Database và chưa bật Authentication | Anh tạo database Singapore, locked mode, bật Email/Password, rồi Publish rules theo uid |
| `firebaseConfig` anh gửi chưa có `databaseURL` | Lấy URL trên trang Realtime Database sau khi tạo xong |
| LibreOffice WASM nặng, lần đầu xuất OT chậm | Hiện trạng thái đang tải. Cache trình duyệt |
| PDF OT lệch bản Word | Spec A7 chỉ bắt đúng chữ. So nội dung khi nghiệm thu |
| `pdf.js` đọc chữ CSA khác `pdfplumber` | Test trên PDF CSA thật của anh. Lệch thì sửa luật đọc, không đổi luật claim |
| Trình duyệt quên quyền thư mục | Lưu handle trong IndexedDB. Mất quyền thì bảo chọn lại |
| Logo WMF | Sửa xlsx bằng ZIP, không mở rồi save bằng thư viện làm rơi ảnh |
| Máy chưa có Git, `gh` | Khi tới bước đưa lên GitHub, cài Git và anh đăng nhập. Chưa làm ở bước plan |
| Chưa có `IMG_6718.png` | Dùng `docs/guide/shots/logo.png` và `tkb.ico` theo spec A11. Nếu anh muốn đúng file TaKebong gốc thì gửi `IMG_6718.png` |

## Việc anh cần làm trước khi code xong phần tài khoản
1. Đã có project `autoclaim-tkb` và app web. `firebaseConfig` đã nhận, còn thiếu `databaseURL`.
2. Tạo Realtime Database Singapore, locked mode.
3. Bật Authentication Email/Password.
4. Publish rules khóa theo uid.
5. Gửi `databaseURL` hiện trên trang Realtime Database.
6. Cài Git khi tới bước đưa repo `AutoClaim` lên GitHub.
