# Hướng dẫn truy cập PostgreSQL dùng chung

Thành viên chạy Backend trên máy cá nhân có thể cùng kết nối tới một PostgreSQL đã được quản trị viên tạo. Database URL không nằm trong GitHub; mỗi thành viên cần nhận URL từ quản trị viên qua kênh riêng.

## 1. Lấy DATABASE_URL

Nếu dùng Render, quản trị viên mở Render Dashboard → chọn dịch vụ PostgreSQL → **Connect**:

- **External Database URL**: dùng khi Backend chạy trên máy tính cá nhân.
- **Internal Database URL**: dùng khi Backend chạy trên Render cùng dịch vụ database.

Sao chép nguyên URL vào `backend\.env` ở bước 3. URL gồm username và password, không đăng lên GitHub, chat công khai hoặc đặt trong `frontend\.env`.

## 2. Chuẩn bị database (quản trị viên làm một lần)

- Để có các bản ghi từ máy cũ, restore file backup vào một database trống. Không chạy migration/seed trước khi restore backup đầy đủ.
- Nếu chỉ tạo database mới với schema và dữ liệu danh mục, từ thư mục `backend` chạy:

  ```powershell
  python -m alembic upgrade head
  python -m scripts.seed
  ```

Sau bước này, thành viên khác không cần restore backup hay chạy lại seed. Mọi thay đổi dữ liệu đều dùng chung.

## 3. Cấu hình Backend trên máy thành viên

Clone nhánh dự án và cài Backend:

```powershell
git clone --branch feat/backend-auth https://github.com/lochuynh198/Project-CNPM.git
Set-Location Project-CNPM\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Trong `backend\.env`, thay URL mẫu bằng **External Database URL** nhận riêng từ quản trị viên. Tạo `JWT_SECRET` riêng cho máy mình (ít nhất 32 ký tự); không dùng chung secret hoặc đưa URL thật vào file mẫu:

```env
DATABASE_URL=<External Database URL nhận riêng>
JWT_SECRET=<secret riêng tối thiểu 32 ký tự>
JWT_EXPIRE_MINUTES=30
CORS_ORIGINS=["http://localhost:5173"]
```

Kiểm tra revision database rồi chạy API:

```powershell
python -m alembic current
python -m uvicorn app.main:app --reload
```

API docs: `http://localhost:8000/docs`.

## 4. Chạy Frontend qua Backend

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

Chạy Frontend:

```powershell
npm ci
npm run dev
```

Mở địa chỉ Vite hiển thị trong terminal (mặc định `http://localhost:5173`). Frontend chỉ gọi API; chỉ Backend mới được cấu hình Database URL.

## Lưu ý

- Không chạy test suite hoặc đặt `TEST_DATABASE_URL` trỏ tới database dùng chung: test có thể xóa rồi tạo lại bảng.
- Không commit file `.env` hoặc `.backup`. Backup có thể chứa dữ liệu cá nhân; chỉ quản trị viên được chỉ định nên restore backup.
