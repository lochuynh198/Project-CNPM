# HƯỚNG DẪN CÀI ĐẶT & TRIỂN KHAI (INSTALLATION GUIDE)
**Hệ thống:** Badminton Connect — Quản lý Sân Cầu lông & Kết nối Ghép kèo Trực tuyến (Nhóm 08)  
**Biên soạn:** Bùi Nhật Bảo (`24120167`)

---

## 1. Yêu cầu môi trường (Prerequisites)
| Thành phần | Phiên bản tối thiểu | Ghi chú |
|---|---|---|
| **Git** | 2.30+ | Quản lý mã nguồn |
| **Python** | 3.10+ | Chạy Backend FastAPI & `pytest` |
| **PostgreSQL** | 15+ | Hỗ trợ `enum`, `timestamptz`, extension `btree_gist` |
| **Node.js & npm** | Node 18+ / npm 9+ | Chạy Frontend React + Vite + Tailwind CSS |

---

## 2. Lấy mã nguồn
```powershell
git clone https://github.com/lochuynh198/Project-CNPM.git
Set-Location Project-CNPM
```

---

## 3. Cài đặt Database (PostgreSQL)
1. Mở **pgAdmin 4** hoặc `psql`, tạo 2 cơ sở dữ liệu trống:
   - `badminton` (dùng chạy ứng dụng chính)
   - `badminton_test` (dùng chạy kiểm thử tự động `pytest`)
2. Đảm bảo tài khoản PostgreSQL có quyền tạo extension `btree_gist` (Alembic migration và `conftest.py` sẽ tự gọi `CREATE EXTENSION IF NOT EXISTS btree_gist` cho ràng buộc loại trừ khung giờ trên `bang_gia`).
3. *(Tùy chọn)* Nếu sử dụng PostgreSQL dùng chung của nhóm, xem thêm [HUONG_DAN_DATABASE_CHUNG.md](../HUONG_DAN_DATABASE_CHUNG.md). **Tuyệt đối không commit file `.env` hoặc file `*.backup` lên GitHub.**

---

## 4. Cài đặt & chạy Backend (FastAPI)
```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### 4.1. Cấu hình file `backend/.env`
Mở `backend/.env` và điền đầy đủ các biến sau:
- `DATABASE_URL`: Chuỗi kết nối PostgreSQL, ví dụ:
  `postgresql+psycopg://postgres:<MAT_KHAU>@localhost:5432/badminton`
- `JWT_SECRET`: Khóa bí mật ký JWT (tối thiểu 32 ký tự). Sinh nhanh bằng lệnh:
  ```powershell
  python -c "import secrets; print(secrets.token_urlsafe(48))"
  ```
- `JWT_EXPIRE_MINUTES`: Mặc định `30` (theo đặc tả bảo mật).
- `CORS_ORIGINS`: `["http://localhost:5173"]` (thêm domain Vercel khi deploy).
- `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_PHONE`, `ADMIN_NAME`: Tài khoản Quản trị viên khởi tạo qua `scripts.seed` (`BR-04`).

### 4.2. Chạy Migration & Seed dữ liệu nền
```powershell
python -m alembic upgrade head
python -m scripts.seed
```
Lệnh `scripts.seed` chạy lặp an toàn (idempotent), nạp sẵn 14 cấp độ trình độ (`trinh_do`), 5 tiện ích cơ bản (`tien_ich`) và tài khoản `ADMIN`.

### 4.3. Khởi động Backend
```powershell
python -m uvicorn app.main:app --reload
```
- API chạy tại: `http://localhost:8000`
- Tài liệu Swagger / OpenAPI: `http://localhost:8000/docs`

---

## 5. Cài đặt & chạy Frontend (React + Vite)
Mở terminal mới tại thư mục gốc dự án:
```powershell
Set-Location frontend
Copy-Item .env.example .env
npm install
npm run dev
```
- Ứng dụng chạy tại: `http://localhost:5173`.
- Chế độ kết nối API thật: đặt `VITE_USE_MOCK=false` và `VITE_API_BASE_URL=http://localhost:8000/api` trong `frontend/.env` (giữ đúng hậu tố `/api` như trong `frontend/.env.example`).
- Chế độ xem thử giao diện độc lập (mock): đặt `VITE_USE_MOCK=true`.

---

## 6. Chạy kiểm thử tự động (Backend)
```powershell
Set-Location backend
$env:TEST_DATABASE_URL="postgresql+psycopg://postgres:<MAT_KHAU>@localhost:5432/badminton_test"
python -m pytest -v
```
> **Lưu ý:** `conftest.py` sẽ xóa và tạo lại toàn bộ bảng trong `badminton_test` ở mỗi test case — không trỏ `TEST_DATABASE_URL` vào database sản phẩm (`badminton`).

---

## 7. Triển khai (Deploy Production / Staging)
1. **Backend + PostgreSQL (Render):** Dùng Blueprint `render.yaml` ở thư mục gốc repo; cấu hình biến môi trường `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS`, `ADMIN_*` trên dashboard Render; chạy `alembic upgrade head && python -m scripts.seed` khi khởi tạo DB.
2. **Frontend (Vercel / Netlify):** Chọn Root Directory là `frontend`, build command `npm run build`, output `dist`, cấu hình `VITE_API_BASE_URL` trỏ về `<URL_BACKEND_RENDER>/api`.

---

## 8. Xử lý lỗi thường gặp
| Lỗi gặp phải | Nguyên nhân & Cách khắc phục |
|---|---|
| `Thiếu JWT_SECRET` khi chạy `uvicorn` | Chưa tạo `backend/.env` hoặc để trống `JWT_SECRET`. |
| `extension "btree_gist" is not available` | Cài đủ gói contrib của PostgreSQL hoặc cấp quyền superuser chạy `CREATE EXTENSION btree_gist`. |
| Lỗi `CORS` trên trình duyệt | Kiểm tra `CORS_ORIGINS` trong `backend/.env` đã chứa đúng origin của Frontend (`http://localhost:5173` hoặc domain Vercel). |
| Lỗi `401 Unauthorized` sau khi đổi mật khẩu | Thiết kế chủ đích vô hiệu hóa mọi token cũ khi đổi mật khẩu — đăng nhập lại để lấy token mới. |
