HY WEBSITE V2.8 — GITHUB + VERCEL + SUPABASE
===================================================
Nâng cấp từ V2.7: giữ giao diện, 79 mẫu (76 công khai), 98 ảnh, 3 banner,
giá hiển thị ở mốc 300, giới hạn 20 mẫu/lượt, Zalo và Admin Studio.
Backend Flask thay server.py cũ. Không ghi dữ liệu vào ổ đĩa Vercel.
Dữ liệu lưu ở Supabase PostgreSQL; ảnh tải mới ở Supabase Storage.
Mỗi ảnh tải riêng, nén WebP để không vượt giới hạn request Vercel.
Cập nhật dùng revision để tránh hai Admin ghi đè cùng lúc.

A. GITHUB
1. Giải nén ZIP. Mở thư mục HY_V2_8, đưa các mục BÊN TRONG lên repo Private.
   app.py, index.html, seed.json, image_manifest.json, requirements.txt,
   public/ (cả images/), setup_supabase.sql, .python-version, .gitignore,
   .env.example, README.txt. Không tải riêng file ZIP lên để Vercel chạy.
2. Không commit mật khẩu, key Supabase, file .env thật, data/ cũ.
3. Không bật GitHub Pages. Vercel đọc repo và triển khai.

B. SUPABASE (https://supabase.com/dashboard)
1. Tạo project riêng cho HY. Chọn khu vực gần Việt Nam nếu có.
2. SQL Editor > New query. Dán toàn bộ setup_supabase.sql > Run.
   Script tạo bảng hy_state, bật RLS, chặn truy cập trực tiếp anon/authenticated,
   tạo dòng dữ liệu ban đầu và bucket hy-images công khai chỉ để đọc ảnh.
   Hãy dùng project mới riêng biệt; không mở thêm policy cho phép ghi công khai.
3. Lấy Project URL và Secret key (sb_secret_...) trong Settings > API Keys.
   Có thể dùng legacy service_role nếu cần; không dùng anon/publishable key.
   Không gửi key hay mật khẩu qua chat, không đặt trong HTML hoặc GitHub.

C. VERCEL (https://vercel.com/new)
1. Import repo GitHub. Root Directory = thư mục chứa app.py.
   Framework Flask (Vercel tự nhận), không đặt build command/output directory
   tùy chỉnh. Static images được phục vụ từ public/images/.
   Nếu giao diện yêu cầu chọn framework, chọn Flask hoặc Python tương thích.
   Không dùng Dockerfile, không cần vercel.json với nhận diện Flask mặc định.
2. Settings > Environment Variables (Production):
   SUPABASE_URL = https://<project-ref>.supabase.co
   SUPABASE_SECRET_KEY = secret key của project
   HY_ADMIN_USER = admin
   HY_ADMIN_PASSWORD = mật khẩu ngẫu nhiên riêng, ít nhất 12 ký tự, nên 24+
   HY_PUBLIC_ORIGIN = https://thiepcuoinhahy.store
   HY_ALLOWED_ORIGINS = https://<tên-deployment-thực-tế>.vercel.app
     (chỉ thêm origin thực tế nếu cần test trước khi trỏ domain, không có / cuối)
   Không thêm origin không tin cậy. Biến môi trường không có tiền tố PUBLIC.
3. Deploy (hoặc Redeploy sau khi thêm biến). Mở URL Vercel được cấp.
4. GET /api/state phải trả JSON với 79 items và revision 0 khi chạy lần đầu.
   Nếu lỗi 503: kiểm tra URL/key, chạy SQL, API Data phải bật schema public.
   Chỉ sau khi /api/state hoạt động mới đăng nhập Admin và lưu thử.
5. Trang /admin dùng hộp đăng nhập HTTP Basic của trình duyệt. Không có nút
   admin ở menu khách. Mọi POST /api/state và /api/upload yêu cầu auth + Origin.
   Không dùng mật khẩu thử nghiệm cũ. HTTPS bắt buộc khi công khai.
   Cấu hình rate limit/Firewall cho /admin và API ghi trong Vercel trước mở bán.
   Một tài khoản quản trị dùng chung, chưa có phân quyền hay nhật ký thao tác.
   Đổi mật khẩu trên Vercel rồi redeploy để thu hồi quyền đăng nhập.
6. Nếu sửa ở hai thiết bị và gặp báo dữ liệu đã thay đổi, tải lại trang rồi
   sửa lại. Khách tải lại trang sẽ thấy dữ liệu mới (không có realtime push).

D. TÊN MIỀN iNET
Vercel > Project > Settings > Domains > Add thiepcuoinhahy.store.
Vào DNS của iNET và nhập đúng các record A/CNAME/TXT mà Vercel hiển thị.
Không tự đoán IP. Sau khi xác minh, kiểm tra HTTPS, /admin và /api/state.
Không cần mua thêm VPS nếu dùng kiến trúc này. Website kinh doanh cần gói
Vercel cho phép thương mại; kiểm tra chi phí và hạn mức Supabase hiện tại.

E. KIỂM TRA TRƯỚC KHI CÔNG KHAI
- Mở trang chủ trên 4G, kiểm tra 3 banner và nút xem thêm 20 mẫu.
- Mở mẫu thiệp, thử các mốc 100/200/300/500/700/1000 và phụ kiện phù hợp.
- Đăng nhập /admin, đổi một thông tin test; lưu, mở trình duyệt khác để kiểm tra.
- Upload thử một ảnh sản phẩm, logo và 2 kích cỡ banner; tải lại và redeploy
  để xác nhận dữ liệu vẫn còn. Trả lại dữ liệu đúng trước mở bán.
- Dùng trình duyệt riêng tư: /admin và POST API phải trả 401 nếu chưa login.
- Kiểm tra yêu cầu ghi từ Origin lạ bị 403; kiểm tra chính sách Storage.
- Không lưu thông tin khách hàng, mật khẩu hoặc dữ liệu nội bộ trong danh mục:
  API đọc công khai trả dữ liệu kho mẫu (bao gồm metadata mẫu ẩn), ảnh public.
- Sao lưu định kỳ JSON và ảnh trên Supabase, tránh xóa bucket hoặc bảng.
  Xóa sản phẩm trong giao diện không tự xóa file ảnh trên Storage; cần dọn
  ảnh không còn tham chiếu định kỳ sau khi kiểm tra bản sao lưu.

F. DỮ LIỆU V2.7 TRÊN MAC
Seed là kho gốc trong ZIP V2.7, chưa gồm các thay đổi bạn tự lưu trên máy.
Nếu đã chỉnh banner/giá/logo, sao lưu data/state.json và data/images/.
Nhờ người triển khai nhập các thay đổi hoặc di chuyển ảnh đó vào Storage
và cập nhật đường dẫn trước khi ghi state. Không ghi đè seed tùy tiện.

G. CHẠY THỬ LOCAL (cần project Supabase đã cấu hình)
Python 3.12, Terminal tại thư mục dự án:
  python3 -m venv .venv
  source .venv/bin/activate
  python -m pip install -r requirements.txt
Đặt các biến môi trường trong Terminal, dùng giá trị riêng của bạn, không
commit vào GitHub. Đặt HY_PUBLIC_ORIGIN=http://localhost:8080 cho local.
  python app.py
Mở http://localhost:8080 và http://localhost:8080/admin.
Lưu ý local cũng ghi vào Supabase đã cấu hình, dùng project test nếu cần.

H. PHẠM VI KIỂM TRA
Đã đối chiếu kho ảnh với seed và kiểm tra cú pháp Python/JavaScript.
Chưa có tài khoản Supabase/Vercel thật, chưa thử deploy hoặc kiểm thử trình
duyệt thực tế. Cần chạy các bước E trước khi sử dụng chính thức.
Giữ logic sale từ V2.7: giá sale là tham khảo, bộ tính tiền theo bảng giá thường.
Thời gian HD/VA và chất liệu chưa được cung cấp giữ như V2.7, sửa trong Admin.

Tài liệu chính thức:
https://vercel.com/docs/frameworks/backend/flask
https://vercel.com/docs/functions/limitations
https://supabase.com/docs/guides/getting-started/api-keys
https://supabase.com/docs/guides/storage/security/access-control
