# Hướng dẫn kết nối PostgreSQL dùng chung

Tài liệu này dành cho thành viên cần chạy Badminton Connect trên máy cá nhân nhưng cùng sử dụng một PostgreSQL database đã được quản trị viên tạo và nạp dữ liệu.

## Bảo mật và dữ liệu

- Người quản trị database gửi `DATABASE_URL` cho thành viên cần chạy Backend qua kênh riêng tư. URL này chứa thông tin đăng nhập PostgreSQL.
- Không ghi `DATABASE_URL`, mật khẩu hoặc JWT secret vào mã nguồn, GitHub, chat công khai hay biến `VITE_*`. Frontend chỉ gọi API Backend, không kết nối trực tiếp tới PostgreSQL.
- File backup có thể chứa thông tin cá nhân và dữ liệu tài khoản. Không commit file `.backup` lên GitHub. Quản trị viên chỉ cần restore backup một lần vào database dùng chung.
- Mọi thay đổi dữ liệu trên database này sẽ được các thành viên nhìn thấy.

## Chuẩn bị database dùng chung

Quản trị viên tạo PostgreSQL trên nhà cung cấp hosting và chọn một trong hai cách:

1. Muốn database có các bản ghi từ máy cũ: restore backup vào một database **trống**. Không chạy migration/seed trước khi restore bản backup đầy đủ.
2. Muốn database mới chỉ có schema và dữ liệu danh mục: từ thư mục `backend`, chạy một lần:

   ```powershell
   python -m alembic upgrade head
   python -m scripts.seed
   ```

Sau khi database đã được chuẩn bị, các thành viên khác chỉ cấu hình kết nối; không restore backup hoặc tạo lại schema.

## Cấu hình Backend trên máy thành viên

Clone nhánh dự án:

```powershell
git clone --branch feat/backend-auth https://github.com/lochuynh198/Project-CNPM.git
Set-Location Project-CNPM\backend
```

Tạo môi trường Python và cài thư viện:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Trong `backend\.env`, thay `DATABASE_URL` bằng URL do quản trị viên cung cấp. Giữ các biến khác ở giá trị phù hợp với máy cá nhân; tạo `JWT_SECRET` riêng, tối thiểu 32 ký tự. Ví dụ định dạng (không dùng giá trị mẫu này làm mật khẩu thật):

```env
DATABASE_URL=<URL PostgreSQL dùng chung>
JWT_SECRET=<secret riêng, tối thiểu 32 ký tự>
JWT_EXPIRE_MINUTES=30
CORS_ORIGINS=["http://localhost:5173"]
```

URL PostgreSQL chỉ dùng trong Backend. Nếu chạy Backend trên Render cùng nhà cung cấp database, dùng Internal Database URL; nếu chạy Backend trên máy cá nhân, dùng External Database URL.

Kiểm tra kết nối và chạy Backend:

```powershell
python -m alembic current
python -m uvicorn app.main:app --reload
```

Tài liệu API ở `http://localhost:8000/docs`. Khi database đã được nạp backup đầy đủ, không chạy seed lại nếu không có yêu cầu của quản trị viên. Chỉ quản trị viên được chỉ định mới thực hiện thay đổi schema hoặc dữ liệu nền.

## Chạy Frontend qua Backend

Mở PowerShell thứ hai tại thư mục gốc dự án:

```powershell
Set-Location frontend
Copy-Item .env.example .env
notepad .env
```

Trong `frontend\.env`, đặt:

```env
VITE_API_BASE_URL=http://localhost:8000/api
VITE_USE_MOCK=false
```

Sau đó chạy:

```powershell
npm ci
npm run dev
```

Mở địa chỉ Vite hiển thị trong terminal (mặc định `http://localhost:5173`).

## Lưu ý khi kiểm thử

Không cấu hình `TEST_DATABASE_URL` trỏ tới database dùng chung và không chạy test suite trên database đó. Test có thể xóa rồi tạo lại bảng; hãy dùng database kiểm thử riêng.
